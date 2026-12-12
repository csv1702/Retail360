# Testing (dbt)

All results from `dbt test` on 2026-12-12: **254 tests, 254 pass, 0 warn, 0 fail, 0 error** (249 data tests + 5 unit tests).
Proof that every custom test can fail: `docs/phase9_test_evidence.md`.

## Tests by layer and type

| Layer | Generic | Singular | Unit | Custom | What the group guards against |
|---|---|---|---|---|---|
| Source (RAW) | 0 | 0 | 0 | 0 | Raw data is loaded as-is on purpose; every problem is caught in staging. Source columns are documented only |
| Staging | 48 | 7 | 1 | 0 | Duplicate or missing keys, bad types, wrong status or category spelling, rows lost in cleaning (5 `no_dropped_keys` tests), promotion_id cast failures, orphan foreign keys. Unit test: dedup and cleaning rules of `stg_customers` |
| Intermediate | 58 | 1 | 4 | 0 | Wrong tiers or flags, rates outside 0-1, one row per key, totals that do not reconcile with orders. Unit tests: tier, stock, promotion maths on mocked rows |
| Marts | 106 | 4 | 0 | 0 | Lost or duplicated rows after joins, net revenue that differs between orders, items and customers, repeat flag that differs from `int_order_metrics`, broken keys |
| Snapshots | 17 | 1 | 0 | 0 | Missing or duplicate versions, more than one current row per key |
| Custom business rules (data_model.md 1.6) | | | | 5 | Rules 1, 2, 3, 4, 6 (error). Rule 5 (quantity and unit_price above 0) is covered by the generic staging tests |
| Custom data health (warn) | | | | 2 | Cancelled and returned shares in the expected bands; top 20% of customers bring at least 60% of Completed revenue. These describe the generated data and are not business rules |

Counts come from `run_results.json` and are grouped by the models each test depends on. Generic = unique, not_null, relationships, accepted_values and dbt_utils tests declared in YAML.

## Custom tests

| Test | Plain language | Severity |
|---|---|---|
| `assert_rule1_order_total_equals_items` | An order's total equals the sum of its lines, within 0.01 | error |
| `assert_rule2_promotion_dates_valid` | A promotion does not end before it starts | error |
| `assert_rule3_promoted_item_matches_promotion` | A promoted item is in the promotion's category and ordered inside its window | error |
| `assert_rule4_order_not_before_registration` | Nobody orders before registering | error |
| `assert_rule6_no_overlapping_promotions` | Same-category promotions never share a day | error |
| `assert_health_cancel_return_shares` | 5-8% cancelled, 3-5% returned (all orders) | warn |
| `assert_health_top20_customer_revenue_share` | Top 20% of customers (with a Completed order) give 60% or more of Completed revenue | warn |

Each test returns the failing rows; zero rows = pass. Files: `dbt_retail360/tests/business_rules/`, `dbt_retail360/tests/data_health/`, descriptions in `dbt_retail360/tests/_custom_tests.yml`.

## How to run (from `dbt_retail360/`, virtual environment active)

- Everything: `dbt test`
- One layer: `dbt test --select staging` (also `intermediate`, `marts`, `snapshots`)
- Business rules only: `dbt test --select tag:business_rule`; data health only: `dbt test --select tag:data_health`; both: `tag:custom`
- Unit tests only: `dbt test --select test_type:unit`
- Models, tests and snapshots together: `dbt build`
- NEVER add `--full-refresh` to a command that includes snapshots (it deletes the history). If a full refresh is needed: `--exclude resource_type:snapshot`.
