-- Example 1: Product sales performance, from best to worst
SELECT sku,name,units_sold,revenue_cents/100.0 AS revenue_eur,
       gross_profit_cents/100.0 AS gross_profit_eur
FROM v_product_sales ORDER BY revenue_cents DESC;

-- Example 2: Replenishment plan, supplier lead times included
SELECT sku,name,stock,suggested_reorder_quantity,supplier,lead_time_days
FROM v_reorder_alerts ORDER BY suggested_reorder_quantity DESC;

-- Example 3: Daily sales trend
SELECT date(o.placed_at) AS sales_day,
       COUNT(DISTINCT o.id) AS orders,
       SUM(i.quantity*i.unit_price_cents)/100.0 AS revenue_eur
FROM orders o JOIN order_items i ON i.order_id=o.id
GROUP BY date(o.placed_at) ORDER BY sales_day;

-- Example 4: Stock movement audit trail
SELECT p.sku, m.movement_type, m.quantity_change, m.order_id, m.moved_at
FROM stock_movements m JOIN products p ON p.id=m.product_id
ORDER BY m.id DESC;
