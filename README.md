# Welcome to My Api
***

## Task
The goal is to build a backend that exposes an API over a real dataset of more than
1,000 rows. The API must support user authentication with OAuth tokens, full CRUD on the
data (with reads publicly accessible), pagination limited to 20 elements per page, Redis
caching, documentation, and finally be hosted in the cloud.

The challenge is to tie all of these pieces together into one clean, coherent service:
securing the write operations behind tokens while keeping reads open, keeping responses
fast under load with a cache, seeding and serving thousands of real records, and shipping
it as something deployable rather than a local-only script.

## Description
The project is an Earthquake API built with FastAPI. It serves over 10,000 real earthquake
records seeded from the public USGS feed.

- Authentication uses an OAuth2 password flow that issues JWT Bearer tokens; passwords are
  hashed with bcrypt.
- All GET endpoints are public. POST, PUT and DELETE require a valid Bearer token.
- Listing is paginated at a maximum of 20 items per page, with optional filtering by
  minimum magnitude and by place.
- Redis caches read responses and is automatically invalidated on any write. If Redis is
  unavailable the API keeps working without a cache.
- An optional GraphQL interface (Strawberry) is exposed at /graphql.
- Interactive documentation is generated automatically: Swagger at /docs and ReDoc at
  /redoc. A Postman collection is included in the repository (postman_collection.json).

The code is organized under app/ into config, database, cache, security, models, schemas
and routers, keeping each concern in its own module.

## Installation
Requires Python 3.12.

```
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt        # or: make install

cp .env.example .env                   # optional: set SECRET_KEY, DATABASE_URL, REDIS_URL

python -m scripts.seed                 # or: make seed
```

The seed step downloads 10,000+ earthquakes from USGS and creates a default admin user
(username: admin, password: admin123).

Redis is optional locally. To enable caching:

```
docker run -d -p 6379:6379 redis:7-alpine
```

Alternatively, run the whole stack (API, Redis, seeding) with one command:

```
docker compose up --build              # or: make docker-up
```

## Usage
Start the server:

```
uvicorn app.main:app --reload          # or: make run
```

Then open http://localhost:8000/docs

Get a token, read data publicly, and perform an authenticated write:

```
# Register and log in to obtain a Bearer token
curl -X POST localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"admin123"}'

TOKEN=$(curl -s -X POST localhost:8000/api/v1/auth/login \
  -d "username=admin&password=admin123" \
  | python -c "import sys,json;print(json.load(sys.stdin)['access_token'])")

# Public, paginated read (max 20 per page)
curl "localhost:8000/api/v1/earthquakes?page=1&page_size=20&min_magnitude=4"

# Authenticated create
curl -X POST localhost:8000/api/v1/earthquakes \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"place":"10km N of Testville","magnitude":4.5,"latitude":34.05,"longitude":-118.24}'
```

Endpoints:

```
POST   /api/v1/auth/register        create a user
POST   /api/v1/auth/login           get a Bearer token
GET    /api/v1/auth/me              current user (auth)
GET    /api/v1/earthquakes          list, paginated (public)
GET    /api/v1/earthquakes/{id}     single earthquake (public)
POST   /api/v1/earthquakes          create (auth)
PUT    /api/v1/earthquakes/{id}     update (auth)
DELETE /api/v1/earthquakes/{id}     delete (auth)
POST   /graphql                     GraphQL endpoint
GET    /health                      health and cache status
```

Run the tests:

```
pytest -q                              # or: make test
```

Documentation and links:

- Live URL (Swagger UI): http://51.21.165.251:8000/docs
- Live API base: http://51.21.165.251:8000/api/v1
- Swagger UI: /docs
- ReDoc: /redoc
- Postman collection: postman_collection.json (import into Postman, set the base_url variable to http://51.21.165.251:8000)

### The Core Team
gadirli_s

<span><i>Made at <a href='https://qwasar.io'>Qwasar SV -- Software Engineering School</a></i></span>
<span><img alt='Qwasar SV -- Software Engineering School's Logo' src='https://storage.googleapis.com/qwasar-public/qwasar-logo_50x50.png' width='20px' /></span>
