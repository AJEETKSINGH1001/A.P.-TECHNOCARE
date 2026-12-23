"""Optional authenticated local-network phone barcode receiver."""
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import json,secrets,threading,time

class ScannerEndpoint:
    def __init__(self,process_barcode,host='127.0.0.1',port=8765,enabled=True,trusted_devices=None):
        self.process_barcode=process_barcode;self.host=host;self.port=port;self.enabled=enabled;self.token=secrets.token_urlsafe(24);self.server=None;self._recent={};self._lock=threading.Lock();self.trusted_devices=set(trusted_devices or [])
    def pair_token(self):return self.token
    def pair_device(self,ip):self.trusted_devices.add(ip);return {'device':ip,'paired':True}
    def unpair_device(self,ip):self.trusted_devices.discard(ip)
    def start(self):
        if not self.enabled:return None
        owner=self
        class Handler(BaseHTTPRequestHandler):
            def _json(self,code,obj):
                data=json.dumps(obj).encode();self.send_response(code);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
            def do_GET(self):
                if self.path=='/status':self._json(200,{'enabled':owner.enabled,'paired_devices':len(owner.trusted_devices)});return
                self._json(404,{'error':'not found'})
            def do_POST(self):
                peer=self.client_address[0]
                if self.path=='/pair':
                    if self.headers.get('X-Scanner-Token')!=owner.token:self._json(401,{'error':'unauthorized'});return
                    owner.pair_device(peer);self._json(200,{'paired':True});return
                if self.path!='/scan':self._json(404,{'error':'not found'});return
                if self.headers.get('X-Scanner-Token')!=owner.token:self._json(401,{'error':'unauthorized'});return
                if owner.trusted_devices and peer not in owner.trusted_devices:self._json(403,{'error':'device not paired'});return
                now=time.time()
                with owner._lock:
                    last=owner._recent.get(peer,0)
                    if now-last<0.10:self._json(429,{'error':'rate limited'});return
                    owner._recent[peer]=now
                try:
                    n=int(self.headers.get('Content-Length','0'))
                    if n>2048:raise ValueError('request too large')
                    payload=json.loads(self.rfile.read(n));barcode=str(payload.get('barcode','')).strip()
                    if not barcode or len(barcode)>128:raise ValueError('invalid barcode')
                    result=owner.process_barcode(barcode);self._json(200,{'accepted':True,'barcode':barcode,'result':result})
                except Exception as e:self._json(400,{'error':str(e)})
            def log_message(self,*args):pass
        self.server=ThreadingHTTPServer((self.host,self.port),Handler);threading.Thread(target=self.server.serve_forever,daemon=True).start();return self.server
    def stop(self):
        if self.server:self.server.shutdown();self.server.server_close();self.server=None
