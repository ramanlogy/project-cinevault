# CineVault API

**COM661 Full Stack Strategies and Development — Assignment 1**  
*Back-End API: Individual Full Stack Application Development*

---

## Application Overview

**CineVault** is a movie review platform back-end API built with Python Flask and MongoDB. It provides a RESTful API that enables users to browse and search a curated movie catalogue, post and manage reviews, maintain personal watchlists, and access statistical data through aggregation queries. Administrators can manage the full movie catalogue.

The application is designed so that multiple front-end applications (web, mobile, third-party integrations) could consume the API independently.

---

## Technology Stack

| Component | Technology |
|-----------|-----------|
| Language | Python 3.11+ |
| Web Framework | Flask 3.0 |
| Database | MongoDB 7.0 |
| Authentication | JSON Web Tokens (JWT) via PyJWT |
| Password Hashing | bcrypt |
| Testing | Postman (automated collection) |

---

## Installation & Setup

### Prerequisites
- Python 3.11+
- MongoDB 7.0 (running locally on port 27017)
- Node.js (optional, for Postman CLI newman runner)

### 1. Clone / Extract the project
```bash
unzip cinevault-api.zip
cd movie-api
```

### 2. Create a virtual environment
```bash
python -m venv venv
source venv/bin/activate        # macOS / Linux
venv\Scripts\activate           # Windows
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure environment variables
```bash
cp .env.example .env
# Edit .env and update SECRET_KEY for production use
```

### 5. Seed the database
```bash
python seed_data.py
```
This creates 10 movies, 5 users (including 1 admin), ~19 reviews, and 2 watchlists.

**Default credentials:**
- Admin: `admin@cinevault.com` / `AdminPass123!`
- User: `john@example.com` / `Password123!`

### 6. Run the API server
```bash
python app.py
```
Server starts at `http://localhost:5000`

---

## Database Structure

### Collections

#### `movies`
Top-level document representing a film entry.

```json
{
  "_id": "ObjectId",
  "title": "The Dark Knight",
  "year": 2008,
  "genres": ["Action", "Crime", "Drama"],
  "director": "Christopher Nolan",
  "cast": [
    { "name": "Christian Bale", "character": "Bruce Wayne / Batman", "order": 1 }
  ],
  "plot": "When the menace known as the Joker...",
  "runtime_mins": 152,
  "language": "English",
  "country": "USA",
  "poster_url": "https://...",
  "trailer_url": "https://...",
  "cinema_location": {
    "type": "Point",
    "coordinates": [-1.8904, 52.4862],
    "name": "Vue Birmingham",
    "address": "The Mailbox, Birmingham, B1 1RF"
  },
  "avg_rating": 4.75,
  "review_count": 2,
  "created_at": "ISODate",
  "updated_at": "ISODate"
}
```

#### `users`
User account document.

```json
{
  "_id": "ObjectId",
  "username": "john_doe",
  "email": "john@example.com",
  "name": "John Doe",
  "password": "<bcrypt hash>",
  "role": "user",
  "avatar_url": "https://...",
  "bio": "...",
  "favourite_genres": ["Sci-Fi", "Action"],
  "review_count": 3,
  "joined_at": "ISODate"
}
```

#### `reviews`
Review document (references both movie and user by ID).

```json
{
  "_id": "ObjectId",
  "movie_id": "string (Movie ObjectId)",
  "movie_title": "The Dark Knight",
  "user_id": "string (User ObjectId)",
  "username": "john_doe",
  "rating": 5.0,
  "title": "Heath Ledger is extraordinary",
  "body": "The Dark Knight transcends...",
  "helpful_votes": 12,
  "spoiler": false,
  "created_at": "ISODate",
  "updated_at": "ISODate"
}
```

#### `watchlists`
Watchlist with embedded movie references per user.

```json
{
  "_id": "ObjectId",
  "user_id": "string (User ObjectId)",
  "movies": [
    {
      "movie_id": "string",
      "title": "Interstellar",
      "year": 2014,
      "poster_url": "https://...",
      "added_at": "ISODate string",
      "watched": false
    }
  ]
}
```

### Indexes
- `movies`: compound unique index (title + year), text index (title + plot), 2dsphere index (cinema_location), indexes on genres, avg_rating, year
- `users`: unique indexes on email and username
- `reviews`: compound unique index (movie_id + user_id), indexes on movie_id, user_id, rating
- `watchlists`: unique index on user_id

---

## API Endpoint Reference

### Authentication
All protected endpoints require a Bearer JWT token in the `Authorization` header:
```
Authorization: Bearer <token>
```

Tokens are obtained via `POST /api/v1/users/login` and expire after 24 hours.

---

### Health

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| GET | `/api/v1/health` | None | API and database health check |

---

### Users

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| POST | `/api/v1/users/register` | None | Register a new user account |
| POST | `/api/v1/users/login` | None | Login and receive JWT |
| GET | `/api/v1/users/:id` | None | Get public user profile |
| PUT | `/api/v1/users/:id` | User (own) | Update profile fields |
| DELETE | `/api/v1/users/:id` | Admin | Delete user and their reviews |

---

