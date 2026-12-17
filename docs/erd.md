# Retail360 diagrams (ERD, layer flow, star schema)

Satisfies requirement 2.7 and deliverable 8.5. Three Mermaid diagrams. GitHub and most Markdown viewers render them. The source-entity ERD is the same one as in
[data_model.md](data_model.md) section 2, where the columns, types and decisions D1-D13 are explained; the exact column lists of every table are in
[data_dictionary.md](data_dictionary.md).

## A. Source entities (what the CSV files contain)

Keys: PK = primary key, FK = foreign key. The dotted line between PRODUCTS and PROMOTIONS is a logical match
(`products.category = promotions.applicable_category`), not a foreign key. `order_items.promotion_id` is optional.

```mermaid
erDiagram
    CUSTOMERS ||--o{ ORDERS : "places"
    ORDERS ||--|{ ORDER_ITEMS : "contains"
    PRODUCTS ||--o{ ORDER_ITEMS : "is sold as"
    PROMOTIONS |o--o{ ORDER_ITEMS : "discounts (optional)"
    PRODUCTS }o..o{ PROMOTIONS : "same category (logical)"

    CUSTOMERS {
        INT customer_id PK
        VARCHAR name
        VARCHAR email
        VARCHAR city
        DATE registration_date
        INT loyalty_score
    }
    PRODUCTS {
        INT product_id PK
        VARCHAR name
        VARCHAR category
        DECIMAL price
        INT stock_quantity
        INT reorder_level
    }
    ORDERS {
        INT order_id PK
        INT customer_id FK
        DATE order_date
        VARCHAR status "Completed, Cancelled, Returned"
        DECIMAL order_total
    }
    ORDER_ITEMS {
        INT order_item_id PK
        INT order_id FK
        INT product_id FK
        INT quantity
        DECIMAL unit_price
        INT promotion_id FK "optional"
    }
    PROMOTIONS {
        INT promotion_id PK
        DECIMAL discount_pct
        VARCHAR applicable_category
        DATE start_date
        DATE end_date
    }
```

## B. Layer flow: from CSV files to the dashboard

```mermaid
flowchart LR
    GEN["generate_data.py<br/>(seeded)"] --> CSV["data/batch1,<br/>data/batch2<br/>CSV files"]
    CSV -- "snow stage copy" --> STG[("@STG_RETAIL360<br/>internal stage")]
    TSK["TSK_LOAD_RAW<br/>_DAILY (Task,<br/>06:30 IST,<br/>suspended)"] --> SP["SP_LOAD_RAW<br/>_FILES<br/>(procedure)"]
    STG --> SP
    SP -- "COPY INTO" --> RAW
    SP -- "one row per file" --> AUD[("RAW.AUDIT_LOG")]

    subgraph SF["Snowflake database RETAIL360"]
      RAW["RAW<br/>customers, products,<br/>orders, order_items,<br/>promotions<br/>(all VARCHAR)"]
      STGL["STAGING<br/>stg_customers,<br/>stg_products,<br/>stg_orders,<br/>stg_order_items,<br/>stg_promotions"]
      INT["INTERMEDIATE<br/>int_customer_ltv,<br/>int_order_metrics,<br/>int_product_stock_status,<br/>int_promotion_performance"]
      MARTS["MARTS<br/>dim_customers,<br/>dim_products,<br/>dim_promotions,<br/>fct_orders,<br/>fct_order_items"]
      SNAP["MARTS snapshots<br/>snap_customers,<br/>snap_products"]
      BK[("INTERMEDIATE<br/>4 backup clones")]
      RAW -- "dbt build" --> STGL --> INT --> MARTS
      STGL --> SNAP
      STGL --> MARTS
      SNAP -. "zero-copy clone" .-> BK
    end

    PIPE["run_pipeline.py<br/>load, 2 dbt passes,<br/>summary, exit code"] -. "calls" .-> SP
    PIPE -. "runs" .-> STGL
    MARTS --> APP["Streamlit in Snowflake<br/>RETAIL360_DASHBOARD<br/>(reads MARTS)"]
    APP --> USER(["ROLE_ANALYST<br/>ROLE_ENGINEER<br/>(viewers)"])
```

## C. Marts star schema

`fct_order_items` is the finest grain (one row per order line). `fct_orders` is one row per order. `net_revenue`, `net_line_revenue` and `net_quantity` count Completed
orders only (decision D1); dashboards must use them, never `order_total` or `line_total`. Dimensions are Type 1 (current values); history is in the snapshots.
`dim_promotions` has no foreign key from the facts for the date-based uplift: it is built from dates and category (decision D7); `fct_order_items.promotion_id` is the item-level tag.

