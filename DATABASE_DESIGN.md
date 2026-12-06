# Database design and business rules

## Entity relationships

- `suppliers` (one) → `products` (many)
- `customers` (one) → `orders` (many)
- `orders` (one) → `order_items` (many)
- `products` (one) → `order_items` (many)
- `products` (one) → `stock_movements` (many)
- `orders` (one) → `stock_movements` (many, optional)

## Inventory management

- `products.stock` stores current units on hand and cannot be negative.
- An order is inserted only when its customer exists and every requested product is active and in stock.
- Creating an order, inserting its items, decrementing stock and writing stock movement entries are committed atomically. An invalid order fails without partial changes.
- Duplicate product IDs within the same order are consolidated into a single order line.
- A restock increases available stock and writes a matching positive stock movement.

## Pricing and reporting

- Product unit prices and unit costs are stored in **integer euro cents**; no floating-point accounting rounding.
- Order item price and cost snapshots preserve historical values even if catalog prices later change.
- Revenue = sum of `quantity × unit_price_cents` for completed order lines.
- Gross profit = sum of `quantity × (unit_price_cents − unit_cost_cents)`.
- Inventory valuation = sum of `on-hand stock × current unit cost`.
- Reorder alert triggers when `stock <= reorder_point`; suggested quantity is `target_stock − stock`.
- Supplier lead time is metadata for purchasing decisions, not a predictive model.

## Concurrency and scope

SQLite writes use transactions and conditional `UPDATE ... WHERE stock >= ?` to avoid negative inventory. `PRAGMA busy_timeout` allows brief lock waiting. This is a local single-workstation demonstration, not a distributed stock reservation system.

## Security and privacy

The included data are entirely fictional. Example addresses use the reserved `.invalid` top-level domain. The read-only dashboard binds to `127.0.0.1` and does not expose write endpoints.