### Movies

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| GET | `/api/v1/movies` | None | Paginated movie list with filters |
| GET | `/api/v1/movies/search?q=` | None | Full-text search |
| GET | `/api/v1/movies/genres` | None | List all distinct genres |
| GET | `/api/v1/movies/top-rated` | None | Top-rated movies (aggregation) |
| GET | `/api/v1/movies/stats` | None | Genre/decade/rating statistics |
| GET | `/api/v1/movies/nearby` | None | Geo-spatial cinema search |
| GET | `/api/v1/movies/:id` | None | Get single movie with cast |
| POST | `/api/v1/movies` | Admin | Add new movie |
| PUT | `/api/v1/movies/:id` | Admin | Update movie details |
| DELETE | `/api/v1/movies/:id` | Admin | Delete movie and its reviews |
| POST | `/api/v1/movies/:id/cast` | Admin | Add cast member (sub-document) |

#### Movie Query Parameters
| Param | Description | Example |
|-------|-------------|---------|
| `page` | Page number (default: 1) | `?page=2` |
| `per_page` | Results per page (max 50, default: 10) | `?per_page=20` |
| `genre` | Filter by genre | `?genre=Drama` |
| `year` | Filter by release year | `?year=2008` |
| `min_rating` | Minimum average rating | `?min_rating=4` |
| `sort_by` | Sort field: title, year, avg_rating | `?sort_by=avg_rating` |
| `order` | asc or desc | `?order=desc` |

---

### Reviews

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| GET | `/api/v1/movies/:id/reviews` | None | Get reviews for a movie (paginated) |
| POST | `/api/v1/movies/:id/reviews` | User | Post a review (one per user per movie) |
| GET | `/api/v1/users/:id/reviews` | None | Get all reviews by a user |
| PUT | `/api/v1/reviews/:id` | User (own) | Edit a review |
| DELETE | `/api/v1/reviews/:id` | User (own) / Admin | Delete a review |
| POST | `/api/v1/reviews/:id/vote` | User | Mark a review as helpful |

---

### Watchlists

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| GET | `/api/v1/users/:id/watchlist` | User (own) | View watchlist |
| POST | `/api/v1/users/:id/watchlist` | User (own) | Add movie to watchlist |
| PATCH | `/api/v1/users/:id/watchlist/:movieId` | User (own) | Mark as watched/unwatched |
| DELETE | `/api/v1/users/:id/watchlist/:movieId` | User (own) | Remove from watchlist |

---

## HTTP Status Codes Used

| Code | Meaning | Usage |
|------|---------|-------|
| 200 | OK | Successful GET, PUT, DELETE, PATCH |
| 201 | Created | Successful POST creating a resource |
| 400 | Bad Request | Validation error, missing fields, invalid format |
| 401 | Unauthorised | Missing or invalid authentication token |
| 403 | Forbidden | Authenticated but lacking required permissions |
| 404 | Not Found | Resource does not exist |
| 405 | Method Not Allowed | Wrong HTTP verb for endpoint |
| 409 | Conflict | Duplicate resource (email, username, duplicate review) |
| 500 | Internal Server Error | Unexpected server-side failure |

---

## Validation

All inputs are validated server-side:
- **Email**: regex format check
- **Password**: minimum 8 characters
- **Username**: 3-50 characters, alphanumeric and underscores only
- **Rating**: float, must be between 1.0 and 5.0 inclusive
- **Year**: integer, 1888 to current year + 5
- **Review body**: minimum 10 characters
- **Strings**: stripped of whitespace, truncated to safe maximum lengths
- **Lists** (genres, cast, favourite_genres): type-checked as arrays
- **ObjectId**: validated before any database query

All responses follow a consistent envelope structure:
```json
{
  "status": 200,
  "data": { ... },
  "message": "Optional success message."
}
```
```json
{
  "status": 400,
  "error": "Descriptive error message explaining what went wrong."
}
```

---

## Advanced Database Queries

| Feature | Implementation |
|---------|---------------|
| Full-text search | MongoDB `$text` index on title + plot with relevance scoring |
| Geo-spatial query | `$near` / `$geometry` on 2dsphere-indexed cinema_location field |
| Aggregation pipeline | Genre breakdown, decade distribution, rating distribution via `$group`, `$unwind`, `$bucket` |
| Top-rated filter | Multi-stage pipeline: `$match` → `$sort` → `$limit` → `$project` |
| Sub-document update | `$push` to cast array, `$pull` from watchlist array, `$set` with positional operator `$` |
| Computed field update | `avg_rating` recalculated after every review insert/update/delete |
| Atomic upsert | Watchlist creation/update via `upsert=True` |

---

## Running Automated Tests (Postman)

1. Import `CineVault_API.postman_collection.json` into Postman.
2. Ensure MongoDB is running and the database is seeded.
3. Start the Flask server (`python app.py`).
4. Open the collection in Postman and click **Run collection**.
5. All 30+ automated tests will execute in sequence, with variables (tokens, IDs) passed between requests automatically.

Alternatively, use the Postman CLI:
```bash
npm install -g newman
newman run CineVault_API.postman_collection.json
```

---

## Exporting MongoDB Collections

```bash
mongoexport --db cinevault --collection movies   --out movies.json   --jsonArray
mongoexport --db cinevault --collection users    --out users.json    --jsonArray
mongoexport --db cinevault --collection reviews  --out reviews.json  --jsonArray
mongoexport --db cinevault --collection watchlists --out watchlists.json --jsonArray
```

---

## Project Structure

```
movie-api/
├── app.py                              # Main Flask application
├── seed_data.py                        # Database seeding script
├── requirements.txt                    # Python dependencies
├── .env.example                        # Environment variable template
├── CineVault_API.postman_collection.json  # Postman test collection
└── README.md                           # This documentation
```