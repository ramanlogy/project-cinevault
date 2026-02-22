"""
seed_data.py — Populate the CineVault MongoDB database with sample data.
Run: python seed_data.py
"""

from pymongo import MongoClient, ASCENDING, DESCENDING, GEOSPHERE
import bcrypt
from datetime import datetime, timedelta
import random

client = MongoClient('mongodb://localhost:27017/')
db = client['cinevault']

movies_col = db['movies']
users_col = db['users']
reviews_col = db['reviews']
watchlists_col = db['watchlists']

# ── Clear existing data ───────────────────────────────────────────────────────
print("Clearing existing collections...")
movies_col.drop()
users_col.drop()
reviews_col.drop()
watchlists_col.drop()

# ── Recreate indexes ──────────────────────────────────────────────────────────
movies_col.create_index([('title', ASCENDING), ('year', ASCENDING)], unique=True)
movies_col.create_index([('genres', ASCENDING)])
movies_col.create_index([('avg_rating', DESCENDING)])
movies_col.create_index([('year', DESCENDING)])
movies_col.create_index([('title', 'text'), ('plot', 'text')], name='movie_text_index')
movies_col.create_index([('cinema_location', GEOSPHERE)])
users_col.create_index([('email', ASCENDING)], unique=True)
users_col.create_index([('username', ASCENDING)], unique=True)
reviews_col.create_index([('movie_id', ASCENDING)])
reviews_col.create_index([('user_id', ASCENDING)])
reviews_col.create_index([('movie_id', ASCENDING), ('user_id', ASCENDING)], unique=True)
watchlists_col.create_index([('user_id', ASCENDING)], unique=True)

