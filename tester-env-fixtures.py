#!/usr/bin/env python3
"""Deterministic realistic fixtures and verification for the Baserow tester-env.

``seed`` creates workspace "Operations" with database "Inventory" through the
public REST API: four related tables (Table, Suppliers, Purchase Orders,
Maintenance Log) holding a fixed office/IT-operations inventory. Every record
is identified by name (or the primary field), so seeding is create-or-update
and therefore idempotent; a drifted database converges back to the spec.

``verify`` asserts exactly that state plus the deterministic staff login, so
scripts/preflight-app fails loudly when the seed is not intact.

The dataset itself lives in ``tester_env_seed_data.py`` (same directory).
"""

import argparse
import json
import sys
import urllib.error
import urllib.parse
import urllib.request

from tester_env_seed_data import (
    BASE_TABLE_NAME,
    DATABASE_NAME,
    TABLES,
    WORKSPACE_NAME,
)

QUERY = "?user_field_names=true"
PAGE_SIZE = 200  # every table holds fewer than 200 rows: no pagination needed


class ApiError(RuntimeError):
    pass


def call(base_url, method, path, token=None, body=None, raw_query="", headers=None):
    url = f"{base_url}{path}{raw_query}"
    data = None if body is None else json.dumps(body).encode()
    request = urllib.request.Request(url, data=data, method=method)
    for key, value in (headers or {}).items():
        request.add_header(key, value)
    if data is not None:
        request.add_header("Content-Type", "application/json")
    if token:
        request.add_header("Authorization", f"JWT {token}")
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            payload = response.read().decode()
            if not payload:
                return response.status, None
            try:
                return response.status, json.loads(payload)
            except json.JSONDecodeError:
                # /api/_health/ answers the plain-text body "OK".
                return response.status, payload
    except urllib.error.HTTPError as error:
        detail = error.read().decode()
        raise ApiError(f"{method} {path} -> HTTP {error.code}: {detail[:500]}")
    except urllib.error.URLError as error:
        raise ApiError(f"{method} {path} -> {error.reason}")


def login(base_url, email, password):
    status, payload = call(
        base_url, "POST", "/api/user/token-auth/", body={"email": email, "password": password}
    )
    if status != 200 or not payload or "access_token" not in payload:
        raise ApiError(f"login for {email} failed: HTTP {status} {payload}")
    return payload["access_token"]


def get_workspace(base_url, token):
    _, workspaces = call(base_url, "GET", "/api/workspaces/", token=token)
    for workspace in workspaces or []:
        if workspace["name"] == WORKSPACE_NAME:
            return workspace
    _, created = call(
        base_url, "POST", "/api/workspaces/", token=token, body={"name": WORKSPACE_NAME}
    )
    return created


def get_database(base_url, token, workspace_id):
    _, applications = call(
        base_url, "GET", f"/api/applications/workspace/{workspace_id}/", token=token
    )
    for application in applications or []:
        if application["name"] == DATABASE_NAME:
            return application
    _, created = call(
        base_url,
        "POST",
        f"/api/applications/workspace/{workspace_id}/",
        token=token,
        body={"name": DATABASE_NAME, "type": "database", "init_with_data": True},
    )
    return created


def get_tables(base_url, token, database_id):
    _, tables = call(
        base_url, "GET", f"/api/database/tables/database/{database_id}/", token=token
    )
    return {table["name"]: table for table in tables or []}


def list_fields(base_url, token, table_id):
    _, fields = call(base_url, "GET", f"/api/database/fields/table/{table_id}/", token=token)
    return fields or []


def list_rows(base_url, token, table_id):
    _, page = call(
        base_url,
        "GET",
        f"/api/database/rows/table/{table_id}/",
        token=token,
        raw_query=f"{QUERY}&size={PAGE_SIZE}",
    )
    return (page or {}).get("results", [])


def create_table(base_url, token, database_id, name):
    call(base_url, "POST", f"/api/database/tables/database/{database_id}/",
         token=token, body={"name": name})


def ensure_table(base_url, token, database_id, spec, tables):
    """Return the table record, creating the table when it is missing. The
    passed ``tables`` mapping is kept in sync for link-field creation."""
    if spec["name"] not in tables:
        create_table(base_url, token, database_id, spec["name"])
        tables.update(get_tables(base_url, token, database_id))
    table = tables[spec["name"]]
    # A new table starts with a primary field named "Name"; rename it to the
    # spec's primary (e.g. "PO number") when they differ.
    primary = next(field for field in list_fields(base_url, token, table["id"]) if field["primary"])
    if primary["name"] != spec["primary"]:
        call(
            base_url,
            "PATCH",
            f"/api/database/fields/{primary['id']}/",
            token=token,
            body={"name": spec["primary"]},
        )
    return table


