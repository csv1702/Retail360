# Data generation

How the Retail360 datasets are produced, checked and re-produced. Satisfies requirements section 3
(checklist 3.1-3.14) and deliverable 8.1 (datasets plus the method used to generate them).
Design decisions: `docs/data_model.md` (D1-D13). Nothing here touches Snowflake; loading is Phase 3.

## What you get

| Folder | Contents |
|---|---|
| `data/batch1/` | The first load: `customers.csv`, `products.csv`, `orders.csv`, `order_items.csv`, `promotions.csv` (2024-01-01 to 2025-12-31) |
| `data/batch2/` | The refresh simulation (January 2026): new orders and items, plus only the *changed* customer and product rows, plus one new promotion |
| `_defects_manifest.json` (in each batch) | Every defect that was injected on purpose: file, row key, type, original and injected value |
| `_generator_meta.json` (in each batch) | Planted facts the profiler checks (hot products, low-stock products, promotion windows, batch 2 change lists) |
| `docs/data_profile_batch1.md`, `docs/data_profile_batch2.md` | Profiling reports with every number and a PASS/FAIL per target |

The two JSON files are not data to load; only the five CSVs are.

## How to run

Run from the project root with the project virtual environment.

```
.venv\Scripts\python.exe data_generation\generate_data.py --batch 1
.venv\Scripts\python.exe data_generation\generate_data.py --batch 2
.venv\Scripts\python.exe data_generation\profile_data.py --batch 1
.venv\Scripts\python.exe data_generation\profile_data.py --batch 2
```

- The generator takes about 3 seconds per batch. The profiler writes its report to `docs/` and exits with
  code 1 if any target is missed, so it can be used as a gate.
- **Repeatable:** `SEED = 360` in `data_generation/config.py`. The same seed gives byte-identical files
  (verified by comparing SHA-256 hashes of all 14 output files across two clean runs). Change the seed to get a
  different but equally valid dataset.
- **Comparing hashes after a Windows clone:** the generator writes LF line endings. A Windows `git clone` with
  `core.autocrlf true` converts the committed CSVs to CRLF in the working folder, so their SHA-256 differs from a freshly
  generated file even though the content is the same (checked 2026-12-13: all 5 batch 1 CSVs and both JSON files were
  byte-identical to the originals when generated in a fresh clone, and `git diff` showed only the line-ending warning).
  To compare hashes, clone with `git clone -c core.autocrlf=false <repo>` (or set `git config core.autocrlf false` first),
  or compare after normalising line endings.
- **Run the scripts with plain `python`** (not `python -I`): they import `config.py` from their own folder, and isolated
  mode removes that folder from the import path.
- **Batch 2 does not read batch 1's CSVs.** It rebuilds batch 1 in memory from the same seed, then creates
  the delta. So batch 2 always matches batch 1 exactly, and it can be regenerated on its own at any time.
- Every knob (volumes, dates, categories, target rates, promotion windows, defect rate, pass/fail targets) is in
  `data_generation/config.py`.

## How the generator works (order of work)

1. **Master data:** 2,000 customers (Faker `en_IN` names, 15 Indian cities, unique emails), 200 products
   in 6 categories, 8 promotions from the fixed list in the config.
2. **Orders and items:** exactly 25,000 orders, each with 1 to 6 items (about 60,000 items).
3. **Loyalty score** from each customer's spend, after the orders exist.
4. **Self-check of the clean data:** every integrity rule in `data_model.md` 1.6 is asserted. If a rule is
   broken, the generator stops and writes nothing.
5. **Defect injection and writing:** about 1% controlled defects, then the CSVs and the two JSON files.

## How each realistic shape is produced