# ── Movies ────────────────────────────────────────────────────────────────────
movie_data = [
    {
        'title': 'The Shawshank Redemption',
        'year': 1994,
        'genres': ['Drama'],
        'director': 'Frank Darabont',
        'cast': [
            {'name': 'Tim Robbins', 'character': 'Andy Dufresne', 'order': 1},
            {'name': 'Morgan Freeman', 'character': 'Ellis Boyd "Red" Redding', 'order': 2}
        ],
        'plot': 'Two imprisoned men bond over a number of years, finding solace and eventual redemption through acts of common decency.',
        'runtime_mins': 142,
        'language': 'English',
        'country': 'USA',
        'poster_url': 'https://example.com/posters/shawshank.jpg',
        'trailer_url': 'https://www.youtube.com/watch?v=6hB3S9bIaco',
        'cinema_location': {'type': 'Point', 'coordinates': [-5.9301, 54.5973], 'name': 'Odeon Belfast', 'address': 'Victoria Square, Belfast, BT1 4QG'},
        'avg_rating': 0.0,
        'review_count': 0,
        'created_at': datetime.utcnow(),
        'updated_at': datetime.utcnow()
    },
    {
        'title': 'The Godfather',
        'year': 1972,
        'genres': ['Crime', 'Drama'],
        'director': 'Francis Ford Coppola',
        'cast': [
            {'name': 'Marlon Brando', 'character': 'Vito Corleone', 'order': 1},
            {'name': 'Al Pacino', 'character': 'Michael Corleone', 'order': 2},
            {'name': 'James Caan', 'character': 'Sonny Corleone', 'order': 3}
        ],
        'plot': 'The aging patriarch of an organized crime dynasty in postwar New York City transfers control of his empire to his reluctant youngest son.',
        'runtime_mins': 175,
        'language': 'English',
        'country': 'USA',
        'poster_url': 'https://example.com/posters/godfather.jpg',
        'trailer_url': 'https://www.youtube.com/watch?v=sY1S34973zA',
        'cinema_location': {'type': 'Point', 'coordinates': [-6.2691, 53.3498], 'name': 'Cineworld Dublin', 'address': 'Parnell Street, Dublin 1'},
        'avg_rating': 0.0,
        'review_count': 0,
        'created_at': datetime.utcnow(),
        'updated_at': datetime.utcnow()
    },
    {
        'title': 'The Dark Knight',
        'year': 2008,
        'genres': ['Action', 'Crime', 'Drama'],
        'director': 'Christopher Nolan',
        'cast': [
            {'name': 'Christian Bale', 'character': 'Bruce Wayne / Batman', 'order': 1},
            {'name': 'Heath Ledger', 'character': 'The Joker', 'order': 2},
            {'name': 'Aaron Eckhart', 'character': 'Harvey Dent', 'order': 3}
        ],
        'plot': 'When the menace known as the Joker wreaks havoc and chaos on the people of Gotham, Batman must accept one of the greatest psychological and physical tests of his ability to fight injustice.',
        'runtime_mins': 152,
        'language': 'English',
        'country': 'USA',
        'poster_url': 'https://example.com/posters/dark_knight.jpg',
        'trailer_url': 'https://www.youtube.com/watch?v=EXeTwQWrcwY',
        'cinema_location': {'type': 'Point', 'coordinates': [-1.8904, 52.4862], 'name': 'Vue Birmingham', 'address': 'The Mailbox, Birmingham, B1 1RF'},
        'avg_rating': 0.0,
        'review_count': 0,
        'created_at': datetime.utcnow(),
        'updated_at': datetime.utcnow()
    },
    {
        'title': 'Schindler\'s List',
        'year': 1993,
        'genres': ['Biography', 'Drama', 'History'],
        'director': 'Steven Spielberg',
        'cast': [
            {'name': 'Liam Neeson', 'character': 'Oskar Schindler', 'order': 1},
            {'name': 'Ben Kingsley', 'character': 'Itzhak Stern', 'order': 2},
            {'name': 'Ralph Fiennes', 'character': 'Amon Göth', 'order': 3}
        ],
        'plot': 'In German-occupied Poland during World War II, Oskar Schindler gradually becomes concerned for his Jewish workforce after witnessing their persecution by the Nazis.',
        'runtime_mins': 195,
        'language': 'English',
        'country': 'USA',
        'poster_url': 'https://example.com/posters/schindlers_list.jpg',
        'trailer_url': 'https://www.youtube.com/watch?v=gG22XNhtnoY',
        'cinema_location': None,
        'avg_rating': 0.0,
        'review_count': 0,
        'created_at': datetime.utcnow(),
        'updated_at': datetime.utcnow()
    },
    {
        'title': 'Pulp Fiction',
        'year': 1994,
        'genres': ['Crime', 'Drama'],
        'director': 'Quentin Tarantino',
        'cast': [
            {'name': 'John Travolta', 'character': 'Vincent Vega', 'order': 1},
            {'name': 'Samuel L. Jackson', 'character': 'Jules Winnfield', 'order': 2},
            {'name': 'Uma Thurman', 'character': 'Mia Wallace', 'order': 3}
        ],
        'plot': 'The lives of two mob hitmen, a boxer, a gangster and his wife, and a pair of diner bandits intertwine in four tales of violence and redemption.',
        'runtime_mins': 154,
        'language': 'English',
        'country': 'USA',
        'poster_url': 'https://example.com/posters/pulp_fiction.jpg',
        'trailer_url': 'https://www.youtube.com/watch?v=s7EdQ4FqbhY',
        'cinema_location': {'type': 'Point', 'coordinates': [-0.1276, 51.5074], 'name': 'BFI Southbank', 'address': 'Belvedere Rd, London SE1 8XT'},
        'avg_rating': 0.0,
        'review_count': 0,
        'created_at': datetime.utcnow(),
        'updated_at': datetime.utcnow()
    },
    {
        'title': 'The Lord of the Rings: The Return of the King',
        'year': 2003,
        'genres': ['Adventure', 'Drama', 'Fantasy'],
        'director': 'Peter Jackson',
        'cast': [
            {'name': 'Elijah Wood', 'character': 'Frodo Baggins', 'order': 1},
            {'name': 'Ian McKellen', 'character': 'Gandalf', 'order': 2},
            {'name': 'Viggo Mortensen', 'character': 'Aragorn', 'order': 3}
        ],
        'plot': 'Gandalf and Aragorn lead the World of Men against Sauron\'s army to draw his gaze from Frodo and Sam as they approach Mount Doom with the One Ring.',
        'runtime_mins': 201,
        'language': 'English',
        'country': 'New Zealand',
        'poster_url': 'https://example.com/posters/lotr_rotk.jpg',
        'trailer_url': 'https://www.youtube.com/watch?v=r5X-hFf6Bwo',
        'cinema_location': None,
        'avg_rating': 0.0,
        'review_count': 0,
        'created_at': datetime.utcnow(),
        'updated_at': datetime.utcnow()
    },
    {
        'title': 'Inception',
        'year': 2010,
        'genres': ['Action', 'Adventure', 'Sci-Fi'],
        'director': 'Christopher Nolan',
        'cast': [
            {'name': 'Leonardo DiCaprio', 'character': 'Cobb', 'order': 1},
            {'name': 'Joseph Gordon-Levitt', 'character': 'Arthur', 'order': 2},
            {'name': 'Elliot Page', 'character': 'Ariadne', 'order': 3}
        ],
        'plot': 'A thief who steals corporate secrets through the use of dream-sharing technology is given the inverse task of planting an idea into the mind of a C.E.O.',
        'runtime_mins': 148,
        'language': 'English',
        'country': 'USA',
        'poster_url': 'https://example.com/posters/inception.jpg',
        'trailer_url': 'https://www.youtube.com/watch?v=YoHD9XEInc0',
        'cinema_location': {'type': 'Point', 'coordinates': [-2.2426, 53.4808], 'name': 'Odeon Manchester', 'address': 'The Printworks, Manchester, M4 2BS'},
        'avg_rating': 0.0,
        'review_count': 0,
        'created_at': datetime.utcnow(),
        'updated_at': datetime.utcnow()
    },
    {
        'title': 'Interstellar',
        'year': 2014,
        'genres': ['Adventure', 'Drama', 'Sci-Fi'],
        'director': 'Christopher Nolan',
        'cast': [
            {'name': 'Matthew McConaughey', 'character': 'Cooper', 'order': 1},
            {'name': 'Anne Hathaway', 'character': 'Brand', 'order': 2},
            {'name': 'Jessica Chastain', 'character': 'Murph', 'order': 3}
        ],
        'plot': 'A team of explorers travel through a wormhole in space in an attempt to ensure humanity\'s survival.',
        'runtime_mins': 169,
        'language': 'English',
        'country': 'USA',
        'poster_url': 'https://example.com/posters/interstellar.jpg',
        'trailer_url': 'https://www.youtube.com/watch?v=zSWdZVtXT7E',
        'cinema_location': None,
        'avg_rating': 0.0,
        'review_count': 0,
        'created_at': datetime.utcnow(),
        'updated_at': datetime.utcnow()
    },
    {
        'title': 'Parasite',
        'year': 2019,
        'genres': ['Comedy', 'Drama', 'Thriller'],
        'director': 'Bong Joon-ho',
        'cast': [
            {'name': 'Song Kang-ho', 'character': 'Ki-taek', 'order': 1},
            {'name': 'Lee Sun-kyun', 'character': 'Park Dong-ik', 'order': 2},
            {'name': 'Cho Yeo-jeong', 'character': 'Choi Yeon-gyo', 'order': 3}
        ],
        'plot': 'Greed and class discrimination threaten the newly formed symbiotic relationship between the wealthy Park family and the destitute Kim clan.',
        'runtime_mins': 132,
        'language': 'Korean',
        'country': 'South Korea',
        'poster_url': 'https://example.com/posters/parasite.jpg',
        'trailer_url': 'https://www.youtube.com/watch?v=5xH0HfJHsaY',
        'cinema_location': {'type': 'Point', 'coordinates': [-3.1791, 55.9533], 'name': 'Filmhouse Edinburgh', 'address': '88 Lothian Road, Edinburgh, EH3 9BZ'},
        'avg_rating': 0.0,
        'review_count': 0,
        'created_at': datetime.utcnow(),
        'updated_at': datetime.utcnow()
    },
    {
        'title': 'The Matrix',
        'year': 1999,
        'genres': ['Action', 'Sci-Fi'],
        'director': 'Lana Wachowski',
        'cast': [
            {'name': 'Keanu Reeves', 'character': 'Neo', 'order': 1},
            {'name': 'Laurence Fishburne', 'character': 'Morpheus', 'order': 2},
            {'name': 'Carrie-Anne Moss', 'character': 'Trinity', 'order': 3}
        ],
        'plot': 'When a beautiful stranger leads computer hacker Neo to a forbidding underworld, he discovers the shocking truth: the life he knows is the elaborate deception of an evil cyber-intelligence.',
        'runtime_mins': 136,
        'language': 'English',
        'country': 'USA',
        'poster_url': 'https://example.com/posters/the_matrix.jpg',
        'trailer_url': 'https://www.youtube.com/watch?v=vKQi3bBA1y8',
        'cinema_location': {'type': 'Point', 'coordinates': [-3.1883, 51.4816], 'name': 'Vue Cardiff', 'address': 'Mary Ann Street, Cardiff, CF10 2EN'},
        'avg_rating': 0.0,
        'review_count': 0,
        'created_at': datetime.utcnow(),
        'updated_at': datetime.utcnow()
    },
]

