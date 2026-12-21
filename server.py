"""Dashboard and exact evaluation hook. Run python3 server.py."""
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs
from analyst import ask, connect

ROOT=Path(__file__).resolve().parent
ANALYSIS=json.loads((ROOT/"output/analysis.json").read_text())

class Handler(BaseHTTPRequestHandler):
    def send(self,data,status=200,content_type="application/json"):
        content=json.dumps(data).encode() if content_type=="application/json" else data
        self.send_response(status);self.send_header("Content-Type",content_type);self.send_header("Content-Length",str(len(content)));self.end_headers();self.wfile.write(content)
    def do_POST(self):
        if self.path not in ['/api/ask','/api/chart']:
            self.send({"error":"Not found"},404);return
        try:
            size=int(self.headers.get('Content-Length','0'))
            if size>16000: raise ValueError()
            body=json.loads(self.rfile.read(size))
            question=body['question']
            if not isinstance(question,str) or len(question)>2000: raise ValueError()
        except (ValueError,KeyError,TypeError):
            self.send(dict(answer="Please provide a question string.",value=None,sql=""),400);return
        answer,rows=ask(question)
        self.send(answer if self.path=='/api/ask' else rows)
    def do_GET(self):
        req=urlparse(self.path)
        pages={'/':('index.html','text/html; charset=utf-8'),'/style.css':('style.css','text/css'),'/app.js':('app.js','application/javascript')}
        if req.path in pages:
            path,kind=pages[req.path];self.send((ROOT/'static'/path).read_bytes(),content_type=kind);return
        if req.path=='/executive.pdf':
            self.send((ROOT/'output/executive-readout.pdf').read_bytes(),content_type='application/pdf');return
        if req.path=='/api/bonus':
            self.send(json.loads((ROOT/'output/bonus.json').read_text()));return
        if req.path=='/api/analysis':
            self.send(ANALYSIS);return
        with connect() as db:
            if req.path=='/api/restaurants':
                self.send([dict(r) for r in db.execute("SELECT restaurant_id,name,city FROM restaurants WHERE restaurant_id IN (SELECT restaurant_id FROM campaigns) ORDER BY name")]);return
            if req.path=='/api/restaurant':
                rid=parse_qs(req.query).get('id',[''])[0]
                rows=[dict(r) for r in db.execute("SELECT r.week,r.delivered_orders,r.gmv,COALESCE(a.spend,0) spend,COALESCE(a.clicks,0) clicks,COALESCE(a.impressions,0) impressions,COALESCE(a.attributed_orders,0) attributed_orders,COALESCE(a.attributed_gmv,0) attributed_gmv FROM restaurant_week r LEFT JOIN ads_week a USING(restaurant_id,week) WHERE r.restaurant_id=? ORDER BY r.week",(rid,))]
                self.send(rows);return
            if req.path=='/api/team':
                city=parse_qs(req.query).get('city',['All'])[0]
                where="" if city=="All" else "WHERE city=?"
                args=() if city=="All" else (city,)
                rows=[dict(r) for r in db.execute(f"SELECT week,SUM(clicks) clicks,SUM(impressions) impressions,SUM(spend) spend,SUM(converting_clicks) converting_clicks,SUM(attributed_gmv) attributed_gmv,SUM(attributed_orders) attributed_orders FROM ads_week {where} GROUP BY week ORDER BY week",args)]
                cities=[dict(r) for r in db.execute("SELECT city,SUM(spend) spend,SUM(clicks) clicks,SUM(impressions) impressions,SUM(attributed_gmv) attributed_gmv,SUM(converting_clicks) converting_clicks FROM ads_week GROUP BY city ORDER BY spend DESC")]
                self.send(dict(weeks=rows,cities=cities));return
        self.send({"error":"Not found"},404)

if __name__=='__main__':
    port=int(os.environ.get('PORT','8000'))
    print(f"Boost analytics running at http://localhost:{port}",flush=True)
    ThreadingHTTPServer(('0.0.0.0',port),Handler).serve_forever()
