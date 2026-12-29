"""测试与干净复跑共用的本地静态服务器。只监听 127.0.0.1。"""
from __future__ import annotations

import functools
import http.server
import threading
from pathlib import Path
from typing import Optional


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, fmt: str, *args) -> None:  # noqa: D401
        return


class StaticServer:
    def __init__(self, directory: str | Path, port: int = 0) -> None:
        self.directory = Path(directory).resolve()
        self.port = port
        self._httpd: Optional[http.server.ThreadingHTTPServer] = None
        self._thread: Optional[threading.Thread] = None

    @property
    def base_url(self) -> str:
        if self._httpd is None:
            raise RuntimeError("server is not started")
        return f"http://127.0.0.1:{self._httpd.server_address[1]}"

    def start(self) -> "StaticServer":
        handler = functools.partial(QuietHandler, directory=str(self.directory))
        self._httpd = http.server.ThreadingHTTPServer(("127.0.0.1", self.port), handler)
        self._httpd.daemon_threads = True
        self._thread = threading.Thread(target=self._httpd.serve_forever, daemon=True)
        self._thread.start()
        return self

    def stop(self) -> None:
        if self._httpd is not None:
            self._httpd.shutdown()
            self._httpd.server_close()
            self._httpd = None
        if self._thread is not None:
            self._thread.join(timeout=5)
            self._thread = None

    def __enter__(self) -> "StaticServer":
        return self.start()

    def __exit__(self, exc_type, exc, tb) -> None:
        self.stop()
