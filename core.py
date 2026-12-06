"""SQLite-backed inventory workflows. Amounts stored as integer cents."""
from __future__ import annotations

import sqlite3
from pathlib import Path
from datetime import datetime, timedelta
from typing import Iterable

SCHEMA = Path(__file__).resolve().parents[1] / 'sql' / 'schema.sql'


def connect(path: str | Path) -> sqlite3.Connection:
    db = sqlite3.connect(str(path))
    db.row_factory = sqlite3.Row
    db.execute('PRAGMA foreign_keys=ON')
    db.execute('PRAGMA busy_timeout=5000')
    return db


def setup(db: sqlite3.Connection) -> None:
    db.executescript(SCHEMA.read_text(encoding='utf-8'))


def seed(db: sqlite3.Connection) -> None:
    """Idempotent deterministic demonstration records; no personal customer data."""
    if db.execute('SELECT COUNT(*) FROM products').fetchone()[0]:
        return
    with db:
        db.executemany('INSERT INTO suppliers VALUES(?,?,?,?)', [
            (1,'Northstar Components',5,'northstar@example.invalid'),
            (2,'Bluefield Wholesale',8,'bluefield@example.invalid'),
            (3,'Metro Office Supply',3,'metro@example.invalid'),
        ])
        db.executemany('INSERT INTO products(id,sku,name,category,supplier_id,unit_cost_cents,unit_price_cents,stock,reorder_point,target_stock) VALUES(?,?,?,?,?,?,?,?,?,?)', [
            (1,'TECH-100','USB-C Docking Station','Electronics',1,4200,7990,22,10,35),
            (2,'TECH-110','Wireless Mouse','Electronics',1,1100,2490,8,12,30),
            (3,'TECH-120','Mechanical Keyboard','Electronics',1,3900,6990,14,8,25),
            (4,'OFF-200','A4 Notebook Pack','Office',3,300,890,30,15,50),
            (5,'OFF-210','Desk Organizer','Office',3,700,1990,5,7,25),
            (6,'HOME-300','LED Desk Lamp','Home',2,1700,3990,16,6,20),
        ])
        db.executemany('INSERT INTO customers VALUES(?,?,?)', [
            (1,'Demo Customer A','customer-a@example.invalid'),
            (2,'Demo Customer B','customer-b@example.invalid'),
            (3,'Demo Customer C','customer-c@example.invalid'),
        ])
        for p in db.execute('SELECT id,stock FROM products').fetchall():
            db.execute("INSERT INTO stock_movements(product_id,movement_type,quantity_change,note) VALUES(?,'initial',?,'Sample opening stock')", (p['id'],p['stock']))
        # Seed some historical orders through the same validated business workflow.
        for days_ago,customer,items in [
            (20,1,[(1,3),(4,4)]),
            (12,2,[(3,2),(6,2)]),
            (6,3,[(1,4),(2,2)]),
            (2,1,[(4,6),(6,1)]),
        ]:
            created=(datetime(2026,12,6,10,0)-timedelta(days=days_ago)).strftime('%Y-%m-%d %H:%M:%S')
            place_order(db, customer, items, created_at=created)


def place_order(db: sqlite3.Connection, customer_id: int, items: Iterable[tuple[int,int]], created_at: str | None=None) -> int:
    grouped: dict[int,int]={}
    for product_id,quantity in items:
        if not isinstance(product_id,int) or not isinstance(quantity,int) or quantity<=0:
            raise ValueError('Product ID and quantity must be positive integers')
        grouped[product_id]=grouped.get(product_id,0)+quantity
    if not grouped:
        raise ValueError('Order must contain at least one product')
    with db:
        if not db.execute('SELECT 1 FROM customers WHERE id=?',(customer_id,)).fetchone():
            raise ValueError('Unknown customer')
        for pid,qty in grouped.items():
            p=db.execute('SELECT stock,active FROM products WHERE id=?',(pid,)).fetchone()
            if not p or not p['active']:
                raise ValueError(f'Product {pid} not available')
            if p['stock']<qty:
                raise ValueError(f'Insufficient stock for product {pid}: {p["stock"]} available, {qty} requested')
        cursor=db.execute('INSERT INTO orders(customer_id,placed_at) VALUES(?,?)', (customer_id,created_at or datetime.now().strftime('%Y-%m-%d %H:%M:%S')))
        order_id=cursor.lastrowid
        for pid,qty in grouped.items():
            p=db.execute('SELECT unit_price_cents,unit_cost_cents FROM products WHERE id=?',(pid,)).fetchone()
            updated=db.execute('UPDATE products SET stock=stock-? WHERE id=? AND stock>=?', (qty,pid,qty))
            if updated.rowcount!=1:
                raise ValueError(f'Insufficient stock for product {pid}')
            db.execute('INSERT INTO order_items VALUES(?,?,?,?,?)', (order_id,pid,qty,p['unit_price_cents'],p['unit_cost_cents']))
            db.execute("INSERT INTO stock_movements(product_id,movement_type,quantity_change,order_id,note) VALUES(?,'sale',?,?,?)",(pid,-qty,order_id,'Order fulfillment'))
    return int(order_id)


def restock(db: sqlite3.Connection, product_id: int, quantity: int) -> None:
    if not isinstance(quantity,int) or quantity<=0:
        raise ValueError('Quantity must be a positive integer')
    with db:
        updated=db.execute('UPDATE products SET stock=stock+? WHERE id=?', (quantity,product_id))
        if updated.rowcount!=1:
            raise ValueError('Unknown product')
        db.execute("INSERT INTO stock_movements(product_id,movement_type,quantity_change,note) VALUES(?,'restock',?,'Stock replenishment')", (product_id,quantity))


def report(db: sqlite3.Connection) -> dict:
    summary=db.execute('''SELECT COUNT(DISTINCT o.id) orders,
          COALESCE(SUM(i.quantity),0) units_sold,
          COALESCE(SUM(i.quantity*i.unit_price_cents),0) revenue_cents,
          COALESCE(SUM(i.quantity*(i.unit_price_cents-i.unit_cost_cents)),0) gross_profit_cents
          FROM orders o JOIN order_items i ON o.id=i.order_id''').fetchone()
    inventory=db.execute('''SELECT COUNT(*) product_count, SUM(stock) units_in_stock,
                       SUM(stock*unit_cost_cents) stock_value_cents FROM products''').fetchone()
    top=[dict(x) for x in db.execute('SELECT * FROM v_product_sales ORDER BY revenue_cents DESC, sku LIMIT 10')]
    alerts=[dict(x) for x in db.execute('SELECT * FROM v_reorder_alerts ORDER BY (reorder_point-stock) DESC, sku')]
    products=[dict(x) for x in db.execute('''SELECT p.id,p.sku,p.name,p.category,p.stock,p.reorder_point,p.unit_price_cents,s.name supplier
                                           FROM products p JOIN suppliers s ON s.id=p.supplier_id ORDER BY p.sku''')]
    return {'summary':dict(summary),'inventory':dict(inventory),'top_products':top,'reorder_alerts':alerts,'products':products}
