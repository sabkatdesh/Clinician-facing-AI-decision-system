"""Check the drafted gold tables against the page (M03a). Local only: 127.0.0.1, nothing leaves this computer.

    .venv\\Scripts\\python.exe scripts\\gold_review.py        # then open http://127.0.0.1:5180

Left: the page as printed. Right: the draft; click a cell to correct it. "Save as checked" stores your name in
`checked_by`; only checked tables count in `python -m eval.run ingestion-tables`.
"""

from __future__ import annotations

import html
import json
import re
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.ingestion.profile import load_profile  # noqa: E402
from eval.ingestion_tables import GOLD_DIR  # noqa: E402

PORT = 5180
PDF = ROOT / load_profile("nelson-essentials").file
STYLE = """
body{font:15px system-ui;margin:0;display:grid;grid-template-columns:190px 1fr 1fr;height:100vh}
nav,main,aside{overflow:auto;padding:12px}nav{border-right:1px solid #ccc}nav a{display:block;padding:3px 0}
img{width:100%;min-width:1000px}table{border-collapse:collapse}td{border:1px solid #bbb;padding:4px;vertical-align:top;min-width:40px}
td:focus{outline:2px solid #06c}td.changed{background:#fff3c4}.dose{color:#b00020;font-weight:600}
button,input{font:inherit;padding:6px 10px;margin:4px 6px 4px 0}
"""
SCRIPT = """
document.querySelectorAll('td').forEach(td=>{const old=td.innerText;td.oninput=()=>td.classList.toggle('changed',td.innerText!==old)});
async function save(){const who=document.getElementById('who').value.trim();if(!who){alert('Write your name first');return}
localStorage.who=who;const rows=[...document.querySelectorAll('tr')].map(r=>[...r.cells].map(c=>c.innerText.trim()));
const r=await fetch(location.pathname,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({who,rows})});
if(r.ok)location.reload();else alert(await r.text())}
document.getElementById('who').value=localStorage.who||'';
"""


def tables() -> dict[str, dict]:
    found = [json.loads(p.read_text(encoding="utf-8")) for p in GOLD_DIR.glob("table-*.json")]
    found.sort(key=lambda t: (not t["is_dosing"], [int(x) for x in t["number"].split(".")]))
    return {t["number"]: t for t in found}


def view(number: str) -> str:
    every = tables()
    table = every[number]
    links = "".join(
        f'<a href="/{n}"{" class=dose" if t["is_dosing"] else ""}>{"&#10003;" if t["checked_by"] else "&#9633;"} {n}</a>'
        for n, t in every.items()
    )
    images = "".join(f'<img src="/page/{page}" alt="page {page}">' for page in table["pages"])
    cells = "".join(
        "<tr>" + "".join(f"<td contenteditable=plaintext-only>{html.escape(c)}</td>" for c in row) + "</tr>"
        for row in table["rows"]
    )
    done = sum(bool(t["checked_by"]) for t in every.values())
    state = f"checked by {html.escape(table['checked_by'])}" if table["checked_by"] else "not checked yet"
    return (
        f"<!doctype html><meta charset=utf-8><title>Table {number}</title><style>{STYLE}</style>"
        f"<nav><b>{done} of {len(every)} checked</b><p>Red: dose tables</p>{links}</nav><main>{images}</main>"
        f"<aside><h2>Table {number}</h2><p>{state}</p><input id=who placeholder='Your name'>"
        f"<button onclick=save()>Save as checked</button><table>{cells}</table></aside><script>{SCRIPT}</script>"
    )


class Handler(BaseHTTPRequestHandler):
    def _send(self, body: bytes, kind: str = "text/html; charset=utf-8", status: int = 200) -> None:
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _local(self) -> bool:
        """Only this page may talk to the server: another website cannot use a foreign Host or Origin."""
        hosts = {f"127.0.0.1:{PORT}", f"localhost:{PORT}"}
        origin = self.headers.get("Origin")
        return self.headers.get("Host") in hosts and (origin is None or origin.removeprefix("http://") in hosts)

    def do_GET(self) -> None:
        page = re.fullmatch(r"/page/(\d+)", self.path)
        number = self.path.strip("/") or next(iter(tables()))
        if not self._local():
            self._send(b"forbidden", status=403)
        elif page and any(int(page[1]) in t["pages"] for t in tables().values()):
            with pymupdf.open(PDF) as document:
                image = document[int(page[1]) - 1]
                text = image.get_text("dict")["blocks"]
                down = [x["dir"][1] for b in text for x in b.get("lines", [])]
                if sum(abs(d) > 0.5 for d in down) > len(down) / 2:  # printed sideways
                    image.set_rotation(90 if sum(down) < 0 else 270)
                self._send(image.get_pixmap(dpi=170).tobytes("png"), "image/png")
        elif number in tables():
            self._send(view(number).encode())
        else:
            self._send(b"not found", status=404)

    def do_POST(self) -> None:
        number = self.path.strip("/")
        if not self._local() or number not in tables():
            self._send(b"forbidden", status=403)
            return
        sent = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        table = tables()[number] | {"rows": sent["rows"], "checked_by": sent["who"]}
        target = GOLD_DIR / f"table-{number}.json"
        target.write_text(json.dumps(table, ensure_ascii=False, indent=1), encoding="utf-8")
        self._send(b"saved")

    def log_message(self, *args) -> None:
        pass


if __name__ == "__main__":
    print(f"open http://127.0.0.1:{PORT}  (Ctrl+C stops it)")
    HTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
