# SQL & Relational Databases Course Plan (`sql-databases`)

**Status:** Staged P2 Curriculum Blueprint (ready for `aion course factory` once source PDFs/slides are placed under `learning-protocol/input/sql_databases/sources/`).  
**Runtime Leverage:** Immediately compatible with Learning Hub's `codefmt.py` SQL highlighter, `tutor-worksheet.mjs` offline SQLite3 runner (`0.26.16+`), and the `sql-join-explorer` simulator (`lh-sim`).

## Planned 6-Unit Structure

1. **Unit 1 — Relational Model, Keys & Normal Forms (`1NF–BCNF`)**
   - Primary/foreign keys, entity/referential integrity, functional dependencies, decomposition traps.
2. **Unit 2 — `SELECT`, Filtering, 3-Valued `NULL` Logic & Sorting**
   - `WHERE` vs. `IS NULL` / `IS NOT NULL`, `COALESCE`, `ORDER BY`, `LIMIT`/`OFFSET`.
3. **Unit 3 — Joins (`INNER`, `LEFT`, `RIGHT`, `FULL`, `CROSS`, Self-Join) & Set Operations**
   - Pairs directly with `sql-join-explorer` (`lh-sim`) and `UNION` / `UNION ALL` / `INTERSECT` / `EXCEPT`.
4. **Unit 4 — Aggregation (`GROUP BY`, `HAVING`, `COUNT(*)` vs. `COUNT(col)`)**
   - Pre-group `WHERE` filtering vs. post-group `HAVING` filtering, `NULL` exclusion in aggregates.
5. **Unit 5 — Subqueries, CTEs (`WITH`) & Window Functions (`OVER`, `PARTITION BY`)**
   - Correlated vs. uncorrelated subqueries, `ROW_NUMBER()`, `RANK()`, `LAG()` / `LEAD()`.
6. **Unit 6 — Transactions, ACID, Indexing & `EXPLAIN QUERY PLAN`**
   - SQLite query plans, covering indexes, isolation anomalies.

## Deterministic SQLite Worksheet Seed (Units 2–4)

```sql
CREATE TABLE customers (customer_id INTEGER PRIMARY KEY, name TEXT, city TEXT);
INSERT INTO customers VALUES (1, 'Ana', 'Madrid'), (2, 'Ben', 'Berlin'), (3, 'Cara', 'Munich');
CREATE TABLE orders (order_id INTEGER PRIMARY KEY, customer_id INTEGER, amount INTEGER);
INSERT INTO orders VALUES (101, 1, 50), (102, 1, 80), (103, 2, 30);

SELECT c.name, COUNT(o.order_id) AS orders, COALESCE(SUM(o.amount), 0) AS total_spent
FROM customers c
LEFT JOIN orders o ON c.customer_id = o.customer_id
GROUP BY c.customer_id, c.name
HAVING COALESCE(SUM(o.amount), 0) >= 30;
```

## Build Steps (`docs/ADD_A_COURSE.md`)
1. Place reviewed SQL sources into `learning-protocol/input/sql_databases/sources/`.
2. Run `python aion.py course bootstrap sql_databases --name "SQL and Relational Databases" --type hybrid`.
3. Run `python aion.py course factory sql_databases`, author the contract from `model-brief.md`, validate with `--from-stage validate --publish`, and update `backend/course_catalog.py`, `app.json`, `setup/session-folders.json`, and `agents/sql-databases.json`.
