# Baserow tester-env deployment

Reproducible Baserow environment for the RL corpus, built from editable source
(`baserow/baserow` 2.4.3, commit `d897b90e9b819d4cde8b8c542f548bcdc21cd97f`).

## Quick start

```bash
./tester-env deploy   # build both images, restore pre-migrated DB, wait for login
./tester-env seed     # workspace "Operations", database "Inventory", 4 tables, 59 rows
./tester-env verify   # health + SPA + login + seeded records
./tester-env reset    # remove this run's containers and volumes
```

Other commands: `stop`, `status`, `logs [service]`, `help`. All commands accept
`--run-id <id>` and `--port <port>` because `scripts/rl-env` invokes them that
way. `IMAGE_TAG` (content-addressed, set by `scripts/rl-env`) names the backend
image; the frontend image is `<IMAGE_TAG>-frontend`. `RUN_ID` scopes only the
compose project, containers and volumes.

From a fresh worktree `scripts/rl-env` runs `reset` → `deploy` → `seed`; all
three must succeed with no manual step.

## Topology

| service | image | published | role |
|---|---|---|---|
| caddy | caddy:2.11.4 | `${PORT}:80` (0.0.0.0) | single browser origin; routes `/api`, `/ws`, `/mcp`, `/assistant`, `/media`, `/static` to the backend, everything else to Nuxt (upstream `Caddyfile` mounted read-only) |
| backend | `tester-env-baserow:<tag>` (built from `backend/Dockerfile` target `prod`) | – | gunicorn, 3 workers, runs `locked_migrate` on start |
| web-frontend | `tester-env-baserow:<tag>-frontend` (built from `web-frontend/Dockerfile` target `prod`) | – | Nuxt/Nitro production server on :3000 |
| celery | backend image | – | `celery-worker`, `BASEROW_RUN_MINIMAL=yes`, concurrency 2 (async oracles: automation runs, imports/exports, snapshots) |
| db | pgvector/pgvector:pg15 | – | Postgres 15 + pgvector |
| redis | redis:6 | – | cache, realtime and celery broker |
| media-init | backend image | – | one-shot `chown` of the media volume |

Volumes (compose-project scoped): `pgdata`, `media`, `caddy_data`,
`caddy_config`. Only Caddy publishes a port; db/redis stay internal.

## Credentials

| account | password | note |
|---|---|---|
| `dev@baserow.io` | `testpassword` | staff, onboarding tours marked complete |
| `e2e@baserow.io` | `testpassword` | staff |

Both are created by `backend/src/baserow/config/settings/tester_env.py` (a
fork-owned settings module that reuses upstream's `setup_dev_e2e` helper on
`post_migrate` and pins `Settings.instance_id = "1"`). The users are also baked
into `deploy/tester-env-db.dump`, so login works even with no migrations
pending. Override with `BASEROW_STAFF_EMAIL` / `BASEROW_STAFF_PASSWORD` only if
you regenerate the dump.

## Origin contract

`BASEROW_PUBLIC_URL` must be the origin the runner's browser actually uses, so
`./tester-env` derives it from `TESTER_ENV_BROWSER_ORIGIN` (falling back to
`http://localhost:$PORT`). It feeds `BASEROW_PUBLIC_URL`, `PUBLIC_BACKEND_URL`,
`PUBLIC_WEB_FRONTEND_URL`, `MEDIA_URL` and Caddy's `BASEROW_PUBLIC_URL`.
`BASEROW_EXTRA_PUBLIC_URLS` additionally lists `http://localhost:$PORT` and
`http://127.0.0.1:$PORT` so local probes (`/api/_health/`, login) still reach
Django through Caddy.

The Nuxt server resolves the site from the `Host` header: a request to
`127.0.0.1` when `BASEROW_PUBLIC_URL` is the bridge-gateway origin answers
`Site not found` (404). Probe the SPA with the deployed origin (or its `Host`),
which `./tester-env verify` does.

## Build

Two prod targets, both context `.`:

- `backend/Dockerfile` `prod`: tool-builder (su-exec from source, sha256
  pinned), wasmtime 28.0.0 download, `go install mox@v0.0.17`, QuickJS-NG
  0.15.0 against wasi-sdk 27, `python:3.14.7-slim-trixie` + uv 0.9.26 with
  `uv sync --frozen --no-dev` (BuildKit uv-cache mount) and a workspace sync
  over backend+premium+enterprise.
- `web-frontend/Dockerfile` `prod`: `node:24.21.0-trixie-slim`,
  `yarn install --pure-lockfile` (BuildKit yarn-cache mount), `yarn run build`
  (Nuxt production build), minimal runtime image with `.output`.

Measured on this host (28 cores, warm Docker cache, cold images):

