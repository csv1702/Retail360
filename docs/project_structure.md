# Project structure

Satisfies deliverable 8.6. Annotated folder tree of the repository (tracked files; git-ignored folders are listed at the end).
Scripts that create Snowflake objects: [snowflake/README.md](../snowflake/README.md). Table and column lists: [data_dictionary.md](data_dictionary.md).

```
retail360/
|-- README.md                      Start here: overview, setup, how to run, results, limitations
|-- CLAUDE.md                      Working rules for the AI assistant used on this project (not needed to run anything)
|-- requirements.txt               Pinned Python packages for the local tools (dbt, data generation, tests)
|-- .env.example                   Placeholders only. The real .env is git-ignored
|-- .gitignore                     Ignores .venv, .env, *.p8, profiles.yml, target/, dbt_packages/, logs/, __pycache__/
|
|-- data_generation/               Deliverable 8.1: seeded, repeatable generator
|   |-- config.py                  SEED = 360, volumes, dates, categories, target rates, promotion list, defect rate
|   |-- generate_data.py           python data_generation/generate_data.py --batch 1|2 -> writes data/batchN/
|   `-- profile_data.py            Profiles a batch (row counts, nulls, duplicates, ranges) and checks the targets
|
|-- data/                          Generated CSV files, committed (small, a required deliverable)
|   |-- batch1/                    customers, products, orders, order_items, promotions + _defects_manifest.json, _generator_meta.json
|   `-- batch2/                    The refresh batch: new January 2026 orders and items, price/loyalty/city/email changes, promotion 9
|
|-- snowflake/                     Deliverable 8.2: numbered SQL scripts in run order (see snowflake/README.md)
|   |-- 00_ ... 01_                Warehouse fix and the record of roles, warehouse, database, schemas, grants
|   |-- 02_ ... 05_                File format, stage, RAW tables, batch 1 load, load verification
|   |-- 06_ ... 08_                AUDIT_LOG, SP_LOAD_RAW_FILES, backfill and smoke test
|   |-- 09_ ... 12_                Time Travel and clone demo, procedure tests, scratch cleanup
|   |-- 13_, 16_                   Snapshot backup clones (before and after batch 2)
|   `-- 14_, 15_                   TSK_LOAD_RAW_DAILY and the monitoring queries
|
|-- dbt_retail360/                 Deliverable 8.3: dbt project (profile name retail360)
|   |-- dbt_project.yml            Layers, schemas, business variables (as_of_date, loyalty thresholds, HIGH_DEMAND percentile)
|   |-- packages.yml / package-lock.yml   dbt_utils 1.3.0
|   |-- profiles.yml.example       Template only. The real profiles.yml lives in your user .dbt folder, outside the repo
|   |-- macros/                    as_of_date, data_start_date, blank_to_null, generate_schema_name
|   |-- models/
|   |   |-- staging/               _sources.yml (RAW), _staging.yml, unit tests, 5 stg_ models
|   |   |-- intermediate/          4 int_ models, _intermediate.yml, unit tests
|   |   |-- marts/                 dim_customers, dim_products, dim_promotions, fct_orders, fct_order_items, _marts.yml
|   |   |-- exposures.yml          The Streamlit dashboard as a dbt exposure
|   |   `-- overview.md            Home page text for the dbt docs
|   |-- snapshots/_snapshots.yml   snap_customers (city, email, loyalty_score) and snap_products (price, category)
|   `-- tests/                     Singular tests (row-loss guards, reconciliations), business_rules/ (5), data_health/ (2), _custom_tests.yml
|
|-- streamlit_app/                 Deliverable 8.4: Streamlit in Snowflake app (deployed as RETAIL360.MARTS.RETAIL360_DASHBOARD)
|   |-- snowflake.yml              Deploy definition with an explicit list of uploaded files
|   |-- pyproject.toml             Packages for the container runtime (this, not requirements.txt, is what the app installs)
|   |-- streamlit_app.py           Entry file: sidebar filters and page navigation
|   |-- app_pages/                 customer_360, sales_and_revenue, inventory_monitoring, promotion_impact
|   |-- common/                    data_access (one function per MARTS query), cached, ui, notes
|   `-- tests/run_queries.py       Runs every app query against Snowflake and checks static rules (MARTS only, no SELECT *)
|
|-- scripts/                       Pipeline and documentation tooling
|   |-- run_pipeline.py            Load new files, two dbt passes, summary, exit codes (the "after each load" step)
|   |-- build_data_dictionary.py   Generates docs/data_dictionary.md from the dbt manifest and catalog; --check mode
|   `-- tests/                     Unit tests for both scripts (python -m unittest discover -s scripts/tests)
|
`-- docs/                          Deliverable 8.5-8.8 and evidence
    |-- requirements.md            Source of truth (the assignment text)
    |-- REQUIREMENTS_CHECKLIST.md  Every requirement as a checkbox with "Where implemented"
    |-- requirements_traceability.md   Requirement -> file -> evidence, plus the KPI map
    |-- PLAN.md, PROGRESS.md       Phased plan and the running log of what was done and decided
    |-- data_model.md              Entities, keys, KPI definitions, decisions D1-D13
    |-- erd.md                     Mermaid diagrams: entities, layer flow, star schema
    |-- data_dictionary.md         Every table and column (generated) + hand-maintained part
    |-- data_generation.md, data_profile_batch1.md, data_profile_batch2.md   How data is made and profiled
    |-- snowflake_notes.md         Time Travel, zero-copy clone, rows_rejected limits, snapshot restore steps
    |-- phase4_test_evidence.md, phase9_test_evidence.md   Proof that the procedure and custom tests can fail
    |-- testing.md                 dbt test overview (254 tests)
    |-- dashboard.md               Dashboard pages, filters, deploy, owner-rights security note
    |-- automation.md              Task, pipeline script, monitoring numbers, runbook rules
    |-- batch2_simulation_evidence.md   Batch 2 predictions, results and differences
    |-- lessons_and_viva_notes.md  Problems met and likely viva questions
    |-- object_inventory.md        Snowflake object names and the naming-convention check
    |-- SUBMISSION.md              Deliverable checklist and what is still to export by hand
    |-- dbt_docs_static.html       Single-file copy of the generated dbt docs
    |-- lineage_graph.png          Lineage graph screenshot from `dbt docs serve`
    `-- screenshots/               Dashboard screenshots (batch1_ prefix = state after batch 1)
```

Git-ignored or outside the repo (never committed): `.venv/` (Python environment), `.env`, `*.p8` (private key), `profiles.yml` (in the user's `~/.dbt/`),
`dbt_retail360/target/` and `dbt_packages/` (build output), `logs/`, `__pycache__/`, `streamlit_app/output/` (CLI build folder). The Snowflake CLI connection lives in `~/.snowflake/config.toml`.
