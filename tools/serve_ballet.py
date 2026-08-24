from __future__ import annotations

import argparse
import http.server
import os
import re
from pathlib import Path

ROOT = Path('visualizer').resolve()


class RangeHandler(http.server.SimpleHTTPRequestHandler):
    range_bytes: tuple[int, int] | None = None

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def send_head(self):
        path = self.translate_path(self.path)
        if os.path.isdir(path):
            return super().send_head()
        try:
            f = open(path, 'rb')
        except OSError:
            self.send_error(404, 'File not found')
            return None
        size = os.fstat(f.fileno()).st_size
        start, end = 0, size - 1
        status = 200
        header = self.headers.get('Range')
        if header:
            match = re.fullmatch(r'bytes=(\d*)-(\d*)', header.strip())
            if match:
                first, last = match.groups()
                if first:
                    start = int(first)
                    end = min(size - 1, int(last) if last else size - 1)
                elif last:
                    count = min(size, int(last))
                    start, end = size - count, size - 1
                if start > end or start >= size:
                    f.close()
                    self.send_response(416)
                    self.send_header('Content-Range', f'bytes */{size}')
                    self.end_headers()
                    return None
                status = 206
        self.range_bytes = (start, end)
        self.send_response(status)
        self.send_header('Content-type', self.guess_type(path))
        self.send_header('Content-Length', str(end - start + 1))
        self.send_header('Accept-Ranges', 'bytes')
        if status == 206:
            self.send_header('Content-Range', f'bytes {start}-{end}/{size}')
        self.send_header('Last-Modified', self.date_time_string(os.fstat(f.fileno()).st_mtime))
        self.end_headers()
        f.seek(start)
        return f

    def copyfile(self, source, outputfile):
        if not self.range_bytes:
            return super().copyfile(source, outputfile)
        remaining = self.range_bytes[1] - self.range_bytes[0] + 1
        while remaining > 0:
            chunk = source.read(min(64 * 1024, remaining))
            if not chunk:
                break
            outputfile.write(chunk)
            remaining -= len(chunk)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('port', type=int, nargs='?', default=18080)
    args = parser.parse_args()
    server = http.server.ThreadingHTTPServer(('0.0.0.0', args.port), RangeHandler)
    print(f'Gravitational Ballet dev server: http://0.0.0.0:{args.port} root={ROOT}', flush=True)
    server.serve_forever()