| operation | time |
|---|---|
| cold `compose build` (both images) | 7 min 07 s |
| backend source edit → rebuild | 42 s |
| frontend source edit → rebuild (full Nuxt build) | 2 min 11 s |
| `reset` | 5–6 s |
| `reset` + `deploy` (empty DB restore + start + login) | 44–48 s |
| idempotent re-`deploy` on a running, initialized stack | 8 s |

Image sizes: backend 1.01 GB, frontend 332 MB. Dependencies are keyed on
lockfiles/pyproject so a source-only mutation does not reinstall them.

## Database bootstrap

`deploy/tester-env-db.dump` is a `pg_dump -Fc` of this tag with all migrations
applied and the two staff users present (1.2 MB, 2581 TOC entries). Deploy
starts only `db` + `redis`, and if `django_migrations` is absent it does:

```bash
DROP DATABASE IF EXISTS baserow; CREATE DATABASE baserow OWNER baserow;
pg_restore --no-owner --no-acl --exit-on-error   # from the dump on stdin
```

then starts the rest of the stack. `locked_migrate` on backend startup reports
"No migrations to apply". Upstream's migrations-only
`e2e-tests/fixtures/e2e-db.dump` is the fallback when the fork dump is absent
(it applies 3 pending migrations on this tag, ~30 s).

Regenerate the dump after a schema-affecting change:

```bash
./tester-env reset && ./tester-env deploy          # applies any new migrations
docker exec tester-env-baserow-db-1 pg_dump -U baserow -Fc baserow > deploy/tester-env-db.dump
```

## Reset semantics

`./tester-env reset` = `docker compose -p <project> -f docker-compose.tester-env.yml
down -v --remove-orphans`: containers + network + `pgdata`/`media`/caddy
volumes are removed, images are preserved (content-addressed tags are shared
between runs; reclaim with `scripts/rl-env gc --prune-images`). No direct
`docker rm/stop/kill/rmi/prune` and no interaction with `alevern/chromium-browser`
or `chromium-ls*`.

## Seed and verify

Deterministic office/IT-operations inventory for a small Nordic company, all
fixed literals in `tester_env_seed_data.py` (no randomness, no wall clock).
`seed` (REST, idempotent): workspace `Operations`, database `Inventory` created
with `init_with_data` (baseline table `Table` with Name / Notes / Active and
two blank example rows that are removed), then four related tables:

| table | rows | fields (beyond the primary) |
|---|---|---|
| `Table` | 16 | Notes (long text), Active (boolean), Category (single select), Status (single select), Purchase date (date), Unit price (number 2 dp, suffix ` €`), Quantity (number), Tags (multiple select) |
| `Suppliers` | 12 | Email (email), Phone (phone number), City (text), Preferred (boolean), Contract start (date), Lead time days (number), Notes (long text) |
| `Purchase Orders` | 16 | Supplier (link → Suppliers), Items (link → Table), Order date, Expected delivery (dates), Total amount (number 2 dp, ` €`), Status (single select: Draft/Sent/Received/Cancelled), Paid (boolean), Notes (long text) |
| `Maintenance Log` | 15 | Asset (link → Table), Date (date), Technician (text), Duration hours (number 1 dp), Cost (number 2 dp, ` €`), Outcome (single select: Completed/Partial/Failed), Recurring (boolean), Notes (long text) |

Baserow auto-creates the reverse link columns (`Purchase Orders`,
`Maintenance Log` in `Table`; `Purchase Orders` in `Suppliers`).

Stable names for browser assertions:

- baseline rows keep their evidence names and values: `Ergonomic chair`
  (Deployed, Furniture, 549.00 €), `Standing desk`, `Monitor arm`.
- other assets: `Docking station`, `Laptop 14"`, `Laptop 16"`, `27" 4K
  monitor`, `34" ultrawide monitor`, `Ceiling microphone` (Status `Under
  repair`, Tags `low-stock`), `Filing cabinet` (Status `Retired`, Active off).
- suppliers: `Nordform Möbler AB`, `Tech Nordic ApS`, `Pixel & Panel BV`,
  `ErgoDirect GmbH`, `Grid & Rack Ltd`, `LicenseLine Oy`, ...
- purchase orders: `PO-2024-001` … `PO-2025-016` (e.g. `PO-2025-013` is
  `Sent`/unpaid, `PO-2025-016` a `Draft` with no items).
- maintenance entries: `Chair gas lift replacement`, `Switch port
  replacement` (Completed, 130.00 €), `Chair castor replacement` (Outcome
  `Failed` — a normal business state, not a mutant).
- select options are stable sets: Category 7 values, Status 4, Tags 6,
  PO Status 4, Outcome 3.

Rows match by primary value: seed creates missing rows, updates existing
ones back to the spec and deletes rows whose primary is not in the spec
(Baserow seeds new tables with blank example rows), so a drifted database
converges and repeated seeds are no-ops.

`verify`: `/api/_health/` = OK, staff login, SPA `/login` 200 through the
deployed origin's Host, workspace/database present, then per table the field
names/types, select-option sets, the exact row count and every row's values
(including link targets by name). Any drift fails loudly.

