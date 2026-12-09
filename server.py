import http.server, subprocess, tempfile, os, shutil

class H(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header('Access-Control-Allow-Origin', '*')
        super().end_headers()
    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header('Access-Control-Allow-Methods', 'POST, GET, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', '*')
        self.end_headers()
    def do_POST(self):
        path, _, qs = self.path.partition('?')
        if path not in ('/eps2pdf', '/eps2png'):
            return self.send_error(404)
        png = path == '/eps2png'
        dpi = next((p[4:] for p in qs.split('&') if p.startswith('dpi=') and p[4:].isdigit()), '600')
        data = self.rfile.read(int(self.headers.get('Content-Length', 0)))
        with tempfile.TemporaryDirectory() as d:
            src, out = os.path.join(d, 'in.eps'), os.path.join(d, 'out.png' if png else 'out.pdf')
            open(src, 'wb').write(data)
            r = subprocess.run([shutil.which('gs') or 'gs', '-q', '-dBATCH', '-dNOPAUSE', '-dSAFER',
                                '-dEPSCrop', '-sDEVICE=pdfwrite', '-sOutputFile=' + out, src] if not png else
                               [shutil.which('gs') or 'gs', '-q', '-dBATCH', '-dNOPAUSE', '-dSAFER', '-dEPSCrop',
                                '-dOverprint=/simulate', '-dTextAlphaBits=4', '-dGraphicsAlphaBits=4',
                                '-sDEVICE=pngalpha', '-r' + dpi, '-sOutputFile=' + out, src],
                               capture_output=True)
            if r.returncode or not os.path.exists(out):
                self.send_response(500); self.end_headers()
                self.wfile.write(r.stderr[:500]); return
            pdf = open(out, 'rb').read()
        self.send_response(200)
        self.send_header('Content-Type', 'image/png' if png else 'application/pdf')
        self.send_header('Content-Length', str(len(pdf)))
        self.end_headers(); self.wfile.write(pdf)

http.server.ThreadingHTTPServer(('', 8000), H).serve_forever()