inserted_movies = movies_col.insert_many(movie_data)
movie_ids = [str(i) for i in inserted_movies.inserted_ids]
print(f"Inserted {len(movie_ids)} movies.")

# ── Users ─────────────────────────────────────────────────────────────────────

def make_user(username, email, name, password, role='user', bio=None, genres=None):
    return {
        'username': username,
        'email': email,
        'name': name,
        'password': bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()),
        'role': role,
        'avatar_url': f'https://example.com/avatars/{username}.jpg',
        'bio': bio,
        'joined_at': datetime.utcnow() - timedelta(days=random.randint(10, 365)),
        'review_count': 0,
        'favourite_genres': genres or []
    }

user_data = [
    make_user('admin_user', 'admin@cinevault.com', 'Admin User', 'AdminPass123!', role='admin',
              bio='Platform administrator.', genres=['Drama', 'Sci-Fi']),
    make_user('john_doe', 'john@example.com', 'John Doe', 'Password123!',
              bio='Huge fan of Nolan films and anything sci-fi.', genres=['Sci-Fi', 'Action']),
    make_user('jane_smith', 'jane@example.com', 'Jane Smith', 'Password123!',
              bio='Classic cinema enthusiast. Prefer character-driven dramas.', genres=['Drama', 'Biography']),
    make_user('movie_buff', 'buff@example.com', 'Alex Turner', 'Password123!',
              bio='Watched over 2000 films. Love all genres.', genres=['Crime', 'Thriller']),
    make_user('cineclub', 'cineclub@example.com', 'Cine Club', 'Password123!',
              bio='We watch and review films together every Friday.', genres=['Fantasy', 'Adventure']),
]