def ensure_fields(base_url, token, spec, tables, table):
    """Create the spec's fields (with their select options) when missing."""
    existing = {field["name"] for field in list_fields(base_url, token, table["id"])}
    for field in spec["fields"]:
        if field["name"] in existing:
            continue
        body = {key: value for key, value in field.items() if key != "target"}
        if field["type"] == "link_row":
            body["link_row_table_id"] = tables[field["target"]]["id"]
        call(
            base_url,
            "POST",
            f"/api/database/fields/table/{table['id']}/",
            token=token,
            body=body,
        )


def row_payload(spec, row, row_ids):
    """Map a spec row to a user-field-names payload, resolving links to ids."""
    link_fields = {f["name"]: f["target"] for f in spec["fields"] if f["type"] == "link_row"}
    payload = {}
    for name, value in row.items():
        if name in link_fields:
            target = link_fields[name]
            payload[name] = [row_ids[target][target_name] for target_name in value]
        else:
            payload[name] = value
    return payload


def ensure_rows(base_url, token, spec, table, row_ids):
    """Make the table match the spec exactly: delete rows whose primary value
    is not in the spec (Baserow seeds new tables with blank example rows),
    create missing rows and update existing ones back to the spec values."""
    wanted = {row[spec["primary"]] for row in spec["rows"]}
    for row in list_rows(base_url, token, table["id"]):
        if row.get(spec["primary"]) not in wanted:
            call(
                base_url,
                "DELETE",
                f"/api/database/rows/table/{table['id']}/{row['id']}/",
                token=token,
            )
    rows = list_rows(base_url, token, table["id"])
    by_primary = {row[spec["primary"]]: row for row in rows}
    for spec_row in spec["rows"]:
        payload = row_payload(spec, spec_row, row_ids)
        existing = by_primary.get(spec_row[spec["primary"]])
        row_id = "" if existing is None else f"/{existing['id']}"
        call(base_url, "POST" if existing is None else "PATCH",
             f"/api/database/rows/table/{table['id']}{row_id}/",
             token=token, body=payload, raw_query=QUERY)
    return {row[spec["primary"]]: row["id"] for row in list_rows(base_url, token, table["id"])}


def seed(base_url, email, password):
    token = login(base_url, email, password)
    workspace = get_workspace(base_url, token)
    database = get_database(base_url, token, workspace["id"])
    tables = get_tables(base_url, token, database["id"])
    if BASE_TABLE_NAME not in tables:
        create_table(base_url, token, database["id"], BASE_TABLE_NAME)
        tables = get_tables(base_url, token, database["id"])

    row_ids = {}  # table name -> {primary value: row id}, for link resolution
    for spec in TABLES:
        table = ensure_table(base_url, token, database["id"], spec, tables)
        ensure_fields(base_url, token, spec, tables, table)
        row_ids[spec["name"]] = ensure_rows(base_url, token, spec, table, row_ids)
        print(
            f"seeded: {spec['name']} -> {len(spec['rows'])} rows, "
            f"{len(spec['fields'])} managed fields"
        )
    print(
        f"seeded: workspace '{WORKSPACE_NAME}' ({workspace['id']}), "
        f"database '{DATABASE_NAME}' ({database['id']}), "
        f"{len(TABLES)} tables, {sum(len(t['rows']) for t in TABLES)} rows total"
    )


def login_only(base_url, email, password):
    login(base_url, email, password)
    print(f"login: OK ({email})")


def check_spa(base_url, public_origin):
    """The Nuxt server resolves the site from the Host header, so the probe has
    to use the public origin's host; a bare 127.0.0.1 request answers "Site not
    found" even though the app is healthy."""
    if not public_origin:
        return
    host = urllib.parse.urlsplit(public_origin).netloc
    status, html = call(
        base_url, "GET", "/login", headers={"Host": host}
    )
    if status != 200 or "Baserow" not in str(html):
        raise ApiError(f"SPA /login via Host {host} -> HTTP {status}")
    print(f"spa: /login OK via {public_origin}")


def ready(base_url, email, password, public_origin=None):
    status, health = call(base_url, "GET", "/api/_health/")
    if status != 200:
        raise ApiError(f"/api/_health/ -> HTTP {status}")
    login(base_url, email, password)
    check_spa(base_url, public_origin)
    print(f"ready: health, login and SPA OK ({email})")


