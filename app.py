"""
CineVault API - A Movie Review Platform
COM661 Full Stack Strategies and Development - Assignment 1
Back-End API using Python Flask and MongoDB
"""

from flask import Flask, request, jsonify, make_response
from pymongo import MongoClient, ASCENDING, DESCENDING, GEOSPHERE
from bson import ObjectId
from bson.json_util import dumps
from datetime import datetime, timedelta
import jwt
import bcrypt
import os
import re
from functools import wraps

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'cinevault-secret-key-2025')

# ─── Database Connection ─────────────────────────────────────────────────────

client = MongoClient(os.environ.get('MONGODB_URI', 'mongodb://localhost:27017/'))
db = client['cinevault']
movies = db['movies']
users = db['users']
reviews = db['reviews']
watchlists = db['watchlists']

# ─── Helper Utilities ────────────────────────────────────────────────────────

def build_response(data=None, message=None, status=200, error=None):
    """Standardised JSON response builder."""
    body = {}
    if data is not None:
        body['data'] = data
    if message:
        body['message'] = message
    if error:
        body['error'] = error
    body['status'] = status
    return make_response(jsonify(body), status)


def parse_object_id(id_str):
    """Safely parse a MongoDB ObjectId string, or return None on failure."""
    try:
        return ObjectId(id_str)
    except Exception:
        return None


def paginate(collection_cursor, page, per_page):
    """Apply pagination to a cursor and return results + metadata."""
    total = collection_cursor.count_documents({}) if hasattr(collection_cursor, 'count_documents') else 0
    results = list(collection_cursor.skip((page - 1) * per_page).limit(per_page))
    for doc in results:
        doc['_id'] = str(doc['_id'])
    return {
        'results': results,
        'page': page,
        'per_page': per_page,
        'total_pages': (total // per_page) + (1 if total % per_page else 0),
        'total_results': total
    }


def sanitise_string(value, max_len=500):
    """Strip and truncate a string input."""
    if not isinstance(value, str):
        return None
    return value.strip()[:max_len]


# ─── Authentication Middleware ───────────────────────────────────────────────

def token_required(f):
    """Decorator: require a valid JWT in the Authorization header."""
    @wraps(f)
    def decorated(*args, **kwargs):
        token = None
        auth_header = request.headers.get('Authorization', '')
        if auth_header.startswith('Bearer '):
            token = auth_header.split(' ')[1]
        if not token:
            return build_response(status=401, error='Authentication token is missing.')
        try:
            payload = jwt.decode(token, app.config['SECRET_KEY'], algorithms=['HS256'])
            current_user = users.find_one({'_id': ObjectId(payload['user_id'])})
            if not current_user:
                return build_response(status=401, error='User not found.')
        except jwt.ExpiredSignatureError:
            return build_response(status=401, error='Token has expired. Please log in again.')
        except jwt.InvalidTokenError:
            return build_response(status=401, error='Invalid token.')
        return f(current_user, *args, **kwargs)
    return decorated


def admin_required(f):
    """Decorator: require the current user to have an admin role."""
    @wraps(f)
    def decorated(*args, **kwargs):
        token = None
        auth_header = request.headers.get('Authorization', '')
        if auth_header.startswith('Bearer '):
            token = auth_header.split(' ')[1]
        if not token:
            return build_response(status=401, error='Authentication token is missing.')
        try:
            payload = jwt.decode(token, app.config['SECRET_KEY'], algorithms=['HS256'])
            current_user = users.find_one({'_id': ObjectId(payload['user_id'])})
            if not current_user:
                return build_response(status=401, error='User not found.')
            if current_user.get('role') != 'admin':
                return build_response(status=403, error='Admin privileges required.')
        except jwt.InvalidTokenError:
            return build_response(status=401, error='Invalid token.')
        return f(current_user, *args, **kwargs)
    return decorated


# ═══════════════════════════════════════════════════════════════════════════════
# USER ENDPOINTS
# ═══════════════════════════════════════════════════════════════════════════════

@app.route('/api/v1/users/register', methods=['POST'])
def register():
    """
    POST /api/v1/users/register
    Register a new user account.
    Body: { username, email, password, name }
    """
    data = request.get_json()
    if not data:
        return build_response(status=400, error='Request body must be JSON.')

    required = ['username', 'email', 'password', 'name']
    missing = [f for f in required if not data.get(f)]
    if missing:
        return build_response(status=400, error=f"Missing required fields: {', '.join(missing)}")

    username = sanitise_string(data['username'], 50)
    email = sanitise_string(data['email'], 200)
    name = sanitise_string(data['name'], 100)
    password = data['password']

    # Validate email format
    if not re.match(r'^[\w\.\+\-]+@[\w\-]+\.[a-zA-Z]{2,}$', email):
        return build_response(status=400, error='Invalid email address format.')

    # Validate password strength
    if len(password) < 8:
        return build_response(status=400, error='Password must be at least 8 characters long.')

    # Validate username format (alphanumeric + underscores only)
    if not re.match(r'^[a-zA-Z0-9_]{3,50}$', username):
        return build_response(status=400,
                              error='Username must be 3-50 characters and contain only letters, numbers, and underscores.')

    # Uniqueness checks
    if users.find_one({'email': email}):
        return build_response(status=409, error='An account with that email already exists.')
    if users.find_one({'username': username}):
        return build_response(status=409, error='That username is already taken.')

    hashed_pw = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())
    new_user = {
        'username': username,
        'email': email,
        'name': name,
        'password': hashed_pw,
        'role': 'user',
        'avatar_url': None,
        'bio': None,
        'joined_at': datetime.utcnow(),
        'review_count': 0,
        'favourite_genres': []
    }
    result = users.insert_one(new_user)
    return build_response(
        data={'user_id': str(result.inserted_id), 'username': username},
        message='Account created successfully.',
        status=201
    )


