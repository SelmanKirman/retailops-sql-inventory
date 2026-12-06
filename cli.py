"""CLI for a local SQLite inventory demonstration."""
import argparse
import json
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from .core import connect,setup,seed,place_order,restock,report
from .dashboard import render


def main(argv=None):
    parser=argparse.ArgumentParser(description='RetailOps SQL inventory and sales demo')
    parser.add_argument('--db',default='data/retailops.db', help='SQLite database path')
    sub=parser.add_subparsers(dest='command',required=True)
    sub.add_parser('init',help='Initialize schema and sample data')
    sub.add_parser('report',help='Print analytics summary')
    dash=sub.add_parser('dashboard',help='Export an HTML dashboard')
    dash.add_argument('--output',default='output/dashboard.html')
    orders=sub.add_parser('order',help='Place a demo order atomically')
    orders.add_argument('--customer',type=int,required=True)
    orders.add_argument('--item',action='append',required=True,help='PRODUCT_ID:QUANTITY, repeat for each item')
    stock=sub.add_parser('restock',help='Increase available stock')
    stock.add_argument('--product',type=int,required=True)
    stock.add_argument('--quantity',type=int,required=True)
    server=sub.add_parser('serve',help='Serve dashboard and JSON summary')
    server.add_argument('--port',type=int,default=8090)
    args=parser.parse_args(argv)
    Path(args.db).parent.mkdir(parents=True,exist_ok=True)
    db=connect(args.db)
    try:
        if args.command=='init':
            setup(db);seed(db)
            print('Database initialized with fictional inventory, suppliers, customers and sales.')
            return
        if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='products'").fetchone():
            parser.error('Database not initialized. Run: python -m retailops --db data/retailops.db init')
        if args.command=='report':
            print(json.dumps(report(db),indent=2))
        elif args.command=='dashboard':
            dest=Path(args.output);dest.parent.mkdir(parents=True,exist_ok=True)
            dest.write_text(render(db),encoding='utf-8')
            print(f'Generated {dest}')
        elif args.command=='order':
            items=[]
            for item in args.item:
                try:
                    pid,qty=(int(v) for v in item.split(':'))
                except (ValueError,TypeError) as exc:
                    parser.error(f'Invalid item {item!r}. Expected ID:QUANTITY')
                items.append((pid,qty))
            try:print('Created order #'+str(place_order(db,args.customer,items)))
            except ValueError as exc:parser.error(str(exc))
        elif args.command=='restock':
            try:restock(db,args.product,args.quantity);print('Stock updated')
            except ValueError as exc:parser.error(str(exc))
        elif args.command=='serve':
            database_path=args.db
            class Handler(BaseHTTPRequestHandler):
                def do_GET(self):
                    if self.path not in ('/','/api/summary'):
                        self.send_error(404);return
                    with connect(database_path) as request_db:
                        data=(json.dumps(report(request_db),indent=2).encode('utf-8') if self.path=='/api/summary' else render(request_db).encode('utf-8'))
                    self.send_response(200)
                    self.send_header('Content-Type','application/json; charset=utf-8' if self.path=='/api/summary' else 'text/html; charset=utf-8')
                    self.send_header('Content-Length',str(len(data)))
                    self.end_headers();self.wfile.write(data)
            print(f'Open http://127.0.0.1:{args.port} (Ctrl+C to stop)',flush=True)
            with ThreadingHTTPServer(('127.0.0.1',args.port),Handler) as httpd:
                try:httpd.serve_forever()
                except KeyboardInterrupt:print('\nServer stopped.')
    finally:db.close()

if __name__=='__main__':main()
