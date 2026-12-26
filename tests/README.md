# Test database

The test database is a separate Postgres 17 service with its own `pgdata_test`
volume. It listens on port `5434` and uses the `uri_shortener_test` database.

Start it and wait until it is healthy:

```sh
docker compose --profile test up -d db-test
```

Point the application and Alembic at it for your shell session, then apply the
project migrations:

```sh
export DATABASE_URL=postgresql://postgres:test-only-password@localhost:5434/uri_shortener_test
alembic upgrade head
```

Run pytest through the project virtual environment's Python from the project
root. `DATABASE_URL` takes precedence over the
development database settings in `.env`, so tests using `app.database` will
connect to the test database. Keep this variable set for the whole test run.

```sh
DATABASE_URL=postgresql://postgres:test-only-password@localhost:5434/uri_shortener_test ./venv/bin/python -m pytest
```

Stop the service with `docker compose --profile test stop db-test`. To remove
the test database and its stored data, run `docker compose --profile test down
-v`; this also removes the regular compose database volume, so use it only if
you intend to reset both databases.
