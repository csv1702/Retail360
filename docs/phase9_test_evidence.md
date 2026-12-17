# Phase 9 test evidence: custom tests can fail

Method (same for every test): the test SQL compiled by dbt is run twice with only the schema name changed.
1. Against a zero-copy clone of the staging tables in a scratch schema, after ONE change that breaks the rule.
2. Against the real `RETAIL360.STAGING` tables unchanged.

The clones were made with `CREATE TABLE ... CLONE` in a transient scratch schema (a permanent schema cannot hold clones of
the transient staging tables; see Notes). Real tables were only read. After each proof the changed rows were restored from
the real table and checked with `SELECT ... MINUS SELECT ...` = 0 differing rows, so the proofs are independent.
Results on real data from `dbt test --select tag:custom`: 7 of 7 PASS, 0 warnings.

| Test | Broken-row change on the clone | Failing rows on the clone | Real data |
|---|---|---|---|
| Rule 1 `assert_rule1_order_total_equals_items` | `order_total + 5` on order 1 | order 1, customer 1769, Completed, order_total 107.73, items_total 102.73, 2 items, difference 5.00 | 0 rows |
| Rule 2 `assert_rule2_promotion_dates_valid` | promotion 1 `end_date` = start_date - 1 day | promotion 1, Electronics, 2024-02-12 to 2024-02-11 | 0 rows |
| Rule 3 `assert_rule3_promoted_item_matches_promotion` | order 1283 (has a promotion 1 item) moved to 2020-01-01 | item 3058, order 1283, promotion 1, Electronics = Electronics, order date 2020-01-01, window 2024-02-12 to 2024-02-21, reason "order date outside window" | 0 rows |
| Rule 4 `assert_rule4_order_not_before_registration` | order 2 `order_date` = 2000-01-01 | order 2, customer 1508, order date 2000-01-01, registered 2022-11-29, 8368 days early | 0 rows |
| Rule 5 (existing staging tests, no new test) `expression_is_true > 0` on `unit_price` and `quantity` | item 1 `unit_price` = 0; item 2 `quantity` = 0 | each compiled test returns 1 row | 0 rows each |
| Rule 6 `assert_rule6_no_overlapping_promotions` | promotion 4 `start_date` set to promotion 1's start (both Electronics) | pair 1 and 4, Electronics, A 2024-02-12 to 2024-02-21, B 2024-02-12 to 2024-11-21 | 0 rows |
| H1 `assert_health_cancel_return_shares` (warn) | bulk change: all 848 Completed orders of 2024-03 set to Cancelled | cancelled share 0.0989 outside 0.05 to 0.08 | 0 rows |
| H2 `assert_health_top20_customer_revenue_share` (warn) | bulk change: all Completed orders set to Cancelled except one per customer (20,664 rows); each customer then has one Completed order of 100 | 1711 customers, top 343 bring 34,300 of 171,100, share 0.2005 (below 0.60) | 0 rows |

## Notes
- Rule 5 is covered by the existing tests in `dbt_retail360/models/staging/_staging.yml` (not_null and `> 0` on both columns), so no duplicate test was written. Their compiled SQL was used for the proof.
- H1 and H2 are shares, so one row cannot move them. A bulk change on the clone was used, as announced in the plan. A first H2 attempt (all Completed totals set to 100) did NOT fail because customers with more orders still earned more; the second change above was used instead.
- Rule 3 compares with the product's current category (staging holds one row per product).
- H2 on real data, both denominators: customers with at least one Completed order = 1711, top 343 give **67.35%**. All 2000 customers (top 400, the denominator used by `docs/data_profile_batch1.md`, which reported 71.6%) give **71.58%**. Both are above the 60% limit. The test uses the 1711 denominator.
- The clone schema had to be TRANSIENT: staging tables are transient (dbt default, see PROGRESS.md Phase 5), and Snowflake refuses to clone a transient table into a permanent schema ("Transient object cannot be cloned to a permanent object"). The first attempt created a permanent schema `SCRATCH_P9`, which stayed empty. Both scratch schemas were dropped on 2026-12-12 at 06:27 after the user's approval at the end of Phase 9, per Snowflake query history.
- Temporary files with the compiled SQL were kept in the OS temp folder, outside the repo.