Determinism proof: two full `reset → deploy → seed → verify` cycles ended
`verify: OK` with identical counts (16/12/16/15) and identical dataset
fingerprints including row ids.

## Caveats

- `tester_env.py` is production-shaped (DEBUG off) and does not copy the e2e
  module's test relaxations. It disables template sync, so the template
  gallery is empty and startup stays fast.
- Websockets (`/ws`) go through Caddy to the backend; if a proxy or origin is
  misconfigured, REST keeps working while live grid updates stop. Keep
  `BASEROW_PUBLIC_URL` in sync with the browser origin.
- Celery concurrency is pinned to 2 and gunicorn to 3 workers; each worker
  loads the full Django app, so this is the memory floor for a 6-container
  stack.
- `tester-env copy paths` (below) must also carry `tester_env_seed_data.py`,
  the dataset module `tester-env-fixtures.py` imports.
- The dump pins deterministic ids for `Settings`/staff users but any seeded
  record ids grow with each seed on a non-reset stack; assert by name.
  (After a reset the ids are fully reproducible: 3–18 in `Table` etc.)
- `Caddyfile` is mounted from the checkout; the compose file interpolates
  `BASEROW_SOURCE_DIR`, which `./tester-env` sets to its own directory.
- When this repo becomes `apps/baserow`, `scripts/rl-env` must copy the CLI
  companions into the run worktree: `docker-compose.tester-env.yml`,
  `tester-env-fixtures.py`, `tester_env_seed_data.py`,
  `deploy/tester-env-db.dump` and `Caddyfile` (`deploy.copy_paths`).

## Fork-path proof run

Executed 2026-12-17 from the fresh `apps/baserow` submodule checkout of
`https://github.com/sma-rl-dev/baserow` (branch `tester-env-baseline`,
commit `e7e629c70a807b9881e620d7b87e37891d2cda23`), not from the prospect
scratch checkout. Images `tester-env-baserow:dev` (1.03 GB) and
`tester-env-baserow:dev-frontend` (358 MB) were already present on the host;
no rebuild was performed.

```bash
# 1. Verify the stack that was still running from the prospect checkout
TESTER_ENV_BROWSER_ORIGIN=http://172.16.0.1:18077 ./tester-env verify   # 2 s -> verify: OK

# 2. Reset (removes this project's containers + volumes, images preserved)
./tester-env reset                                                    # 6 s

# 3. Deploy from the submodule (images present -> build skipped:
#    "images already present; skipping build (pass --rebuild to force)")
TESTER_ENV_BROWSER_ORIGIN=http://172.16.0.1:18077 ./tester-env deploy  # 46 s
./tester-env seed                                                      # 25 s
TESTER_ENV_BROWSER_ORIGIN=http://172.16.0.1:18077 ./tester-env verify   # 2 s -> verify: OK

# 4. Second full cycle for determinism (all timings from the submodule)
./tester-env reset                                                     # 5 s
TESTER_ENV_BROWSER_ORIGIN=http://172.16.0.1:18077 ./tester-env deploy   # 46 s
./tester-env seed                                                      # 23 s
TESTER_ENV_BROWSER_ORIGIN=http://172.16.0.1:18077 ./tester-env verify   # 2 s -> verify: OK
```

`verify` output at the end of both cycles (identical):

```
verify: login OK (dev@baserow.io)
spa: /login OK via http://172.16.0.1:18077
verify: workspace 'Operations' present
verify: database 'Inventory' present
verify: table 'Table' OK (16 rows, 8 fields, primary 'Name')
verify: table 'Suppliers' OK (12 rows, 7 fields, primary 'Name')
verify: table 'Purchase Orders' OK (16 rows, 8 fields, primary 'PO number')
verify: table 'Maintenance Log' OK (15 rows, 8 fields, primary 'Entry')
verify: OK
```

Dataset fingerprint, computed with a documented canonical recipe after each
cycle (sha256 over compact JSON of every row of all four tables in spec
order, rows sorted by id, each entry `{table, id, {field: normalise(value)}}`
using `tester-env-fixtures.py`'s `normalise()`), identical across both
fork-path cycles:

```
sha256 4273b836cf040a93754980f1d51bbbe6d9151c514bfc70b0da17592180210bce
```

The row ids are part of the fingerprint, so the identical hash also proves
the post-reset id sequence is reproducible (3-18 in `Table`, etc.). Note:
the earlier seed-evidence fingerprint `c2c3fa45f5bfc863...` was produced
with an ad-hoc script that was not committed; its exact recipe could not be
recovered, so this run pins the recipe above instead. `verify` itself
asserts every row, every field value, field types, select-option sets and
row counts against `tester_env_seed_data.py`, which is a strictly stronger
content check than any hash.

The stack was left running at http://172.16.0.1:18077 (login
dev@baserow.io / testpassword) for the next pipeline step.