@app.route('/api/v1/users/login', methods=['POST'])
def login():
    """
    POST /api/v1/users/login
    Authenticate a user and return a JWT.
    Body: { email, password }
    """
    data = request.get_json()
    if not data or not data.get('email') or not data.get('password'):
        return build_response(status=400, error='Email and password are required.')

    user = users.find_one({'email': data['email'].strip().lower()})
    if not user:
        return build_response(status=401, error='Invalid email or password.')

    if not bcrypt.checkpw(data['password'].encode('utf-8'), user['password']):
        return build_response(status=401, error='Invalid email or password.')

    token = jwt.encode(
        {
            'user_id': str(user['_id']),
            'username': user['username'],
            'role': user.get('role', 'user'),
            'exp': datetime.utcnow() + timedelta(hours=24)
        },
        app.config['SECRET_KEY'],
        algorithm='HS256'
    )
    return build_response(
        data={'token': token, 'username': user['username'], 'role': user.get('role')},
        message='Login successful.'
    )


@app.route('/api/v1/users/<user_id>', methods=['GET'])
def get_user_profile(user_id):
    """
    GET /api/v1/users/<user_id>
    Retrieve a public user profile (no password returned).
    """
    oid = parse_object_id(user_id)
    if not oid:
        return build_response(status=400, error='Invalid user ID format.')
    user = users.find_one({'_id': oid}, {'password': 0})
    if not user:
        return build_response(status=404, error='User not found.')
    user['_id'] = str(user['_id'])
    user['joined_at'] = user.get('joined_at', '').isoformat() if user.get('joined_at') else None
    return build_response(data=user)


@app.route('/api/v1/users/<user_id>', methods=['PUT'])
@token_required
def update_user_profile(current_user, user_id):
    """
    PUT /api/v1/users/<user_id>
    Update bio, name, avatar_url, or favourite_genres.
    Only the account owner can update their profile.
    """
    if str(current_user['_id']) != user_id:
        return build_response(status=403, error='You can only update your own profile.')

    data = request.get_json()
    if not data:
        return build_response(status=400, error='Request body must be JSON.')

    allowed = ['name', 'bio', 'avatar_url', 'favourite_genres']
    update_fields = {}
    for field in allowed:
        if field in data:
            if field == 'favourite_genres':
                if not isinstance(data[field], list):
                    return build_response(status=400, error='favourite_genres must be a list.')
                update_fields[field] = [sanitise_string(g, 50) for g in data[field]]
            else:
                update_fields[field] = sanitise_string(data[field], 500)

    if not update_fields:
        return build_response(status=400, error='No valid fields provided for update.')

    users.update_one({'_id': current_user['_id']}, {'$set': update_fields})
    return build_response(message='Profile updated successfully.')


@app.route('/api/v1/users/<user_id>', methods=['DELETE'])
@admin_required
def delete_user(current_user, user_id):
    """
    DELETE /api/v1/users/<user_id>
    Admin-only: delete a user account and all their reviews.
    """
    oid = parse_object_id(user_id)
    if not oid:
        return build_response(status=400, error='Invalid user ID format.')
    result = users.delete_one({'_id': oid})
    if result.deleted_count == 0:
        return build_response(status=404, error='User not found.')
    reviews.delete_many({'user_id': str(oid)})
    return build_response(message='User and associated reviews deleted.')


# ═══════════════════════════════════════════════════════════════════════════════
# MOVIE ENDPOINTS
# ═══════════════════════════════════════════════════════════════════════════════