inserted_users = users_col.insert_many(user_data)
user_ids = [str(i) for i in inserted_users.inserted_ids]
print(f"Inserted {len(user_ids)} users.")

# ── Reviews ───────────────────────────────────────────────────────────────────

review_pool = [
    # (movie_idx, user_idx, rating, title, body)
    (0, 1, 5.0, 'A timeless masterpiece', 'Shawshank is one of those rare films that gets better every time you watch it. Freeman and Robbins deliver career-defining performances.'),
    (0, 2, 4.5, 'Deeply moving', 'A beautifully crafted story about hope and perseverance. The pacing is slow but every scene matters. Absolutely essential cinema.'),
    (0, 3, 5.0, 'Perfect in every way', 'I have never found a single flaw in this film after a dozen viewings. The script, acting, and direction are all flawless.'),
    (1, 1, 5.0, 'The greatest film ever made', 'Coppola\'s direction and Brando\'s performance are iconic. The Godfather redefined what cinema could achieve.'),
    (1, 2, 4.0, 'Epic crime saga', 'Compelling storytelling across three hours. The transformation of Michael Corleone is one of cinema\'s greatest character arcs.'),
    (2, 1, 5.0, 'Heath Ledger is extraordinary', 'The Dark Knight transcends the superhero genre. Ledger\'s Joker is one of cinema\'s all-time great performances.'),
    (2, 3, 4.5, 'Nolan at his best', 'A relentless, intelligent thriller. The practical effects and Hans Zimmer score are outstanding.'),
    (3, 2, 5.0, 'Harrowing and essential', 'Schindler\'s List is the most important film Spielberg ever made. Devastating but crucial viewing for everyone.'),
    (3, 4, 4.5, 'Brutal and beautiful', 'Shot in black and white with striking effect. Neeson gives the performance of his career. Required viewing.'),
    (4, 1, 4.5, 'Non-linear storytelling at its finest', 'Tarantino\'s masterwork. The dialogue crackles and the performances are unforgettable. Still fresh decades later.'),
    (4, 3, 4.0, 'Cool but occasionally indulgent', 'Undeniably stylish and brilliantly written. Some segments work better than others but as a whole it is a classic.'),
    (5, 4, 5.0, 'The greatest fantasy ever filmed', 'Jackson\'s trilogy concludes in breathtaking fashion. The Battle of Pelennor Fields alone earns five stars.'),
    (6, 2, 4.5, 'A mind-bending experience', 'Nolan builds an intricate world and keeps you guessing throughout. The zero-gravity corridor fight is genuinely astonishing.'),
    (6, 4, 5.0, 'Rewatchable cinema gold', 'Inception rewards multiple viewings. Each time you notice something new. DiCaprio is magnetic.'),
    (7, 1, 4.0, 'Visually stunning, emotionally rich', 'Interstellar is ambitious and largely succeeds. The docking sequence is pulse-pounding. Hans Zimmer\'s score is phenomenal.'),
    (8, 3, 5.0, 'A genre-defining masterpiece', 'Parasite is unlike anything else. Bong Joon-ho\'s screenplay is a work of genius. The tonal shifts are perfectly handled.'),
    (8, 4, 4.5, 'Brilliant Korean cinema', 'Sharp social commentary wrapped in a gripping thriller. Every character is memorable. Deserved every Oscar it won.'),
    (9, 2, 4.5, 'Revolutionary sci-fi action', 'The Matrix changed cinema forever. The bullet-time sequences are iconic and the philosophy still resonates.'),
    (9, 4, 4.0, 'A landmark of the genre', 'Inventive, stylish, and wildly entertaining. The sequels may have disappointed but this original is close to perfect.'),
]

