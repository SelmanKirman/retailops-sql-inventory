PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS suppliers (
 id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE,
 lead_time_days INTEGER NOT NULL CHECK(lead_time_days BETWEEN 1 AND 90),
 contact_email TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS products (
 id INTEGER PRIMARY KEY, sku TEXT NOT NULL UNIQUE,
 name TEXT NOT NULL, category TEXT NOT NULL,
 supplier_id INTEGER NOT NULL REFERENCES suppliers(id),
 unit_cost_cents INTEGER NOT NULL CHECK(unit_cost_cents >= 0),
 unit_price_cents INTEGER NOT NULL CHECK(unit_price_cents > 0),
 stock INTEGER NOT NULL DEFAULT 0 CHECK(stock >= 0),
 reorder_point INTEGER NOT NULL CHECK(reorder_point >= 0),
 target_stock INTEGER NOT NULL CHECK(target_stock > reorder_point),
 active INTEGER NOT NULL DEFAULT 1 CHECK(active IN (0, 1))
);
CREATE TABLE IF NOT EXISTS customers (
 id INTEGER PRIMARY KEY, name TEXT NOT NULL, email TEXT NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS orders (
 id INTEGER PRIMARY KEY, customer_id INTEGER NOT NULL REFERENCES customers(id),
 placed_at TEXT NOT NULL DEFAULT (datetime('now')),
 status TEXT NOT NULL DEFAULT 'completed' CHECK(status IN ('completed'))
);
CREATE TABLE IF NOT EXISTS order_items (
 order_id INTEGER NOT NULL REFERENCES orders(id),
 product_id INTEGER NOT NULL REFERENCES products(id),
 quantity INTEGER NOT NULL CHECK(quantity > 0),
 unit_price_cents INTEGER NOT NULL CHECK(unit_price_cents > 0),
 unit_cost_cents INTEGER NOT NULL CHECK(unit_cost_cents >= 0),
 PRIMARY KEY(order_id, product_id)
);
CREATE TABLE IF NOT EXISTS stock_movements (
 id INTEGER PRIMARY KEY,
 product_id INTEGER NOT NULL REFERENCES products(id),
 movement_type TEXT NOT NULL CHECK(movement_type IN ('initial', 'sale', 'restock')),
 quantity_change INTEGER NOT NULL CHECK(quantity_change != 0),
 order_id INTEGER REFERENCES orders(id),
 moved_at TEXT NOT NULL DEFAULT (datetime('now')),
 note TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS idx_orders_placed_at ON orders(placed_at);
CREATE INDEX IF NOT EXISTS idx_order_items_product ON order_items(product_id);
CREATE INDEX IF NOT EXISTS idx_products_supplier ON products(supplier_id);
CREATE INDEX IF NOT EXISTS idx_movements_product ON stock_movements(product_id);
CREATE VIEW IF NOT EXISTS v_reorder_alerts AS
 SELECT p.sku, p.name, p.stock, p.reorder_point, p.target_stock,
        MAX(0,p.target_stock-p.stock) AS suggested_reorder_quantity,
        s.name AS supplier, s.lead_time_days
 FROM products p JOIN suppliers s ON s.id=p.supplier_id
 WHERE p.active=1 AND p.stock<=p.reorder_point;
CREATE VIEW IF NOT EXISTS v_product_sales AS
 SELECT p.sku,p.name,p.category,
        COALESCE(SUM(i.quantity),0) AS units_sold,
        COALESCE(SUM(i.quantity*i.unit_price_cents),0) AS revenue_cents,
        COALESCE(SUM(i.quantity*(i.unit_price_cents-i.unit_cost_cents)),0) AS gross_profit_cents
 FROM products p LEFT JOIN order_items i ON i.product_id=p.id
 GROUP BY p.id;