@app.route('/api/v1/movies', methods=['GET'])
def get_movies():
    """
    GET /api/v1/movies
    Retrieve a paginated list of movies with optional filters.
    Query params: page, per_page, genre, year, min_rating, sort_by (title|year|avg_rating)
    """
    page = max(1, int(request.args.get('page', 1)))
    per_page = min(50, max(1, int(request.args.get('per_page', 10))))
    genre = request.args.get('genre')
    year = request.args.get('year')
    min_rating = request.args.get('min_rating')
    sort_by = request.args.get('sort_by', 'title')
    order = request.args.get('order', 'asc')

    query = {}
    if genre:
        query['genres'] = {'$in': [genre]}
    if year:
        try:
            query['year'] = int(year)
        except ValueError:
            return build_response(status=400, error='Year must be an integer.')
    if min_rating:
        try:
            query['avg_rating'] = {'$gte': float(min_rating)}
        except ValueError:
            return build_response(status=400, error='min_rating must be a number.')

    sort_map = {'title': 'title', 'year': 'year', 'avg_rating': 'avg_rating'}
    sort_field = sort_map.get(sort_by, 'title')
    sort_dir = ASCENDING if order == 'asc' else DESCENDING

    cursor = movies.find(query).sort(sort_field, sort_dir)
    total = movies.count_documents(query)
    results = list(cursor.skip((page - 1) * per_page).limit(per_page))
    for doc in results:
        doc['_id'] = str(doc['_id'])

    return build_response(data={
        'movies': results,
        'page': page,
        'per_page': per_page,
        'total_pages': (total // per_page) + (1 if total % per_page else 0),
        'total_results': total
    })


@app.route('/api/v1/movies/search', methods=['GET'])
def search_movies():
    """
    GET /api/v1/movies/search?q=<query>
    Full-text search on movie titles and plot summaries.
    """
    q = request.args.get('q', '').strip()
    if not q:
        return build_response(status=400, error='Search query parameter "q" is required.')
    if len(q) < 2:
        return build_response(status=400, error='Search query must be at least 2 characters.')

    page = max(1, int(request.args.get('page', 1)))
    per_page = min(50, max(1, int(request.args.get('per_page', 10))))

    results = list(
        movies.find(
            {'$text': {'$search': q}},
            {'score': {'$meta': 'textScore'}}
        ).sort([('score', {'$meta': 'textScore'})]).skip((page - 1) * per_page).limit(per_page)
    )
    for doc in results:
        doc['_id'] = str(doc['_id'])
        doc.pop('score', None)

    return build_response(data={'query': q, 'results': results, 'count': len(results)})


@app.route('/api/v1/movies/genres', methods=['GET'])
def get_genres():
    """
    GET /api/v1/movies/genres
    Retrieve all distinct genres available in the database.
    """
    genre_list = movies.distinct('genres')
    genre_list.sort()
    return build_response(data={'genres': genre_list})


@app.route('/api/v1/movies/top-rated', methods=['GET'])
def get_top_rated():
    """
    GET /api/v1/movies/top-rated
    Retrieve top-rated movies with at least a minimum number of reviews.
    Query params: limit (1-50), min_reviews
    """
    limit = min(50, max(1, int(request.args.get('limit', 10))))
    min_rev = int(request.args.get('min_reviews', 5))

    pipeline = [
        {'$match': {'review_count': {'$gte': min_rev}}},
        {'$sort': {'avg_rating': DESCENDING, 'review_count': DESCENDING}},
        {'$limit': limit},
        {'$project': {'title': 1, 'year': 1, 'genres': 1, 'avg_rating': 1,
                      'review_count': 1, 'poster_url': 1, 'director': 1}}
    ]
    results = list(movies.aggregate(pipeline))
    for doc in results:
        doc['_id'] = str(doc['_id'])
    return build_response(data={'top_rated': results})


@app.route('/api/v1/movies/stats', methods=['GET'])
def get_movie_stats():
    """
    GET /api/v1/movies/stats
    Aggregation pipeline: genre breakdown, decade analysis, rating distribution.
    """
    # Genre distribution
    genre_pipeline = [
        {'$unwind': '$genres'},
        {'$group': {'_id': '$genres', 'count': {'$sum': 1}, 'avg_rating': {'$avg': '$avg_rating'}}},
        {'$sort': {'count': DESCENDING}}
    ]
    genre_stats = list(movies.aggregate(genre_pipeline))
    for g in genre_stats:
        g['genre'] = g.pop('_id')
        if g.get('avg_rating'):
            g['avg_rating'] = round(g['avg_rating'], 2)

    # Decade distribution
    decade_pipeline = [
        {'$match': {'year': {'$exists': True}}},
        {'$group': {
            '_id': {'$multiply': [{'$floor': {'$divide': ['$year', 10]}}, 10]},
            'count': {'$sum': 1},
            'avg_rating': {'$avg': '$avg_rating'}
        }},
        {'$sort': {'_id': ASCENDING}}
    ]
    decade_stats = list(movies.aggregate(decade_pipeline))
    for d in decade_stats:
        d['decade'] = f"{d.pop('_id')}s"
        if d.get('avg_rating'):
            d['avg_rating'] = round(d['avg_rating'], 2)

    # Rating distribution
    rating_pipeline = [
        {'$match': {'avg_rating': {'$exists': True}}},
        {'$bucket': {
            'groupBy': '$avg_rating',
            'boundaries': [0, 1, 2, 3, 4, 5, 6],
            'default': 'Other',
            'output': {'count': {'$sum': 1}}
        }}
    ]
    rating_dist = list(movies.aggregate(rating_pipeline))

    return build_response(data={
        'genre_breakdown': genre_stats,
        'decade_breakdown': decade_stats,
        'rating_distribution': rating_dist
    })


@app.route('/api/v1/movies/<movie_id>', methods=['GET'])
def get_movie(movie_id):
    """
    GET /api/v1/movies/<movie_id>
    Retrieve full details for a single movie, including embedded cast.
    """
    oid = parse_object_id(movie_id)
    if not oid:
        return build_response(status=400, error='Invalid movie ID format.')
    movie = movies.find_one({'_id': oid})
    if not movie:
        return build_response(status=404, error='Movie not found.')
    movie['_id'] = str(movie['_id'])
    return build_response(data=movie)


@app.route('/api/v1/movies', methods=['POST'])
@admin_required
def add_movie(current_user):
    """
    POST /api/v1/movies
    Admin-only: add a new movie to the database.
    Body: { title, year, genres[], director, cast[], plot, runtime_mins, language,
            country, poster_url, trailer_url, cinema_location }
    """
    data = request.get_json()
    if not data:
        return build_response(status=400, error='Request body must be JSON.')

    required = ['title', 'year', 'genres', 'director']
    missing = [f for f in required if not data.get(f)]
    if missing:
        return build_response(status=400, error=f"Missing required fields: {', '.join(missing)}")

    title = sanitise_string(data['title'], 200)
    director = sanitise_string(data['director'], 100)

    try:
        year = int(data['year'])
        if not (1888 <= year <= datetime.utcnow().year + 5):
            raise ValueError
    except (ValueError, TypeError):
        return build_response(status=400, error='Year must be a valid integer (1888 to present+5).')

    if not isinstance(data['genres'], list) or len(data['genres']) == 0:
        return build_response(status=400, error='genres must be a non-empty list.')

    if movies.find_one({'title': title, 'year': year}):
        return build_response(status=409, error='A movie with that title and year already exists.')

    # Build cast sub-documents
    cast = []
    for member in data.get('cast', []):
        if isinstance(member, dict) and member.get('name'):
            cast.append({
                'name': sanitise_string(member['name'], 100),
                'character': sanitise_string(member.get('character', ''), 100),
                'order': int(member.get('order', 99))
            })

    # Geo-location for cinema (if provided)
    cinema_location = None
    loc_data = data.get('cinema_location')
    if loc_data and loc_data.get('lat') is not None and loc_data.get('lng') is not None:
        cinema_location = {
            'type': 'Point',
            'coordinates': [float(loc_data['lng']), float(loc_data['lat'])],
            'name': sanitise_string(loc_data.get('name', ''), 200),
            'address': sanitise_string(loc_data.get('address', ''), 300)
        }

    new_movie = {
        'title': title,
        'year': year,
        'genres': [sanitise_string(g, 50) for g in data['genres']],
        'director': director,
        'cast': cast,
        'plot': sanitise_string(data.get('plot', ''), 2000),
        'runtime_mins': int(data['runtime_mins']) if data.get('runtime_mins') else None,
        'language': sanitise_string(data.get('language', 'English'), 50),
        'country': sanitise_string(data.get('country', ''), 100),
        'poster_url': sanitise_string(data.get('poster_url', ''), 500),
        'trailer_url': sanitise_string(data.get('trailer_url', ''), 500),
        'cinema_location': cinema_location,
        'avg_rating': 0.0,
        'review_count': 0,
        'created_at': datetime.utcnow(),
        'updated_at': datetime.utcnow()
    }
    result = movies.insert_one(new_movie)
    return build_response(
        data={'movie_id': str(result.inserted_id)},
        message=f'Movie "{title}" added successfully.',
        status=201
    )


@app.route('/api/v1/movies/<movie_id>', methods=['PUT'])
@admin_required
def update_movie(current_user, movie_id):
    """
    PUT /api/v1/movies/<movie_id>
    Admin-only: update movie details.
    """
    oid = parse_object_id(movie_id)
    if not oid:
        return build_response(status=400, error='Invalid movie ID format.')

    data = request.get_json()
    if not data:
        return build_response(status=400, error='Request body must be JSON.')

    allowed = ['title', 'year', 'genres', 'director', 'plot', 'runtime_mins',
               'language', 'country', 'poster_url', 'trailer_url']
    update_fields = {'updated_at': datetime.utcnow()}
    for field in allowed:
        if field in data:
            if field in ['title', 'director', 'plot', 'language', 'country', 'poster_url', 'trailer_url']:
                update_fields[field] = sanitise_string(data[field], 2000)
            elif field == 'year':
                try:
                    update_fields[field] = int(data[field])
                except (ValueError, TypeError):
                    return build_response(status=400, error='Year must be an integer.')
            elif field == 'runtime_mins':
                try:
                    update_fields[field] = int(data[field])
                except (ValueError, TypeError):
                    return build_response(status=400, error='runtime_mins must be an integer.')
            elif field == 'genres':
                if not isinstance(data[field], list):
                    return build_response(status=400, error='genres must be a list.')
                update_fields[field] = [sanitise_string(g, 50) for g in data[field]]

    result = movies.update_one({'_id': oid}, {'$set': update_fields})
    if result.matched_count == 0:
        return build_response(status=404, error='Movie not found.')
    return build_response(message='Movie updated successfully.')


@app.route('/api/v1/movies/<movie_id>', methods=['DELETE'])
@admin_required
def delete_movie(current_user, movie_id):
    """
    DELETE /api/v1/movies/<movie_id>
    Admin-only: delete a movie and all associated reviews.
    """
    oid = parse_object_id(movie_id)
    if not oid:
        return build_response(status=400, error='Invalid movie ID format.')

    result = movies.delete_one({'_id': oid})
    if result.deleted_count == 0:
        return build_response(status=404, error='Movie not found.')
    deleted_reviews = reviews.delete_many({'movie_id': movie_id})
    return build_response(
        message=f'Movie and {deleted_reviews.deleted_count} associated review(s) deleted.'
    )


@app.route('/api/v1/movies/<movie_id>/cast', methods=['POST'])
@admin_required
def add_cast_member(current_user, movie_id):
    """
    POST /api/v1/movies/<movie_id>/cast
    Admin-only: add a cast member to a movie (sub-document operation).
    Body: { name, character, order }
    """
    oid = parse_object_id(movie_id)
    if not oid:
        return build_response(status=400, error='Invalid movie ID format.')

    data = request.get_json()
    if not data or not data.get('name'):
        return build_response(status=400, error='Cast member name is required.')

    cast_member = {
        'name': sanitise_string(data['name'], 100),
        'character': sanitise_string(data.get('character', ''), 100),
        'order': int(data.get('order', 99))
    }
    result = movies.update_one({'_id': oid}, {'$push': {'cast': cast_member}})
    if result.matched_count == 0:
        return build_response(status=404, error='Movie not found.')
    return build_response(message='Cast member added.', status=201)


@app.route('/api/v1/movies/nearby', methods=['GET'])
def get_nearby_cinemas():
    """
    GET /api/v1/movies/nearby?lat=<lat>&lng=<lng>&max_distance=<metres>
    Geo-spatial query: find movies with cinema locations near a coordinate.
    """
    try:
        lat = float(request.args.get('lat'))
        lng = float(request.args.get('lng'))
    except (TypeError, ValueError):
        return build_response(status=400, error='lat and lng query parameters are required and must be numbers.')

    max_distance = int(request.args.get('max_distance', 10000))  # Default 10 km

    results = list(movies.find({
        'cinema_location': {
            '$near': {
                '$geometry': {'type': 'Point', 'coordinates': [lng, lat]},
                '$maxDistance': max_distance
            }
        }
    }, {'title': 1, 'year': 1, 'cinema_location': 1, 'avg_rating': 1, 'genres': 1}))

    for doc in results:
        doc['_id'] = str(doc['_id'])
    return build_response(data={'nearby_movies': results, 'search_radius_m': max_distance})


# ═══════════════════════════════════════════════════════════════════════════════
# REVIEW ENDPOINTS
# ═══════════════════════════════════════════════════════════════════════════════

@app.route('/api/v1/movies/<movie_id>/reviews', methods=['GET'])
def get_movie_reviews(movie_id):
    """
    GET /api/v1/movies/<movie_id>/reviews
    Retrieve paginated reviews for a specific movie.
    Query params: page, per_page, sort_by (date|rating), order (asc|desc)
    """
    oid = parse_object_id(movie_id)
    if not oid:
        return build_response(status=400, error='Invalid movie ID format.')

    if not movies.find_one({'_id': oid}):
        return build_response(status=404, error='Movie not found.')

    page = max(1, int(request.args.get('page', 1)))
    per_page = min(50, max(1, int(request.args.get('per_page', 10))))
    sort_by = request.args.get('sort_by', 'date')
    order = DESCENDING if request.args.get('order', 'desc') == 'desc' else ASCENDING

    sort_map = {'date': 'created_at', 'rating': 'rating'}
    sort_field = sort_map.get(sort_by, 'created_at')

    total = reviews.count_documents({'movie_id': movie_id})
    movie_reviews = list(
        reviews.find({'movie_id': movie_id})
        .sort(sort_field, order)
        .skip((page - 1) * per_page)
        .limit(per_page)
    )
    for r in movie_reviews:
        r['_id'] = str(r['_id'])
        r['created_at'] = r.get('created_at', '').isoformat() if r.get('created_at') else None

    return build_response(data={
        'movie_id': movie_id,
        'reviews': movie_reviews,
        'page': page,
        'per_page': per_page,
        'total_reviews': total
    })


@app.route('/api/v1/movies/<movie_id>/reviews', methods=['POST'])
@token_required
def add_review(current_user, movie_id):
    """
    POST /api/v1/movies/<movie_id>/reviews
    Authenticated: post a review for a movie.
    Body: { rating (1-5), title, body }
    One review per user per movie.
    """
    oid = parse_object_id(movie_id)
    if not oid:
        return build_response(status=400, error='Invalid movie ID format.')

    movie = movies.find_one({'_id': oid})
    if not movie:
        return build_response(status=404, error='Movie not found.')

    if reviews.find_one({'movie_id': movie_id, 'user_id': str(current_user['_id'])}):
        return build_response(status=409, error='You have already reviewed this movie.')

    data = request.get_json()
    if not data:
        return build_response(status=400, error='Request body must be JSON.')

    required = ['rating', 'title', 'body']
    missing = [f for f in required if f not in data]
    if missing:
        return build_response(status=400, error=f"Missing required fields: {', '.join(missing)}")

    try:
        rating = float(data['rating'])
        if not (1 <= rating <= 5):
            raise ValueError
    except (ValueError, TypeError):
        return build_response(status=400, error='Rating must be a number between 1 and 5.')

    review_title = sanitise_string(data['title'], 200)
    review_body = sanitise_string(data['body'], 3000)
    if not review_body or len(review_body) < 10:
        return build_response(status=400, error='Review body must be at least 10 characters.')

    new_review = {
        'movie_id': movie_id,
        'movie_title': movie['title'],
        'user_id': str(current_user['_id']),
        'username': current_user['username'],
        'rating': round(rating, 1),
        'title': review_title,
        'body': review_body,
        'helpful_votes': 0,
        'spoiler': bool(data.get('spoiler', False)),
        'created_at': datetime.utcnow(),
        'updated_at': datetime.utcnow()
    }
    result = reviews.insert_one(new_review)

    # Update the movie's aggregate rating
    all_ratings = list(reviews.find({'movie_id': movie_id}, {'rating': 1}))
    avg = sum(r['rating'] for r in all_ratings) / len(all_ratings)
    movies.update_one({'_id': oid}, {
        '$set': {'avg_rating': round(avg, 2)},
        '$inc': {'review_count': 1}
    })
    users.update_one({'_id': current_user['_id']}, {'$inc': {'review_count': 1}})

    return build_response(
        data={'review_id': str(result.inserted_id)},
        message='Review submitted successfully.',
        status=201
    )


@app.route('/api/v1/reviews/<review_id>', methods=['PUT'])
@token_required
def update_review(current_user, review_id):
    """
    PUT /api/v1/reviews/<review_id>
    Authenticated: update own review (rating, title, body).
    """
    oid = parse_object_id(review_id)
    if not oid:
        return build_response(status=400, error='Invalid review ID format.')

    review = reviews.find_one({'_id': oid})
    if not review:
        return build_response(status=404, error='Review not found.')
    if review['user_id'] != str(current_user['_id']):
        return build_response(status=403, error='You can only edit your own reviews.')

    data = request.get_json()
    if not data:
        return build_response(status=400, error='Request body must be JSON.')

    update_fields = {'updated_at': datetime.utcnow()}
    if 'rating' in data:
        try:
            rating = float(data['rating'])
            if not (1 <= rating <= 5):
                raise ValueError
            update_fields['rating'] = round(rating, 1)
        except (ValueError, TypeError):
            return build_response(status=400, error='Rating must be a number between 1 and 5.')
    if 'title' in data:
        update_fields['title'] = sanitise_string(data['title'], 200)
    if 'body' in data:
        body = sanitise_string(data['body'], 3000)
        if len(body) < 10:
            return build_response(status=400, error='Review body must be at least 10 characters.')
        update_fields['body'] = body
    if 'spoiler' in data:
        update_fields['spoiler'] = bool(data['spoiler'])

    reviews.update_one({'_id': oid}, {'$set': update_fields})

    # Recalculate average if rating changed
    if 'rating' in update_fields:
        movie_id = review['movie_id']
        all_ratings = list(reviews.find({'movie_id': movie_id}, {'rating': 1}))
        avg = sum(r['rating'] for r in all_ratings) / len(all_ratings)
        movies.update_one({'_id': parse_object_id(movie_id)}, {
            '$set': {'avg_rating': round(avg, 2)}
        })

    return build_response(message='Review updated successfully.')


@app.route('/api/v1/reviews/<review_id>', methods=['DELETE'])
@token_required
def delete_review(current_user, review_id):
    """
    DELETE /api/v1/reviews/<review_id>
    Authenticated: delete own review (admins can delete any review).
    """
    oid = parse_object_id(review_id)
    if not oid:
        return build_response(status=400, error='Invalid review ID format.')

    review = reviews.find_one({'_id': oid})
    if not review:
        return build_response(status=404, error='Review not found.')

    if review['user_id'] != str(current_user['_id']) and current_user.get('role') != 'admin':
        return build_response(status=403, error='You can only delete your own reviews.')

    reviews.delete_one({'_id': oid})

    # Recalculate average rating
    movie_id = review['movie_id']
    movie_oid = parse_object_id(movie_id)
    remaining = list(reviews.find({'movie_id': movie_id}, {'rating': 1}))
    avg = round(sum(r['rating'] for r in remaining) / len(remaining), 2) if remaining else 0.0
    movies.update_one({'_id': movie_oid}, {
        '$set': {'avg_rating': avg},
        '$inc': {'review_count': -1}
    })
    users.update_one({'_id': current_user['_id']}, {'$inc': {'review_count': -1}})

    return build_response(message='Review deleted successfully.')


@app.route('/api/v1/reviews/<review_id>/vote', methods=['POST'])
@token_required
def vote_review_helpful(current_user, review_id):
    """
    POST /api/v1/reviews/<review_id>/vote
    Authenticated: mark a review as helpful (increment helpful_votes).
    """
    oid = parse_object_id(review_id)
    if not oid:
        return build_response(status=400, error='Invalid review ID format.')

    review = reviews.find_one({'_id': oid})
    if not review:
        return build_response(status=404, error='Review not found.')

    if review['user_id'] == str(current_user['_id']):
        return build_response(status=400, error='You cannot vote on your own review.')

    reviews.update_one({'_id': oid}, {'$inc': {'helpful_votes': 1}})
    return build_response(message='Vote recorded.')


@app.route('/api/v1/users/<user_id>/reviews', methods=['GET'])
def get_user_reviews(user_id):
    """
    GET /api/v1/users/<user_id>/reviews
    Retrieve all reviews written by a specific user.
    """
    page = max(1, int(request.args.get('page', 1)))
    per_page = min(50, max(1, int(request.args.get('per_page', 10))))
    total = reviews.count_documents({'user_id': user_id})
    user_reviews = list(
        reviews.find({'user_id': user_id})
        .sort('created_at', DESCENDING)
        .skip((page - 1) * per_page)
        .limit(per_page)
    )
    for r in user_reviews:
        r['_id'] = str(r['_id'])
        r['created_at'] = r.get('created_at', '').isoformat() if r.get('created_at') else None
    return build_response(data={'reviews': user_reviews, 'total': total, 'page': page})


# ═══════════════════════════════════════════════════════════════════════════════
# WATCHLIST ENDPOINTS
# ═══════════════════════════════════════════════════════════════════════════════

@app.route('/api/v1/users/<user_id>/watchlist', methods=['GET'])
@token_required
def get_watchlist(current_user, user_id):
    """
    GET /api/v1/users/<user_id>/watchlist
    Retrieve the authenticated user's watchlist.
    """
    if str(current_user['_id']) != user_id:
        return build_response(status=403, error='You can only view your own watchlist.')

    watchlist_doc = watchlists.find_one({'user_id': user_id})
    if not watchlist_doc:
        return build_response(data={'watchlist': [], 'count': 0})

    items = watchlist_doc.get('movies', [])
    return build_response(data={'watchlist': items, 'count': len(items)})


@app.route('/api/v1/users/<user_id>/watchlist', methods=['POST'])
@token_required
def add_to_watchlist(current_user, user_id):
    """
    POST /api/v1/users/<user_id>/watchlist
    Add a movie to the watchlist.
    Body: { movie_id }
    """
    if str(current_user['_id']) != user_id:
        return build_response(status=403, error='You can only modify your own watchlist.')

    data = request.get_json()
    if not data or not data.get('movie_id'):
        return build_response(status=400, error='movie_id is required.')

    movie_oid = parse_object_id(data['movie_id'])
    if not movie_oid:
        return build_response(status=400, error='Invalid movie_id format.')

    movie = movies.find_one({'_id': movie_oid}, {'title': 1, 'year': 1, 'poster_url': 1})
    if not movie:
        return build_response(status=404, error='Movie not found.')

    watchlist_doc = watchlists.find_one({'user_id': user_id})
    if watchlist_doc:
        existing_ids = [m['movie_id'] for m in watchlist_doc.get('movies', [])]
        if data['movie_id'] in existing_ids:
            return build_response(status=409, error='Movie is already in your watchlist.')

    entry = {
        'movie_id': data['movie_id'],
        'title': movie['title'],
        'year': movie.get('year'),
        'poster_url': movie.get('poster_url'),
        'added_at': datetime.utcnow().isoformat(),
        'watched': False
    }
    watchlists.update_one(
        {'user_id': user_id},
        {'$push': {'movies': entry}, '$setOnInsert': {'user_id': user_id}},
        upsert=True
    )
    return build_response(message=f'"{movie["title"]}" added to watchlist.', status=201)


@app.route('/api/v1/users/<user_id>/watchlist/<movie_id>', methods=['PATCH'])
@token_required
def mark_watched(current_user, user_id, movie_id):
    """
    PATCH /api/v1/users/<user_id>/watchlist/<movie_id>
    Toggle the watched status of a movie in the watchlist.
    Body: { watched: true|false }
    """
    if str(current_user['_id']) != user_id:
        return build_response(status=403, error='You can only modify your own watchlist.')

    data = request.get_json()
    watched = bool(data.get('watched', True)) if data else True

    result = watchlists.update_one(
        {'user_id': user_id, 'movies.movie_id': movie_id},
        {'$set': {'movies.$.watched': watched}}
    )
    if result.matched_count == 0:
        return build_response(status=404, error='Movie not found in watchlist.')
    return build_response(message=f'Watched status updated to {watched}.')


@app.route('/api/v1/users/<user_id>/watchlist/<movie_id>', methods=['DELETE'])
@token_required
def remove_from_watchlist(current_user, user_id, movie_id):
    """
    DELETE /api/v1/users/<user_id>/watchlist/<movie_id>
    Remove a movie from the watchlist.
    """
    if str(current_user['_id']) != user_id:
        return build_response(status=403, error='You can only modify your own watchlist.')

    result = watchlists.update_one(
        {'user_id': user_id},
        {'$pull': {'movies': {'movie_id': movie_id}}}
    )
    if result.matched_count == 0:
        return build_response(status=404, error='Watchlist not found.')
    return build_response(message='Movie removed from watchlist.')


# ═══════════════════════════════════════════════════════════════════════════════
# UTILITY ENDPOINTS
# ═══════════════════════════════════════════════════════════════════════════════

@app.route('/api/v1/health', methods=['GET'])
def health_check():
    """GET /api/v1/health — simple health check."""
    try:
        client.admin.command('ping')
        db_status = 'connected'
    except Exception:
        db_status = 'disconnected'
    return build_response(data={
        'api': 'CineVault API',
        'version': '1.0.0',
        'database': db_status,
        'timestamp': datetime.utcnow().isoformat()
    })


@app.errorhandler(404)
def not_found(e):
    return build_response(status=404, error='The requested endpoint does not exist.')


@app.errorhandler(405)
def method_not_allowed(e):
    return build_response(status=405, error='HTTP method not allowed on this endpoint.')


@app.errorhandler(500)
def server_error(e):
    return build_response(status=500, error='An unexpected server error occurred.')


# ─── Database Indexes (run once at startup) ──────────────────────────────────

def create_indexes():
    """Create all necessary MongoDB indexes."""
    # Movies
    movies.create_index([('title', ASCENDING), ('year', ASCENDING)], unique=True)
    movies.create_index([('genres', ASCENDING)])
    movies.create_index([('avg_rating', DESCENDING)])
    movies.create_index([('year', DESCENDING)])
    movies.create_index([('title', 'text'), ('plot', 'text')], name='movie_text_index')
    movies.create_index([('cinema_location', GEOSPHERE)])

    # Users
    users.create_index([('email', ASCENDING)], unique=True)
    users.create_index([('username', ASCENDING)], unique=True)

    # Reviews
    reviews.create_index([('movie_id', ASCENDING)])
    reviews.create_index([('user_id', ASCENDING)])
    reviews.create_index([('movie_id', ASCENDING), ('user_id', ASCENDING)], unique=True)
    reviews.create_index([('rating', DESCENDING)])

    # Watchlists
    watchlists.create_index([('user_id', ASCENDING)], unique=True)


if __name__ == '__main__':
    create_indexes()
    app.run(debug=True, host='0.0.0.0', port=5000)