"""Tiny stdlib web dashboard: python -m farmpay.web  -> http://localhost:8765"""
from __future__ import annotations

import html
import json
from http.server import BaseHTTPRequestHandler, HTTPServer

from .demo import run_offline

PAGE = """<!doctype html><html><head><meta charset=utf-8>
<title>FarmPay</title><style>
body{{font-family:system-ui;margin:2rem auto;max-width:720px;padding:0 1rem}}
.bar{{background:#e5e7eb;border-radius:8px;height:14px}} .fill{{background:#16a34a;height:14px;border-radius:8px}}
.card{{border:1px solid #ddd;border-radius:12px;padding:1rem;margin:1rem 0}}
</style></head><body><h1>🌱 FarmPay</h1>
<p>Poultry cooperative savings + supplier payments on Stellar.</p>{body}
</body></html>"""


def render() -> str:
    s = run_offline()
    parts = [f"<h2>{html.escape(s['cooperative'])} · {s['members']} members</h2>"]
    for o in s["orders"]:
        parts.append(
            f"<div class=card><b>{html.escape(o['title'])}</b> — {html.escape(o['supplier'])}<br>"
            f"{o['raised_xlm']} / {o['target_xlm']} XLM · status: {o['status']}"
            f"<div class=bar><div class=fill style='width:{o['progress_pct']}%'></div></div></div>")
    for g in s["goals"]:
        parts.append(
            f"<div class=card>🎯 {html.escape(g['title'])}: {g['saved_xlm']} / "
            f"{g['target_xlm']} XLM ({g['progress_pct']}%)</div>")
    return PAGE.format(body="".join(parts))


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/api/summary":
            body = json.dumps(run_offline()).encode()
            ctype = "application/json"
        else:
            body = render().encode()
            ctype = "text/html; charset=utf-8"
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    print("FarmPay at http://localhost:8765")
    HTTPServer(("127.0.0.1", 8765), Handler).serve_forever()
