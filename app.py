import csv,json,os,threading,webbrowser
from pathlib import Path
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
ROOT=Path(__file__).resolve().parent
SOURCE=ROOT/'data.csv'; SAVE=ROOT/'labelled.csv'
with (SAVE if SAVE.exists() else SOURCE).open(encoding='utf-8-sig',newline='') as f:
    reader=csv.DictReader(f); rows=list(reader); fields=reader.fieldnames
byid={r['n']:r for r in rows}; lock=threading.Lock()
class Handler(BaseHTTPRequestHandler):
    def send(self,data,kind='application/json',status=200):
        self.send_response(status); self.send_header('Content-Type',kind); self.send_header('Content-Length',str(len(data))); self.send_header('Cache-Control','no-store'); self.end_headers(); self.wfile.write(data)
    def getjson(self,obj,status=200): self.send(json.dumps(obj,ensure_ascii=False).encode(),status=status)
    def do_GET(self):
        if self.path=='/': self.send((ROOT/'index.html').read_bytes(),'text/html; charset=utf-8')
        elif self.path=='/rows':
            with lock: self.getjson(rows)
        elif self.path=='/export':
            import io
            with lock:
                s=io.StringIO(); w=csv.DictWriter(s,fieldnames=fields); w.writeheader(); w.writerows(rows)
            data=s.getvalue().encode('utf-8-sig'); self.send_response(200); self.send_header('Content-Type','text/csv'); self.send_header('Content-Disposition','attachment; filename=labelled.csv'); self.send_header('Content-Length',str(len(data))); self.end_headers(); self.wfile.write(data)
        else: self.getjson({'error':'Not found'},404)
    def do_POST(self):
        try:
            if self.headers.get('Origin') not in (None,'http://'+self.headers.get('Host','')): raise ValueError('Invalid origin')
            d=json.loads(self.rfile.read(int(self.headers['Content-Length']))); r=byid[str(d['n'])]
            if self.path=='/open':
                p=ROOT/r['kml_link']; os.startfile(str(p)); self.getjson({'ok':True})
            elif self.path=='/save':
                c=str(d['true_class']); note=str(d['note']); assert c in ('','0','1','2','3','9')
                if c=='9' and not note.strip(): raise ValueError('Мэдэхгүй: note шаардлагатай')
                with lock:
                    updated=dict(r,true_class=c,note=note); tmp=SAVE.with_suffix('.tmp')
                    with tmp.open('w',encoding='utf-8-sig',newline='') as f:
                        w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(updated if x is r else x for x in rows)
                    tmp.replace(SAVE); r.update(updated)
                self.getjson({'ok':True})
            else: self.getjson({'error':'Not found'},404)
        except Exception as e: self.getjson({'error':str(e)},400)
if __name__=='__main__':
    server=ThreadingHTTPServer(('127.0.0.1',0),Handler); url=f'http://127.0.0.1:{server.server_port}'; print(url,flush=True); webbrowser.open(url); server.serve_forever()
