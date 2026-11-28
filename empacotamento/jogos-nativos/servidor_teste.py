# Servidor local pra testar o instalador sem hospedagem: entrega a pasta dos pacotes e aceita retomar
# download (Range), igual a um servidor de verdade. Uso: python servidor_teste.py <pasta> [porta] [limite MB/s]
import os, sys, re, time
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

PASTA = sys.argv[1]
PORTA = int(sys.argv[2]) if len(sys.argv) > 2 else 8754
LIMITE = float(sys.argv[3]) * 1048576 if len(sys.argv) > 3 else 0

class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    def log_message(self, *a): pass
    def do_GET(self):
        arq = os.path.join(PASTA, os.path.basename(self.path.split("?")[0]))
        if not os.path.isfile(arq):
            self.send_response(404); self.send_header("Content-Length", "0"); self.end_headers(); return
        tam = os.path.getsize(arq); ini = 0
        m = re.match(r"bytes=(\d+)-", self.headers.get("Range", ""))
        if m:
            ini = int(m.group(1)); self.send_response(206)
            self.send_header("Content-Range", "bytes %d-%d/%d" % (ini, tam - 1, tam))
        else:
            self.send_response(200)
        self.send_header("Content-Length", str(tam - ini)); self.send_header("Accept-Ranges", "bytes"); self.end_headers()
        with open(arq, "rb") as f:
            f.seek(ini)
            try:
                while True:
                    b = f.read(1 << 18)
                    if not b: break
                    self.wfile.write(b)
                    if LIMITE: time.sleep(len(b) / LIMITE)
            except OSError:
                pass

ThreadingHTTPServer(("127.0.0.1", PORTA), H).serve_forever()