review_docs = []
for movie_idx, user_idx, rating, title, body in review_pool:
    review_docs.append({
        'movie_id': movie_ids[movie_idx],
        'movie_title': movie_data[movie_idx]['title'],
        'user_id': user_ids[user_idx],
        'username': user_data[user_idx]['username'],
        'rating': rating,
        'title': title,
        'body': body,
        'helpful_votes': random.randint(0, 42),
        'spoiler': False,
        'created_at': datetime.utcnow() - timedelta(days=random.randint(1, 180)),
        'updated_at': datetime.utcnow()
    })

reviews_col.insert_many(review_docs)
print(f"Inserted {len(review_docs)} reviews.")

# Recalculate avg ratings for each movie
for idx, movie_id in enumerate(movie_ids):
    movie_reviews = list(reviews_col.find({'movie_id': movie_id}))
    if movie_reviews:
        avg = round(sum(r['rating'] for r in movie_reviews) / len(movie_reviews), 2)
        movies_col.update_one(
            {'_id': inserted_movies.inserted_ids[idx]},
            {'$set': {'avg_rating': avg, 'review_count': len(movie_reviews)}}
        )
        # Update user review counts
        for r in movie_reviews:
            users_col.update_one({'_id': None}, {})  # placeholder
for u_idx, u_id in enumerate(user_ids):
    count = reviews_col.count_documents({'user_id': u_id})
    users_col.update_one(
        {'_id': inserted_users.inserted_ids[u_idx]},
        {'$set': {'review_count': count}}
    )

# ── Watchlists ────────────────────────────────────────────────────────────────

watchlist_data = [
    {
        'user_id': user_ids[1],
        'movies': [
            {'movie_id': movie_ids[3], 'title': 'Schindler\'s List', 'year': 1993, 'poster_url': None, 'added_at': datetime.utcnow().isoformat(), 'watched': False},
            {'movie_id': movie_ids[5], 'title': 'The Lord of the Rings: The Return of the King', 'year': 2003, 'poster_url': None, 'added_at': datetime.utcnow().isoformat(), 'watched': True},
        ]
    },
    {
        'user_id': user_ids[2],
        'movies': [
            {'movie_id': movie_ids[7], 'title': 'Interstellar', 'year': 2014, 'poster_url': None, 'added_at': datetime.utcnow().isoformat(), 'watched': False},
            {'movie_id': movie_ids[9], 'title': 'The Matrix', 'year': 1999, 'poster_url': None, 'added_at': datetime.utcnow().isoformat(), 'watched': False},
        ]
    }
]
watchlists_col.insert_many(watchlist_data)
print(f"Inserted {len(watchlist_data)} watchlists.")
print("\nDatabase seeded successfully!")
print(f"\nAdmin credentials: admin@cinevault.com / AdminPass123!")
print(f"Test user credentials: john@example.com / Password123!")