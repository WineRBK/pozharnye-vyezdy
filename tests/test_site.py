"""Этап 3: проверка статики сайта — данные синхронизированы, файлы на месте, JS без синтаксических ошибок."""
import hashlib
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "docs"
DATA_FILES = ["streets.json", "districts.json", "dispatch.json", "house_rules.json"]


def md5(p):
    return hashlib.md5(p.read_bytes()).hexdigest()


def test_sync_runs_and_copies_match():
    r = subprocess.run(["python3", str(ROOT / "scripts" / "sync_site_data.py")],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    for f in DATA_FILES:
        assert md5(ROOT / "data" / f) == md5(SITE / "data" / f), f


def test_site_files_exist():
    for f in ["index.html", "style.css", "app.js", "search.js"]:
        assert (SITE / f).exists(), f
    html = (SITE / "index.html").read_text(encoding="utf-8")
    for marker in ['id="q"', 'id="suggestions"', 'id="result"', "search.js", "app.js"]:
        assert marker in html, marker


def test_js_syntax():
    for f in ["app.js", "search.js"]:
        r = subprocess.run(["node", "--check", str(SITE / f)], capture_output=True, text=True)
        assert r.returncode == 0, (f, r.stderr)


def test_no_external_cdn():
    for f in ["index.html", "style.css", "app.js", "search.js"]:
        txt = (SITE / f).read_text(encoding="utf-8")
        assert "http://" not in txt and "https://" not in txt, f


def test_local_http_smoke():
    """Страница и данные отдаются локальным HTTP-сервером (200)."""
    import http.server
    import threading
    import urllib.request

    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass

    handler = lambda *a, **k: H(*a, directory=str(SITE), **k)  # noqa: E731
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        for f in ["", "search.js", "app.js", "style.css",
                  "data/streets.json", "data/dispatch.json", "data/districts.json"]:
            r = urllib.request.urlopen(f"http://127.0.0.1:{port}/{f}", timeout=5)
            assert r.status == 200, f
            assert len(r.read()) > 0, f
    finally:
        srv.shutdown()
