#!/usr/bin/env python
"""Build docs/data_dictionary.md from the dbt manifest and catalog, and check it cannot drift.

Part 1 (generated): every RAW source table, every model and both snapshots. Column types come from
target/catalog.json (what Snowflake really has), descriptions and tests from target/manifest.json (the yml files).
Part 2 (hand-maintained, clearly labelled in the output): RAW.AUDIT_LOG and the four snapshot backup tables, which dbt
does not know. They are listed in HAND_TABLES below and compared with INFORMATION_SCHEMA.COLUMNS.

Usage (from the repo root, with the dbt target/ folder present: run `dbt docs generate` first):
    python scripts/build_data_dictionary.py                 # write docs/data_dictionary.md
    python scripts/build_data_dictionary.py --check         # fail if a column has no description or the file is stale
    snow sql -c retail360 -q "<INFORMATION_SCHEMA query, see --help-live>" --format json | \
        python scripts/build_data_dictionary.py --check --info-schema-json -

The script only reads local files (and stdin). It never connects to Snowflake itself.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
TARGET = REPO / "dbt_retail360" / "target"
OUT = REPO / "docs" / "data_dictionary.md"

LIVE_SQL = (
    "SELECT table_schema, table_name, ordinal_position, column_name, data_type, is_nullable "
    "FROM RETAIL360.INFORMATION_SCHEMA.COLUMNS "
    "WHERE (table_schema='RAW' AND table_name='AUDIT_LOG') "
    "OR (table_schema='INTERMEDIATE' AND table_name LIKE 'SNAP\\_%BACKUP') "
    "ORDER BY 1,2,3"
)

# Columns dbt adds to a snapshot itself; they have no upstream model to inherit a description from.
DBT_ADDED = {
    "dbt_updated_at": "dbt snapshot metadata: the time value dbt recorded when it wrote this version (run time under the "
                      "check strategy). Not a business date.",
}

LAYER_ORDER = ["RAW", "STAGING", "INTERMEDIATE", "MARTS"]

# ---------------------------------------------------------------------------------------------------------------------
# Hand-maintained part: objects that exist in Snowflake but not in dbt.
# (column, data_type, nullable, description, rule)  -- verified against INFORMATION_SCHEMA.COLUMNS with --info-schema-json
# ---------------------------------------------------------------------------------------------------------------------
_SNAP_CUSTOMER_COLS = [
    ("CUSTOMER_ID", "NUMBER", "YES", "Customer key (natural key from the source).", "With dbt_valid_from identifies one version."),
    ("NAME", "TEXT", "YES", "Customer name, cleaned in stg_customers.", "Not tracked: a name change alone creates no new version."),
    ("EMAIL", "TEXT", "YES", "Lower-cased e-mail address.", "Tracked: a change creates a new version."),
    ("CITY", "TEXT", "YES", "City; NULL when blank in the source.", "Tracked: a change creates a new version."),
    ("REGISTRATION_DATE", "DATE", "YES", "Date the customer registered.", "Not tracked."),
    ("LOYALTY_SCORE", "NUMBER", "YES", "Loyalty score 0-100.", "Tracked: a change creates a new version (tier from D2 is derived from it)."),
    ("_SOURCE_FILE", "TEXT", "YES", "Lineage: stage path of the CSV the row came from.", "Lineage column carried from RAW."),
    ("_LOADED_AT", "TIMESTAMP_LTZ", "YES", "Lineage: time the file was loaded into RAW.", "Lineage column carried from RAW."),
    ("DBT_SCD_ID", "TEXT", "YES", "dbt: hash of key and valid-from, unique per version.", "dbt snapshot metadata."),
    ("DBT_UPDATED_AT", "TIMESTAMP_NTZ", "YES", "dbt: time value recorded when the version was written.", "dbt snapshot metadata."),
    ("DBT_VALID_FROM", "TIMESTAMP_NTZ", "YES", "dbt: version valid from (snapshot run time in UTC, not the business date).", "dbt snapshot metadata."),
    ("DBT_VALID_TO", "TIMESTAMP_NTZ", "YES", "dbt: version valid to; NULL means current.", "dbt snapshot metadata."),
]
_SNAP_PRODUCT_COLS = [
    ("PRODUCT_ID", "NUMBER", "YES", "Product key (natural key from the source).", "With dbt_valid_from identifies one version."),
    ("NAME", "TEXT", "YES", "Product name.", "Not tracked."),
    ("CATEGORY", "TEXT", "YES", "Title-cased category.", "Tracked: a change creates a new version."),
    ("PRICE", "NUMBER", "YES", "List price, NUMBER(12,2).", "Tracked: a change creates a new version."),
    ("STOCK_QUANTITY", "NUMBER", "YES", "Stock on hand in the source file.", "Not tracked."),
    ("REORDER_LEVEL", "NUMBER", "YES", "Reorder threshold.", "Not tracked."),
    ("_SOURCE_FILE", "TEXT", "YES", "Lineage: stage path of the CSV the row came from.", "Lineage column carried from RAW."),
    ("_LOADED_AT", "TIMESTAMP_LTZ", "YES", "Lineage: time the file was loaded into RAW.", "Lineage column carried from RAW."),
    ("DBT_SCD_ID", "TEXT", "YES", "dbt: hash of key and valid-from, unique per version.", "dbt snapshot metadata."),
    ("DBT_UPDATED_AT", "TIMESTAMP_NTZ", "YES", "dbt: time value recorded when the version was written.", "dbt snapshot metadata."),
    ("DBT_VALID_FROM", "TIMESTAMP_NTZ", "YES", "dbt: version valid from (snapshot run time in UTC, not the business date).", "dbt snapshot metadata."),
    ("DBT_VALID_TO", "TIMESTAMP_NTZ", "YES", "dbt: version valid to; NULL means current.", "dbt snapshot metadata."),
]
_AUDIT_COLS = [
    ("RUN_ID", "TEXT", "NO", "One value per procedure call; groups the rows of one run.", "Required."),
    ("TABLE_NAME", "TEXT", "YES", "Target table, e.g. RAW.CUSTOMERS.", "NULL for SKIPPED unknown files and NO_NEW_FILES."),
    ("FILE_NAME", "TEXT", "YES", "Stage-relative path, same text as _source_file (batch1/customers.csv).", "Requirement 4.19."),
    ("ROWS_PARSED", "NUMBER", "YES", "Rows Snowflake read from the file.", "Extra column beyond the six required."),
    ("ROWS_LOADED", "NUMBER", "YES", "Rows that reached the table.", "Requirement 4.19."),
    ("ROWS_REJECTED", "NUMBER", "YES", "Records Snowflake could not parse.", "Does not count short or long rows; see docs/snowflake_notes.md section 4."),
    ("STATUS", "TEXT", "NO", "LOADED, PARTIAL, FAILED, SKIPPED, NO_NEW_FILES or LOADED_MANUAL.", "Required. Already-loaded files write no row."),
    ("LOAD_TIME", "TIMESTAMP_LTZ", "NO", "When the audit row was written (default CURRENT_TIMESTAMP).", "Requirement 4.19."),
    ("ERROR_MESSAGE", "TEXT", "YES", "First error text, SQL error, or the reason for SKIPPED.", "NULL on success."),
    ("QUERY_ID", "TEXT", "YES", "Query id of the COPY statement, for query history.", "Extra column."),
    ("LOAD_METHOD", "TEXT", "YES", "SP_LOAD_RAW_FILES, or MANUAL_COPY for the batch 1 backfill.", "Extra column."),
]
HAND_TABLES = [
    ("RAW", "AUDIT_LOG", "One row per file per load run, plus one NO_NEW_FILES row per empty run. Written by "
     "SP_LOAD_RAW_FILES (snowflake/06_audit_log.sql, 07_sp_load_raw_files.sql). Never replaced: it holds history.", _AUDIT_COLS),
    ("INTERMEDIATE", "SNAP_CUSTOMERS_BASELINE_BACKUP", "Zero-copy clone of MARTS.SNAP_CUSTOMERS taken before batch 2 "
     "(snowflake/13_snapshot_backup.sql). Safety copy; not read by dbt or the dashboard.", _SNAP_CUSTOMER_COLS),
    ("INTERMEDIATE", "SNAP_CUSTOMERS_POSTBATCH2_BACKUP", "Zero-copy clone of MARTS.SNAP_CUSTOMERS taken after batch 2 "
     "(snowflake/16_snapshot_backup_postbatch2.sql). Safety copy.", _SNAP_CUSTOMER_COLS),
    ("INTERMEDIATE", "SNAP_PRODUCTS_BASELINE_BACKUP", "Zero-copy clone of MARTS.SNAP_PRODUCTS taken before batch 2 "
     "(snowflake/13_snapshot_backup.sql). Safety copy.", _SNAP_PRODUCT_COLS),
    ("INTERMEDIATE", "SNAP_PRODUCTS_POSTBATCH2_BACKUP", "Zero-copy clone of MARTS.SNAP_PRODUCTS taken after batch 2 "
     "(snowflake/16_snapshot_backup_postbatch2.sql). Safety copy.", _SNAP_PRODUCT_COLS),
]


# ---------------------------------------------------------------------------------------------------------------------
def cell(text) -> str:
    """One markdown table cell: single line, pipes escaped."""
    return " ".join(str(text or "").split()).replace("|", "\\|")


def load(target: Path):
    manifest = json.loads((target / "manifest.json").read_text(encoding="utf-8"))
    catalog = json.loads((target / "catalog.json").read_text(encoding="utf-8"))
    return manifest, catalog


def column_tests(manifest: dict) -> dict:
    """{(unique_id of tested node, column lower): [test text]} from generic tests only."""
    out: dict = {}
    for n in manifest["nodes"].values():
        if n["resource_type"] != "test" or not n.get("column_name") or not n.get("attached_node"):
            continue
        meta = n.get("test_metadata") or {}
        kw = {k: v for k, v in (meta.get("kwargs") or {}).items() if k not in ("model", "column_name")}
        name = meta.get("name", "test")
        if name == "accepted_values":
            text = "accepted_values(" + ", ".join(str(v) for v in kw.get("values", [])) + ")"
        elif name == "relationships":
            text = f"relationships(to {cell(kw.get('to'))}.{kw.get('field')})"
        elif kw:
            text = name + "(" + ", ".join(f"{k}={v}" for k, v in kw.items()) + ")"
        else:
            text = name
        out.setdefault((n["attached_node"], n["column_name"].lower()), []).append(text)
    return {k: sorted(v) for k, v in out.items()}


def gather(manifest: dict, catalog: dict):
    """Return (objects, problems). Each object is a dict with layer, name, kind, description, built_from, columns."""
    tests = column_tests(manifest)
    objects, problems = [], []

    def upstream_desc(node: dict, col: str):
        for dep in node.get("depends_on", {}).get("nodes", []):
            up = manifest["nodes"].get(dep)
            if up and col in up["columns"] and up["columns"][col].get("description", "").strip():
                return up["columns"][col]["description"], up["name"]
        return None, None

    for kind_key, kind_cat in (("nodes", "nodes"), ("sources", "sources")):
        for uid, cat in catalog[kind_cat].items():
            node = manifest[kind_key].get(uid)
            if node is None:
                problems.append(f"{uid}: in catalog but not in manifest")
                continue
            rtype = node.get("resource_type")
            if rtype not in ("source", "model", "snapshot"):
                continue
            documented = {k.lower(): v for k, v in node["columns"].items()}
            rows = []
            for c in sorted(cat["columns"].values(), key=lambda x: x["index"]):
                col = c["name"].lower()
                desc = (documented.get(col) or {}).get("description", "").strip()
                origin = "yml"
                if not desc and rtype == "snapshot":
                    desc, up_name = upstream_desc(node, col)
                    origin = f"inherited from {up_name}" if desc else "none"
                    if not desc and col in DBT_ADDED:
                        desc, origin = DBT_ADDED[col], "dbt metadata"
                if not desc:
                    problems.append(f"{node['name']}.{col}: no description")
                    origin = "MISSING"
                rows.append({"name": col, "type": c["type"], "desc": desc, "origin": origin,
                             "tests": tests.get((uid, col), [])})
            phys = {c["name"].lower() for c in cat["columns"].values()}
            for col in documented:
                if col not in phys:
                    problems.append(f"{node['name']}.{col}: documented in yml but not in the table")
            if rtype == "source":
                built = "CSV files loaded by COPY INTO (snowflake/04, 07)"
            else:
                deps = [d.split(".")[-1] for d in node.get("depends_on", {}).get("nodes", []) if not d.startswith("test.")]
                built = ", ".join(sorted(set(deps))) or "-"
            layer = (node.get("schema") or "").upper()
            objects.append({"layer": layer, "name": node["name"], "kind": rtype if rtype != "model" else "table",
                            "description": (node.get("description") or "").strip(), "built_from": built, "columns": rows})
    layer_rank = {l: i for i, l in enumerate(LAYER_ORDER)}
    objects.sort(key=lambda o: (layer_rank.get(o["layer"], 99), o["kind"] != "snapshot" and 0 or 1, o["name"]))
    # catalog must cover every model/snapshot/source in the manifest
    in_cat = set(catalog["nodes"]) | set(catalog["sources"])
    for uid, n in list(manifest["nodes"].items()) + list(manifest["sources"].items()):
        if n.get("resource_type") in ("model", "snapshot", "source") and uid not in in_cat:
            problems.append(f"{n['name']}: in manifest but missing from the catalog (run dbt docs generate)")
    return objects, problems


def render(objects: list) -> str:
    L = []
    a = L.append
    a("# Retail360 data dictionary")
    a("")
    a("> Generated by `scripts/build_data_dictionary.py` from the dbt manifest and catalog. Do not edit part 1 by hand:")
    a("> change the yml description and re-run (`dbt docs generate`, then the script). `--check` fails if a column has no")
    a("> description or this file is stale. Part 2 is hand-maintained (clearly labelled) and compared with INFORMATION_SCHEMA.")
    a("")
    a("KPI and metric definitions (formulas, grain, decisions D1-D13): [data_model.md](data_model.md), section 3 and section 4.")
    a("Entity definitions and the ERD source: [data_model.md](data_model.md) section 1-2; diagrams in [erd.md](erd.md).")
    a("")
    a("How to read the columns: **Type** is the Snowflake type from the catalog. **Description** is from the yml. **Tests** lists the")
    a("generic dbt tests on that column (the custom business-rule tests are described in [testing.md](testing.md)). **Origin** says")
    a("where the description came from when it is not the object's own yml.")
    a("")
    a("## Part 1: dbt-managed objects (generated)")
    a("")
    a("| Layer | Object | Kind | Columns |")
    a("|---|---|---|---|")
    for o in objects:
        a(f"| {o['layer']} | `{o['name']}` | {o['kind']} | {len(o['columns'])} |")
    a("")
    for layer in LAYER_ORDER:
        group = [o for o in objects if o["layer"] == layer]
        if not group:
            continue
        a(f"### {layer}")
        a("")
        for o in group:
            a(f"#### {layer}.{o['name'].upper()} ({o['kind']})")
            a("")
            if o["description"]:
                a(cell(o["description"]))
                a("")
            a(f"Built from: {cell(o['built_from'])}")
            a("")
            a("| Column | Type | Description | Tests | Origin |")
            a("|---|---|---|---|---|")
            for c in o["columns"]:
                a(f"| `{c['name']}` | {c['type']} | {cell(c['desc'])} | {cell('; '.join(c['tests']))} | {cell('' if c['origin']=='yml' else c['origin'])} |")
            a("")
    a("## Part 2: objects not managed by dbt (HAND-MAINTAINED)")
    a("")
    a("These tables were created by SQL scripts in `snowflake/`, so dbt's catalog does not list them. Their columns are written by hand")
    a("in `HAND_TABLES` in `scripts/build_data_dictionary.py` and compared with `INFORMATION_SCHEMA.COLUMNS` (names, order, type,")
    a("nullability) by `--check --info-schema-json`. If a script changes one of these tables, update the script's list too.")
    a("")
    for schema, table, desc, cols in HAND_TABLES:
        a(f"#### {schema}.{table}")
        a("")
        a(cell(desc))
        a("")
        a("| Column | Type | Nullable | Description | Rule |")
        a("|---|---|---|---|---|")
        for name, typ, nullable, d, rule in cols:
            a(f"| `{name.lower()}` | {typ} | {nullable} | {cell(d)} | {cell(rule)} |")
        a("")
    return "\n".join(L).rstrip() + "\n"


def check_live(rows: list) -> list:
    """Compare HAND_TABLES with INFORMATION_SCHEMA.COLUMNS rows (dicts with upper-case keys)."""
    problems = []
    live: dict = {}
    for r in rows:
        live.setdefault((r["TABLE_SCHEMA"], r["TABLE_NAME"]), []).append(r)
    for schema, table, _d, cols in HAND_TABLES:
        got = sorted(live.get((schema, table), []), key=lambda r: int(r["ORDINAL_POSITION"]))
        if not got:
            problems.append(f"{schema}.{table}: not found in INFORMATION_SCHEMA")
            continue
        want = [(c[0], c[1], c[2]) for c in cols]
        have = [(r["COLUMN_NAME"], r["DATA_TYPE"], r["IS_NULLABLE"]) for r in got]
        if want != have:
            for i in range(max(len(want), len(have))):
                w = want[i] if i < len(want) else None
                h = have[i] if i < len(have) else None
                if w != h:
                    problems.append(f"{schema}.{table} position {i+1}: dictionary {w} vs Snowflake {h}")
    known = {(s, t) for s, t, _d, _c in HAND_TABLES}
    for key in live:
        if key not in known:
            problems.append(f"{key[0]}.{key[1]}: in Snowflake (matches the backup/audit query) but not in HAND_TABLES")
    return problems


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--target", type=Path, default=TARGET, help="dbt target folder with manifest.json and catalog.json")
    p.add_argument("--out", type=Path, default=OUT, help="output markdown file")
    p.add_argument("--check", action="store_true", help="do not write; fail on any gap or a stale file")
    p.add_argument("--info-schema-json", help="JSON rows from INFORMATION_SCHEMA.COLUMNS ('-' = stdin); see --print-live-sql")
    p.add_argument("--print-live-sql", action="store_true", help="print the read-only query for --info-schema-json and exit")
    args = p.parse_args(argv)

    if args.print_live_sql:
        print(LIVE_SQL)
        return 0
    manifest, catalog = load(args.target)
    objects, problems = gather(manifest, catalog)
    text = render(objects)

    if args.info_schema_json:
        raw = sys.stdin.read() if args.info_schema_json == "-" else Path(args.info_schema_json).read_text(encoding="utf-8")
        problems += check_live(json.loads(raw))

    total_cols = sum(len(o["columns"]) for o in objects)
    hand_cols = sum(len(c) for *_x, c in HAND_TABLES)
    if args.check:
        if not args.out.exists():
            problems.append(f"{args.out.name}: does not exist")
        elif args.out.read_text(encoding="utf-8") != text:
            problems.append(f"{args.out.name}: stale, differs from what the manifest/catalog would generate")
        for msg in problems:
            print("PROBLEM:", msg)
        print(f"checked {len(objects)} dbt objects / {total_cols} columns and {len(HAND_TABLES)} hand-maintained tables / "
              f"{hand_cols} columns; live check {'ON' if args.info_schema_json else 'off'}; problems: {len(problems)}")
        return 1 if problems else 0

    if problems:
        for msg in problems:
            print("PROBLEM:", msg)
        print("not written: fix the problems above first")
        return 1
    with open(args.out, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    print(f"wrote {args.out.name}: {len(objects)} dbt objects / {total_cols} columns, {len(HAND_TABLES)} hand-maintained tables / {hand_cols} columns")
    return 0


if __name__ == "__main__":
    sys.exit(main())
