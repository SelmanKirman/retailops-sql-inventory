<img width="1365" height="1131" alt="retailops-dashboard" src="https://github.com/user-attachments/assets/2dd638ca-b8e2-453d-8ca7-127a1caa52d2" />

# RetailOps — SQL Inventory & Sales Analytics

**SQLite · Python 3.10+ · SQL reporting · Transaction-safe orders · Restock recommendations · Browser dashboard**

RetailOps is a local inventory and sales management demonstration combining a relational SQL database, stock-control business logic and a clean browser-based analytics dashboard.

![RetailOps analytics dashboard](screenshots/retailops-dashboard.png)

> **Demo:** Uses fictional suppliers, customers, prices and sales. It is not connected to a live retailer, payment provider or production system.

## Key features

- Relational database with **six tables**: suppliers, products, customers, orders, order items and stock movements
- SQL foreign keys, constraints, indexes and reusable analytics views
- Transactional order creation that checks availability and decrements stock
- Stock replenishment with an auditable movement history
- Low-stock alerts and **recommended reorder quantities** linked to supplier lead times
- Product-level sales, revenue, cost-based gross profit and inventory valuation
- Read-only local dashboard served at `http://127.0.0.1:8090`
- Example SQL queries for sales trends, profit, purchasing and movement audits
- Python `unittest` regression tests; no third-party packages required

## Quick start (Windows / VS Code)

**Prerequisite:** Python 3.10 or newer. You can use any working Conda environment. No `pip install` required.

Open the **repository folder** in VS Code, then run these commands in the PowerShell terminal:

```powershell
# Create the SQLite database and populate fictional records
python -m retailops init

# View the analytics dashboard in your browser
python -m retailops serve
```

Open **http://127.0.0.1:8090**. To stop the local server, press **Ctrl+C** in the terminal running it.

To export a **standalone HTML dashboard** instead:

```powershell
python -m retailops dashboard --output output/dashboard.html
start output/dashboard.html
```

## Try stock management

Open a **second** terminal in the same project folder:

```powershell
# Inspect sales, products and reorder alerts
python -m retailops report

# Sell 2 units of product 3 to sample customer 1
python -m retailops order --customer 1 --item 3:2

# Replenish product 2 by 20 units
python -m retailops restock --product 2 --quantity 20
```

Refresh the browser dashboard after these commands. The numbers will change because the application uses the same local SQLite database. Running `init` again will not duplicate the sample inventory.

To reset all demo data, stop the server, delete `data/retailops.db` and run `python -m retailops init` again.

## Run automated tests

```powershell
python -m unittest discover -s tests -v
```

## Repository structure

```text
RetailOps_SQL_Inventory/
├── retailops/
│   ├── __main__.py            # CLI entry point
│   ├── cli.py                 # Commands and local HTTP server
│   ├── core.py                # Order transactions, restocking, reporting
│   └── dashboard.py           # Browser dashboard rendering
├── sql/
│   ├── schema.sql             # Tables, constraints, indexes, views
│   └── example_queries.sql    # Useful analyst queries
├── tests/
│   └── test_core.py           # Automated unit tests
├── screenshots/
│   └── retailops-dashboard.png
├── data/                       # Local database generated when initialized
├── docs/
│   └── DATABASE_DESIGN.md
├── README.md
├── requirements.txt           # No external dependencies
└── .gitignore
```

## Database and SQL examples

![Database relationships](screenshots/database-relationships.png)

The `v_product_sales` SQL view aggregates sales and gross profit per product. The `v_reorder_alerts` view identifies low stock and proposes replenishment back to target stock.

For example:

```sql
SELECT sku, name, stock, suggested_reorder_quantity, supplier, lead_time_days
FROM v_reorder_alerts
ORDER BY suggested_reorder_quantity DESC;
```

See [database design](docs/DATABASE_DESIGN.md) and [example queries](sql/example_queries.sql).

## API endpoint

While the local demo server is running:

- `GET /` — responsive dashboard
- `GET /api/summary` — JSON analytics summary

The order and restock operations are provided through the CLI; the web interface is intentionally read-only.

## Scope and limitations

- Database uses SQLite locally, not a hosted commercial database.
- The dataset is small and fictional; figures are examples, not business results.
- Gross profit means revenue minus stored unit costs. It excludes tax, shipping, overhead and discounts.
- Reorder quantities use fixed stock thresholds, not demand forecasting.
- No authentication, multi-user access, payment processing, invoicing or deployed cloud service.
- Intended as a reproducible backend/SQL portfolio demonstration, not production retail software.