```mermaid
erDiagram
    DIM_CUSTOMERS ||--o{ FCT_ORDERS : "customer_id"
    FCT_ORDERS ||--|{ FCT_ORDER_ITEMS : "order_id"
    DIM_PRODUCTS ||--o{ FCT_ORDER_ITEMS : "product_id"
    DIM_PROMOTIONS |o--o{ FCT_ORDER_ITEMS : "promotion_id (optional)"
    DIM_CUSTOMERS ||--o{ FCT_ORDER_ITEMS : "customer_id (copy)"

    DIM_CUSTOMERS {
        INT customer_id PK
        VARCHAR name
        VARCHAR city
        INT loyalty_score
        VARCHAR loyalty_tier
        DECIMAL total_spend
        INT order_count
        DECIMAL aov
        DATE last_purchase_date
        INT days_since_last_purchase
        DATE as_of_date
    }
    DIM_PRODUCTS {
        INT product_id PK
        VARCHAR name
        VARCHAR category
        DECIMAL current_price
        INT stock_quantity
        INT reorder_level
        INT units_sold_last_30d
        DECIMAL est_days_of_stock_left
        BOOLEAN low_stock_flag
        BOOLEAN high_demand_flag
    }
    DIM_PROMOTIONS {
        INT promotion_id PK
        VARCHAR promotion_label
        DECIMAL discount_pct
        VARCHAR applicable_category
        DATE start_date
        DATE end_date
        DECIMAL revenue_during
        DECIMAL revenue_outside
        DECIMAL uplift_pct
    }
    FCT_ORDERS {
        INT order_id PK
        INT customer_id FK
        DATE order_date
        DATE order_month
        VARCHAR status
        DECIMAL order_total
        DECIMAL net_revenue
        BOOLEAN is_repeat_order
        BOOLEAN has_promoted_item
    }
    FCT_ORDER_ITEMS {
        INT order_item_id PK
        INT order_id FK
        INT product_id FK
        INT customer_id
        INT promotion_id FK
        INT quantity
        DECIMAL unit_price
        DECIMAL line_total
        DECIMAL net_line_revenue
        INT net_quantity
        VARCHAR category
        BOOLEAN is_promoted
    }
```

The two snapshots `MARTS.SNAP_CUSTOMERS` (city, email, loyalty_score history) and `MARTS.SNAP_PRODUCTS` (price, category history) hang off the customer and product keys with
`dbt_valid_from` / `dbt_valid_to`; they are not part of the star and the dashboard does not read them.

## Exported images (submission copies)

The three diagrams were exported as PNG from the Mermaid source above with mermaid.live (nothing was installed) and saved in `docs/diagrams/`.

| Diagram | Image |
|---|---|
| A. Source entities | ![Source entities ERD](diagrams/erd_source_entities.png) (`docs/diagrams/erd_source_entities.png`) |
| B. Layer flow | ![Layer flow](diagrams/layer_flow.png) (`docs/diagrams/layer_flow.png`) |
| C. Marts star schema | ![Marts star schema](diagrams/marts_star_schema.png) (`docs/diagrams/marts_star_schema.png`) |

**Labels shortened on 2026-12-14 (images not yet re-exported):** to reduce clipping the label text of diagrams A, B and C was shortened without changing meaning (diagram A: the PRODUCTS-PROMOTIONS relationship label; diagram B: most node captions were split over more lines or shortened; diagram C: one relationship label). No table or column name was changed. The three PNG files in `docs/diagrams/` were exported BEFORE this change, so they still show the old labels until you re-export them.

**Known cosmetic issue in the images currently in the repository:** the exporter clipped the last character of some labels (for example the entity `CUSTOMER` for CUSTOMERS, `FCT_ORDER` for FCT_ORDERS, `VARCHAI` for VARCHAR, `TSK_LOAD_RAW_DAIL` for TSK_LOAD_RAW_DAILY). The structure and relationships are correct, the images were deliberately kept as exported,
and the Mermaid source in this file is the exact version (it has the full names, so a Markdown viewer that renders Mermaid shows them correctly).

To re-export: open <https://mermaid.live>, paste ONE diagram's text (the lines between the ` ```mermaid ` fences, not the fences; it contains no credentials or account details), then **Actions, then PNG**.
