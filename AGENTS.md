# AGENTS.md

Three independent subprojects under one repo; there is no root manifest, CI, linter, or test runner config. Details (in Russian) live in `README.md`, `Eye/README.md`, `EyeAnalytics/README.md`, and `VtuberFollowers/README.md`.

## Layout / entrypoints

- `Eye/` — Go service (module `github.com/alebik0/TwitchGraphQLScripts/Eye`): polls Twitch GraphQL for RU/Vtuber streams and saves streams + chatters to PostgreSQL, with Redis user cache logic.
- `VtuberFollowers/util/` — Python Twitch GraphQL client (`followers`, `following`, `userdata`) with pytest suite. `VtuberFollowers/vtube_analytics.ipynb` is the main analytics notebook.
- `EyeAnalytics/main.ipynb` — standalone notebook analyzing PostgreSQL dumps from `Eye`.

## Commands

- Eye build: `cd Eye && go build ./...` (Go 1.25.5 per `go.mod`; no tests in `Eye/`). Docker stack: `cd Eye && docker compose up --build -d` (PostgreSQL 17 + Redis + app).
- Python tests: `python3 -m pytest VtuberFollowers/util/tests` from repo root (works because `util/tests/conftest.py` puts `VtuberFollowers/util` on `sys.path`). Root `.venv/` has Python 3.14 + pytest; otherwise deps are `requests` and `pytest`.
- Single test: `python3 -m pytest VtuberFollowers/util/tests/test_userdata.py::test_name`.
- `VtuberFollowers/util/tests/test_userdata_real.py` hits the live Twitch API (user `nyamuras`); skip with `--ignore=VtuberFollowers/util/tests/test_userdata_real.py` when offline. `test_followers`/`test_following` unit tests are mocked.
- Notebooks: launch `vtube_analytics.ipynb` from `VtuberFollowers/` (imports `util.*` and reads `./data/vtubers.txt`). `EyeAnalytics/main.ipynb` needs no special cwd but has hardcoded `psycopg2` credentials.

## Gotchas

- `Eye/users/loader.go` declares `package streams` despite living in `users/`. `Eye/main.go` imports it with alias `users`; keep that alias or fix both together.
- `Eye/database/saver.go` defines `CreateQuery`/`DeleteAllQuery` but never executes them: tables must be created manually before running the service. `CacheUserData` is never called, so Redis cache is only read.
- `Eye` reads env vars prefixed `EYE_OF_VOIDLEKO_` (`DATABASE_USER/PASSWORD/HOST/PORT/DNAME`, `REDIS_HOST/PORT/PASSWORD`). Never hardcode credentials; compose supplies local dev values.
- Python util modules use flat imports (`from data import ...`, `from api import ...`), not relative/package imports. Running scripts directly requires `cd VtuberFollowers/util`; tests/notebooks rely on `conftest.py` or running from `VtuberFollowers/`.
- Twitch `followers`/`follows` GraphQL endpoints are blocked: `get_followers`/`get_following` return `None` after retries; `userdata` works. Do not treat those `None`s as a code bug without checking network behavior.
- `Eye/viewers` treats `chatters.count == 0` as API blocking and retries; `Eye/streams` panics on GraphQL errors/malformed payloads but returns partial results on page load failure. `Eye/users` returns a placeholder user on network failure.
- Large ignored local data: `VtuberFollowers/data/.temp/` (many followers/message JSON files, tens of GB) and `EyeAnalytics/dumpfile-*`. Never traverse, read, or commit them; `.gitignore` handles them.
- Vtuber list format in `VtuberFollowers/data/vtubers.txt`: `<twitch_id> # <login>`; lines starting with `#` and blank lines are ignored.