| Requirement | How |
|---|---|
| Skewed spend (3.10) | Each customer gets a random "propensity" from a lognormal curve (`SPEND_SIGMA`), and orders are assigned in proportion to it. Result: top 20% of customers produce 71.6% of Completed revenue |
| Monthly seasonality (3.11) | Orders per month follow fixed weights (October 1.4, November 1.6, December 1.5, other months 1.0) with exact quotas, plus a small weekend boost |
| 5-8% cancelled, 3-5% returned (3.12) | Exact quotas: 6.5% Cancelled and 4.0% Returned, randomly placed (so even the 1,000-order batch 2 stays in the bands) |
| Low stock and high sales (3.13) | Exactly 10 products get `stock_quantity` below `reorder_level`. 5 "hot" products are chosen about 8 times as often as an average product (2 of them are also low stock) |
| Promotion lift (3.14) | In a window, products of the promoted category are chosen 2.5 times as often, 15% of those items get +1 quantity, and the item gets the `promotion_id` and a discounted `unit_price` |
| Loyalty score tracks spend (D2) | Spend percentile maps to score ranges (top 10% score 70-100, next 30% score 40-69, rest 0-39) with a little noise. Gold is about 11% of customers |

## Defects injected on purpose (D13)

About 1% of rows per defect type per file (at least one row). They exist so the staging layer has real cleaning to do
and so the profile can prove it finds them. What staging will do with each is planned for Phase 5.

| Defect | File(s) | Planned staging treatment |
|---|---|---|
| Exact duplicate row | all five | keep one row per primary key |
| Status in wrong case or padded (`completed`, ` CANCELLED `) | orders | trim and title-case, then `accepted_values` test |
| Category in wrong case or padded | products, promotions | trim and title-case |
| Blank city | customers | convert blank to NULL (city is nullable) |
| Blank email, **only on a duplicate copy** of a customer row | customers | keep the row that has an email, so `email` stays NOT NULL and unique |

Batch 2 has duplicates and status case defects on orders and order items only; the changed customer and product rows are clean.

## Batch 2 (January 2026) contents

| File | Rows | What it is |
|---|---|---|
| `orders.csv`, `order_items.csv` | 1,000 orders (about 2,350 items) | New orders dated 2026-01-01 to 2026-01-31; IDs continue after batch 1 (orders start at 25001) |
| `products.csv` | 30 | Same product with a new `price` (24 increases of 5-15%, 6 cuts of 5-12%); category and stock unchanged |
| `customers.csv` | 115 | 100 loyalty-score changes (36 cross a tier boundary), 10 city changes, 5 email changes; no customer appears twice |
| `promotions.csv` | 1 | Promotion 9: Home, 20%, 2026-01-12 to 2026-01-21 |

The changed customers and products are chosen only from rows with no batch-1 defect, so every change the snapshots
capture is a genuine change, never a "blank city became a real city" artefact.

## Assumptions

- Amounts are plain numbers with no currency symbol; the Indian locale is only for names and cities.
- `unit_price` is the discounted price charged (D6); `order_total` is the exact sum of quantity x unit_price. Prices
  are built in whole cents, so the sums match exactly.
- `stock_quantity` is a static column and is not reduced by orders (data_model.md 1.2).
- "About 1% defects" is read as about 1% per defect type per file, so each type is visible (total defective rows per file are roughly 1-3%).
- Uplift in the profile uses the D7 definition (average daily revenue during the window vs on days outside every window
  of that category). The profile also prints, for information only, a comparison with the 28 days either side. Seasonal
  peaks can raise the outside-window average too, so uplift is a comparison, not proof of cause.
- The promotion windows are fixed in the config (not random), so the festive-season promotions are certain to exist.
- No product category changes and no new customers or products in batch 2 (not required by the assignment; a category change would
  also invalidate earlier promotion-tagged items).
- Batch 1 and batch 2 rows for the same customer or product will sit side by side in RAW. Staging (Phase 5) must pick
  the latest batch; the snapshots (Phase 8) record the history.

## Files in `data_generation/`

| File | Purpose |
|---|---|
| `config.py` | All settings |
| `generate_data.py` | The generator (`--batch 1` or `--batch 2`) |
| `profile_data.py` | Profiling and target checks (`--batch 1` or `--batch 2`), writes the reports |
