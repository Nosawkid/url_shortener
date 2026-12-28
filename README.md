# Relay · URL shortener and click analytics

[Live dashboard](https://relay-url-shortener.vercel.app/) · [Frontend repository](https://github.com/Nosawkid/uri_shortener-frontend) · [Run locally](#run-locally) · [Load testing](#load-testing)

Relay turns long URLs into shareable links and QR codes. Link owners can see which links people open, when traffic peaks, and how visits break down by browser and country. The live dashboard opens with sample data. Sign in to create links and see your own analytics.

This repository contains the **FastAPI backend**. Its main design challenge is keeping redirects fast while recording clicks. Redis caches destinations for one hour, and FastAPI sends the HTTP 302 response before a background task writes the click to PostgreSQL.

## Architecture

```mermaid
flowchart TD
    Owner["Link owner"] --> UI["React + Vite dashboard · Vercel"]
    UI -->|"API requests via Vercel rewrites"| API
    Visitor["Visitor opens a link or scans a QR code"] -->|"GET /{slug}"| API
    subgraph Service["FastAPI · Docker on Render"]
        API["HTTP routes"]
        API --> Manage["Authentication, links and analytics"]
        API --> Redirect["Resolve short link"]
        Redirect -.->|"After sending the response"| Task["Background task · record click"]
    end
    API -->|"Rate limits"| Redis[("Redis · Render Key Value")]
    Redirect <-->|"Look up and cache destinations"| Redis
    Manage <-->|"Users, links and reports"| PG[("PostgreSQL · Neon")]
    Redirect -->|"Cache miss · find active slug"| PG
    Task -->|"Insert click in a separate session"| PG
    Redirect -->|"302 Location"| Visitor
    Visitor -->|"Follow redirect"| Destination["Destination website"]
```

### What happens on a click

1. **Resolve the slug.** The [redirect handler](app/routes/urls.py) checks Redis. On a miss, it looks up an active URL using PostgreSQL’s unique slug index. An unknown or inactive slug returns 404 on a database lookup.
2. **Release the connection.** The handler copies the destination and URL ID, closes the lookup session, then caches the mapping. This frees a database connection before the analytics task opens its own session.
3. **Redirect the visitor.** The API returns `302 Found` with `Cache-Control: no-store`. The browser follows the destination directly.
4. **Record the click.** An in-process FastAPI background task parses the browser and commits a click. Country comes from a CDN header when available and otherwise appears as `Unknown`.

**Trade-off:** Click totals can lag behind redirects. A process restart or failed write can lose a pending event. Redis stores cached destinations and rate-limit counters. PostgreSQL stores users, links, and recorded clicks.

## Load testing

Three consecutive local bursts each started **1,000 k6 virtual users**, with one redirect per user across 100 slugs. All **3,000** responses pointed to the expected destination. PostgreSQL recorded exactly 30 clicks per slug after background processing finished.

| Burst | Cache at start | Successful redirects | Mean latency | p95 latency |
| --- | --- | ---: | ---: | ---: |
| 1 | Empty | 1,000 / 1,000 | 804 ms | 981 ms |
| 2 | Warm | 1,000 / 1,000 | 573 ms | 754 ms |
| 3 | Warm | 1,000 / 1,000 | 613 ms | 799 ms |

These measurements cover the redirect response on a local Docker stack with one Uvicorn worker and a raised test rate limit. k6 did not follow redirects. The results exclude destination load time and do not establish sustained throughput on Render.

**Why session lifetime matters:** In an earlier burst, 984 requests timed out when lookup sessions held connections while background writes needed new ones. After releasing the lookup connection early, all three runs completed without timeouts.

## Run locally

Install Docker with Compose v2, then clone the backend.

```sh
git clone https://github.com/Nosawkid/url_shortener.git
cd url_shortener
cp .env.example .env
```

In `.env`, replace the sample PostgreSQL password, `JWT_SECRET`, and `PEPPER_SECRET` with separate values. Run `openssl rand -hex 32` once per value. Keep the pepper stable so existing passwords remain verifiable.

```sh
docker compose up --build -d
docker compose ps
curl -fsS http://localhost:8000/health
```

The [Dockerfile](Dockerfile) runs `alembic upgrade head` before starting Uvicorn. If the API is still starting, check `docker compose logs -f api`. A healthy API returns `{"status":"OK"}`.

Open [Swagger UI](http://localhost:8000/docs) to try the API. For the dashboard, follow the [frontend setup](https://github.com/Nosawkid/uri_shortener-frontend#readme) in a separate directory. Stop the local stack with `docker compose down` to retain the database volume.

### Try a redirect

1. Register with `POST /auth/register` using a name, email, and password.
2. Click **Authorize** in Swagger UI. Use your email as the username.
3. Call `POST /urls/` with the following JSON.

```json
{
  "original_link": "https://example.com/article"
}
```

4. Copy the returned `short_url` and inspect the response without following the redirect.

```sh
# Replace Ab3xYz7 with the slug returned by the API.
curl -i http://localhost:8000/Ab3xYz7
```

5. Check `GET /urls/{slug}/analytics` in Swagger UI for the recorded click.

## API reference

| Method | Path | Authentication | Purpose |
| --- | --- | --- | --- |
| GET | `/health` | Public | Confirm the API process is responding |
| POST | `/auth/register` | Public | Create an account |
| POST | `/auth/login` | Public | Exchange form fields `username` and `password` for a JWT |
| GET | `/users/me` | Bearer | Read the current profile |
| POST | `/urls/` | Bearer | Create a seven-character alphanumeric slug |
| GET | `/urls/` | Bearer | List the account’s slugs |
| GET | `/urls/qr?url=...` | Bearer | Encode a URL as a PNG |
| GET | `/urls/analytics` | Bearer | Get account totals and per-link counts |
| GET | `/urls/{slug}/analytics` | Bearer | Get daily counts, browsers, and countries for an owned link |
| GET | `/{slug}` | Public | Redirect to the destination |

Both analytics routes accept inclusive UTC dates in `YYYY-MM-DD` format via `start_date` and `end_date`. For authenticated requests, send `Authorization: Bearer <access_token>`.

## Configuration

[Compose](docker-compose.yml) connects the API to `db:5432` and `redis:6379` on its internal network. The default host ports are 8000 for FastAPI, 5433 for PostgreSQL, and 6379 for Redis.

| Variable | Purpose |
| --- | --- |
| `DOMAIN` | Public redirect origin including the scheme, without a trailing slash |
| `DATABASE_URL` | PostgreSQL connection string. Takes precedence over the local `POSTGRES_*` fallback |
| `REDIS_URL` | Redis connection used by the cache and SlowAPI rate limiter |
| `JWT_SECRET`, `JWT_ALGORITHM`, `SECRET_KEY_EXPIRY_MINUTES` | Token signing and expiration |
| `PEPPER_SECRET` | Server-side secret used with Argon2 password hashing |
| `REDIRECT_RATE_LIMIT` | Per-IP redirect limit, default `120/minute` |
| `PORT` | Uvicorn port in the container, default `8000` |

## Tests and benchmarks

- **API tests** use pytest and a separate PostgreSQL database. Follow the [test database setup](tests/README.md) with Redis running. The test suite checks the database name before running.
- **Load tests** use [k6](https://grafana.com/docs/k6/latest/) and Python 3. The [runner](load_tests/crowd.py) creates an isolated Compose project on port 18081, seeds 100 links, runs three paced stages and one 1,000-user burst, then removes the test stack. It checks database totals one second after each stage.

```sh
docker build -t urishortener-api:latest .
docker pull postgres:17
docker pull redis:8-alpine
python3 load_tests/crowd.py
```

The runner warms the cache during its paced stages. The table above comes from three consecutive burst-only runs on a fresh stack.

## Code map

| Area | Start here |
| --- | --- |
| API entry point and routers | [app/main.py](app/main.py) |
| Link creation, redirects, QR codes, and analytics | [app/routes/urls.py](app/routes/urls.py) |
| Authentication and password handling | [app/helpers/auth.py](app/helpers/auth.py) |
| SQLAlchemy models and schema history | [app/models](app/models) · [migrations/versions](migrations/versions) |
| Test scenarios | [tests](tests) · [load_tests](load_tests) |
