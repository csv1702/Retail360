# Submission checklist

Maps the five deliverables of requirements section 8 to files and folders, and lists what is still the owner's to produce. Last checked 2026-12-14. **Checklist: 114 of 115 items ticked; only 6.11 (optional Power BI) is open.** Promotion 9 uplift is +73.2% (dbt model and dashboard, whole-range baseline, D7); the batch 2 profile report's +89.8% uses a January-only baseline.
State labels: "after batch 1" = as of 2025-12-31; "after batch 2" = as of 2026-01-31 (final).

## The five deliverables

| # | Deliverable (requirements 8) | Files and folders | Checklist | Status |
|---|---|---|---|---|
| 1 | Datasets with the generation method | `data/batch1/`, `data/batch2/` (5 CSVs each + 2 JSON helper files), `data_generation/` (config, generator, profiler), `docs/data_generation.md`, `docs/data_profile_batch1.md`, `docs/data_profile_batch2.md` | 8.1 | Done. Profile checks 57/57 and 48/48. Regenerated batch 1 matches byte for byte in a fresh clone |
| 2 | Snowflake scripts: roles and grants, warehouse, database, schemas, file formats, stages, tables, stored procedures, audit table, tasks | `snowflake/00_` to `16_` and `snowflake/README.md` (run order, who runs it, record only or re-runnable); `docs/object_inventory.md`; `docs/snowflake_notes.md` | 8.2 | Done. `01_roles_wh_db.sql` is a record of the manual setup (owner compared it, fine) |
| 3 | dbt project: staging, intermediate, marts, snapshots, tests, sources, packages | `dbt_retail360/` (models, snapshots, tests, macros, `packages.yml`, `_sources.yml`); `docs/testing.md`; `docs/dbt_docs_static.html`; `docs/lineage_graph.png` | 8.3 | Done. 270 nodes pass after batch 2; 254 tests pass after batch 1 |
| 4 | Dashboard: Streamlit in Snowflake with the key KPIs and filters | `streamlit_app/`, `docs/dashboard.md`, screenshots in `docs/screenshots/` (`batch1_01`-`08` after batch 1, `batch2_01`-`08` after batch 2) | 8.4 | Done and **owner-confirmed**: checked in Snowsight after batch 1, and again after the batch 2 refresh (everything matched `docs/batch2_simulation_evidence.md` 2.4; owner's statement); 8 batch 2 screenshots saved. **Open sub-point:** no screenshot of the ROLE_ANALYST view (`docs/screenshots/batch2_05_analyst_view.png` does not exist) |
| 5 | Documentation: ERD, project structure, data dictionary, README | `docs/erd.md` (8.5), `docs/project_structure.md` (8.6), `docs/data_dictionary.md` (8.7), `README.md` (8.8); diagram images in `docs/diagrams/`; plus `docs/requirements_traceability.md`, `docs/lessons_and_viva_notes.md` | 8.5-8.8 | Done. The three diagram images exist but were exported before the labels in `docs/erd.md` were shortened (2026-12-14); re-export pending, some labels in the current images are clipped |

## Still to do by the owner

| # | Item | Why it is open |
|---|---|---|
| 1 | **Decide about the git author email before any public push** (`git config user.email "<no-reply address>"`). History was not rewritten | Commit metadata of 11 of 12 commits contains the Snowflake username (README security notes) |
| 2 | Optional: a ROLE_ANALYST screenshot | The app loaded for ROLE_ANALYST (owner's statement) but no screenshot was taken (`docs/screenshots/batch2_05_analyst_view.png` does not exist); this stays an open sub-point of 6.1 and 8.4 |
| 3 | Optional: resume `TSK_LOAD_RAW_DAILY` | Decision made: stays SUSPENDED (SHOW TASKS 2026-12-14) with `USING CRON 30 6 * * * Asia/Kolkata` (daily 06:30 IST). Nothing loads automatically today. The batch 2 files were loaded by a genuinely scheduled run (`SCHEDULED_FROM = SCHEDULE`, 2026-12-13 03:14:27) |
| 4 | Optional: Power BI second view (6.11) | Out of scope by decision (optional) |
| 5 | Re-export the three diagram images from `docs/erd.md` (labels were shortened on 2026-12-14; see the list in the erd.md note) | The PNGs in `docs/diagrams/` were exported before the change |

## Closed owner items (from your own confirmations)

- `snowflake/01_roles_wh_db.sql` compared with what was run by hand: fine.
- Task stays SUSPENDED with the original cron (read with SHOW TASKS on 2026-12-14): decision made.
- dbt docs lineage screenshot: `docs/lineage_graph.png`.
- Phase 10 dashboard checklist passed (after batch 1).
- Dashboard check after the batch 2 refresh (Refresh data compared with `batch2_simulation_evidence.md` 2.4): matched everything (owner's statement, 2026-12-14). Opened as ROLE_ANALYST: it loaded (owner's statement).
- Compute pool after the owner's screenshot session: suspended (owner's statement, 2026-12-14).
- Batch 2 screenshots: 8 files, `docs/screenshots/batch2_01_customer360.png` to `batch2_08_promotion_uplift_table.png`, all showing as-of 2026-01-31 or a date filter ending 2026-01-31.
- Diagram images: `docs/diagrams/erd_source_entities.png`, `layer_flow.png`, `marts_star_schema.png`.
- Scratch schemas: both dropped on 2026-12-12 at 06:27 after the owner's approval at the end of Phase 9 (query history); verified gone 2026-12-13.

## Verification done in Phase 12 (all read-only)

| Check | Result |
|---|---|
| `requirements.txt` validated | `pip install --dry-run` in a fresh temporary venv resolved with no conflicts; venv deleted |
| Data dictionary | `scripts/build_data_dictionary.py --check` with the live INFORMATION_SCHEMA comparison: 21 dbt objects / 206 columns and 5 hand-maintained tables / 59 columns, 0 problems |
| Script unit tests | 34 tests pass in the working tree; 22 pass in the fresh clone (the new test file was not committed yet) |
| Fresh clone | Batch 1 regenerated: all 5 CSVs and both JSON files byte-identical; `dbt deps` and `dbt parse` pass |
| Secret scan, working tree and 12 commits | No account identifier, key file name or path, private key marker or Windows user folder. `.p8` appears only as placeholder or ignore text in 5 files. `snowflakecomputing` appears in 4 files (a redaction pattern and fake test hosts); the 4 files were compared with the real account identifier: no match. **One finding:** the Snowflake username is in 11 of 12 commits' author and committer email (README security note; history not rewritten) |
| Screenshots | 8 dashboard images and the lineage graph viewed: no account identifier, username, URL or billing figure visible. They show synthetic customer names |
| Snowflake state | Task SUSPENDED with `USING CRON 30 6 * * * Asia/Kolkata`; compute pool SUSPENDED; no scratch schema; ROLE_ANALYST has SELECT on the 7 MARTS tables and USAGE on database, schema, warehouse and the app; row counts and all 6 snapshot fingerprints equal the recorded values |
| README commands | `--help` ran for `generate_data.py`, `profile_data.py` and `run_pipeline.py`; no Snowflake-writing command was run |

## Optional extras (not required)

- `dbt docs serve` lineage with the final batch 2 graph (the saved `docs/lineage_graph.png` is from before batch 2; the model graph is the same).
- Snowsight Task history and Cost Management pages as a monitoring picture (blur any account name or user name first).
