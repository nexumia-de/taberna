"""Blank map tiles from a local server, for tests and screenshots.

`python3 tests/tile_server.py [port]` serves them (default 8765); run the
app with `TABERNA_TILE_URL=http://127.0.0.1:8765/{z}/{x}/{y}.png`. Live
tiles never go into committed screenshots or tests.
"""

import struct
import sys
import threading
import zlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


def png(size: int = 256) -> bytes:
    """A pale tile with a darker edge, so that the tile grid shows when the map moves."""

    def chunk(kind: bytes, data: bytes) -> bytes:
        body = kind + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body))

    edge, fill = b"\xc8\xd0\xd0", b"\xe8\xec\xe8"
    border = edge * size
    inner = edge + fill * (size - 2) + edge
    rows = b"".join(b"\x00" + (border if y in (0, size - 1) else inner) for y in range(size))
    header = struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b"")


class TileServer(ThreadingHTTPServer):
    """Answers every path with the same tile (status `status`).

    `agents` has the User-Agent and `paths` the path of each request.
    """

    def __init__(self, port: int = 0) -> None:
        self.status = 200
        self.agents: list[str] = []
        self.paths: list[str] = []
        self._tile = png()
        super().__init__(("127.0.0.1", port), _Handler)

    @property
    def url(self) -> str:
        return f"http://127.0.0.1:{self.server_port}/{{z}}/{{x}}/{{y}}.png"


class _Handler(BaseHTTPRequestHandler):
    server: TileServer

    def do_GET(self) -> None:
        self.server.agents.append(self.headers.get("User-Agent", ""))
        self.server.paths.append(self.path)
        tile = self.server._tile
        self.send_response(self.server.status)
        self.send_header("Content-Type", "image/png")
        self.send_header("Content-Length", str(len(tile)))
        self.end_headers()
        self.wfile.write(tile)

    def log_message(self, *_) -> None:
        pass


def serve(port: int = 0) -> TileServer:
    server = TileServer(port)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


if __name__ == "__main__":
    server = serve(int(sys.argv[1]) if len(sys.argv) > 1 else 8765)
    print(server.url, flush=True)
    threading.Event().wait()