def normalise(value):
    """Reduce an API cell value to its comparable stable form. Select options
    and link rows arrive as {"id", "value", ...} dicts, numbers as formatted
    strings ("549.00", "14")."""
    if isinstance(value, list):
        return sorted(normalise(item) for item in value)
    if isinstance(value, dict):
        return value["value"]
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return round(float(value), 4)
    text = str(value or "")
    try:
        return round(float(text), 4)
    except ValueError:
        pass
    if len(text) >= 10 and text[4] == "-" and text[7] == "-" and text[:4].isdigit():
        return text[:10]  # dates: keep YYYY-MM-DD even if a time is attached
    return text


def verify(base_url, email, password, public_origin=None):
    status, health = call(base_url, "GET", "/api/_health/")
    if status != 200:
        raise ApiError(f"/api/_health/ -> HTTP {status}")
    token = login(base_url, email, password)
    print(f"verify: login OK ({email})")
    check_spa(base_url, public_origin)

    _, workspaces = call(base_url, "GET", "/api/workspaces/", token=token)
    workspace = next((w for w in workspaces or [] if w["name"] == WORKSPACE_NAME), None)
    if workspace is None:
        raise ApiError(f"workspace '{WORKSPACE_NAME}' is missing; run ./tester-env seed")
    print(f"verify: workspace '{WORKSPACE_NAME}' present")

    _, applications = call(
        base_url, "GET", f"/api/applications/workspace/{workspace['id']}/", token=token
    )
    database = next((a for a in applications or [] if a["name"] == DATABASE_NAME), None)
    if database is None or database.get("type") != "database":
        raise ApiError(f"database '{DATABASE_NAME}' is missing; run ./tester-env seed")
    print(f"verify: database '{DATABASE_NAME}' present")

    tables = get_tables(base_url, token, database["id"])
    fields_by_table = {}
    rows_by_table = {}
    for spec in TABLES:
        table = tables.get(spec["name"])
        if table is None:
            raise ApiError(f"table '{spec['name']}' is missing; run ./tester-env seed")
        rows_by_table[spec["name"]] = list_rows(base_url, token, table["id"])
        fields_by_table[spec["name"]] = list_fields(base_url, token, table["id"])

    for spec in TABLES:
        name = spec["name"]
        primary = spec["primary"]
        fields = {field["name"]: field for field in fields_by_table[name]}
        rows = rows_by_table[name]

        expected_count = len(spec["rows"])
        if len(rows) != expected_count:
            raise ApiError(
                f"table '{name}' has {len(rows)} rows, expected {expected_count}"
            )

        for field in spec["fields"]:
            if field["name"] not in fields:
                raise ApiError(f"table '{name}' is missing field '{field['name']}'")
            actual_field = fields[field["name"]]
            if actual_field["type"] != field["type"]:
                raise ApiError(
                    f"table '{name}' field '{field['name']}' has type "
                    f"'{actual_field['type']}', expected '{field['type']}'"
                )
            if field["type"] in ("single_select", "multiple_select"):
                options = {o["value"] for o in actual_field["select_options"]}
                expected = {o["value"] for o in field["select_options"]}
                if options != expected:
                    raise ApiError(
                        f"table '{name}' field '{field['name']}' options {sorted(options)} "
                        f"differ from {sorted(expected)}"
                    )

        for spec_row in spec["rows"]:
            row = next((r for r in rows if r[primary] == spec_row[primary]), None)
            if row is None:
                raise ApiError(f"table '{name}' is missing row '{spec_row[primary]}'")
            # Spec link fields already hold target primary names, which is what
            # the API returns for link rows, so compare directly.
            for field_name, expected in spec_row.items():
                actual = normalise(row.get(field_name))
                wanted = normalise(expected)
                if actual != wanted:
                    raise ApiError(
                        f"table '{name}' row '{spec_row[primary]}' field "
                        f"'{field_name}' is {actual!r}, expected {wanted!r}"
                    )
        print(
            f"verify: table '{name}' OK "
            f"({expected_count} rows, {len(spec['fields'])} fields, "
            f"primary '{primary}')"
        )
    print("verify: OK")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["seed", "verify", "login", "ready"])
    parser.add_argument("--base-url", required=True)
    parser.add_argument("--email", required=True)
    parser.add_argument("--password", required=True)
    parser.add_argument("--public-origin", default=None)
    args = parser.parse_args()
    base_url = args.base_url.rstrip("/")
    try:
        if args.mode == "seed":
            seed(base_url, args.email, args.password)
        elif args.mode == "login":
            login_only(base_url, args.email, args.password)
        elif args.mode == "ready":
            ready(base_url, args.email, args.password, args.public_origin)
        else:
            verify(base_url, args.email, args.password, args.public_origin)
    except ApiError as error:
        print(f"==> {args.mode} failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
