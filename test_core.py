import sqlite3
import tempfile
import unittest
from pathlib import Path
from retailops.core import connect,setup,seed,place_order,restock,report
from retailops.dashboard import render

class RetailOpsTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.db=connect(Path(self.tmp.name)/'test.db')
        setup(self.db);seed(self.db)
    def tearDown(self):
        self.db.close();self.tmp.cleanup()
    def test_seed_idempotent(self):
        before=report(self.db)['summary']['orders'];seed(self.db)
        self.assertEqual(before,report(self.db)['summary']['orders'])
    def test_sales_reduces_stock(self):
        before=self.db.execute('SELECT stock FROM products WHERE id=3').fetchone()[0]
        order=place_order(self.db,2,[(3,2)])
        after=self.db.execute('SELECT stock FROM products WHERE id=3').fetchone()[0]
        self.assertEqual(after,before-2)
        self.assertEqual(self.db.execute('SELECT SUM(quantity) FROM order_items WHERE order_id=?',(order,)).fetchone()[0],2)
    def test_atomic_rollback_on_insufficient_stock(self):
        before=self.db.execute('SELECT COUNT(*) FROM orders').fetchone()[0]
        old_stock=self.db.execute('SELECT stock FROM products WHERE id=3').fetchone()[0]
        with self.assertRaises(ValueError):place_order(self.db,1,[(3,1),(2,9999)])
        self.assertEqual(before,self.db.execute('SELECT COUNT(*) FROM orders').fetchone()[0])
        self.assertEqual(old_stock,self.db.execute('SELECT stock FROM products WHERE id=3').fetchone()[0])
    def test_duplicate_items_aggregated(self):
        before=self.db.execute('SELECT stock FROM products WHERE id=3').fetchone()[0]
        order=place_order(self.db,2,[(3,1),(3,2)])
        self.assertEqual(before-3,self.db.execute('SELECT stock FROM products WHERE id=3').fetchone()[0])
        self.assertEqual(3,self.db.execute('SELECT quantity FROM order_items WHERE order_id=?',(order,)).fetchone()[0])
    def test_restock(self):
        before=self.db.execute('SELECT stock FROM products WHERE id=2').fetchone()[0]
        restock(self.db,2,10)
        self.assertEqual(before+10,self.db.execute('SELECT stock FROM products WHERE id=2').fetchone()[0])
    def test_invalid_quantity(self):
        with self.assertRaises(ValueError):restock(self.db,2,0)
        with self.assertRaises(ValueError):place_order(self.db,1,[(1,-1)])
    def test_report_and_alerts(self):
        r=report(self.db)
        self.assertEqual(4,r['summary']['orders'])
        self.assertGreaterEqual(len(r['reorder_alerts']),1)
    def test_dashboard_escaping(self):
        html=render(self.db)
        self.assertIn('Inventory intelligence',html)
        self.assertIn('Reorder recommendations',html)
        self.assertNotIn('{{REVENUE}}',html)

if __name__=='__main__':unittest.main()
