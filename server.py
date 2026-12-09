import http.server, subprocess, tempfile, os, shutil

class H(http.server.SimpleHTTPRequestHandler):
    def do_POST(self):
        if self.path != '/eps2pdf':
            return self.send_error(404)
        data = self.rfile.read(int(self.headers.get('Content-Length', 0)))
        with tempfile.TemporaryDirectory() as d:
            src, out = os.path.join(d, 'in.eps'), os.path.join(d, 'out.pdf')
            open(src, 'wb').write(data)
            r = subprocess.run([shutil.which('gs') or 'gs', '-q', '-dBATCH', '-dNOPAUSE', '-dSAFER',
                                '-dEPSCrop', '-sDEVICE=pdfwrite', '-sOutputFile=' + out, src],
                               capture_output=True)
            if r.returncode or not os.path.exists(out):
                self.send_response(500); self.end_headers()
                self.wfile.write(r.stderr[:500]); return
            pdf = open(out, 'rb').read()
        self.send_response(200)
        self.send_header('Content-Type', 'application/pdf')
        self.send_header('Content-Length', str(len(pdf)))
        self.end_headers(); self.wfile.write(pdf)

http.server.ThreadingHTTPServer(('', 8000), H).serve_forever()
