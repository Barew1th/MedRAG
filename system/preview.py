"""Serve a local, dependency-free page for assessing integrity metadata."""

import argparse
from html import escape
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs

from .integrity import FEATURES, MODEL_PATH, load_model, predict

TITLES = {"origin": "來源驗證", "checksum": "SHA-256 校驗", "review": "人工審查"}
NAMES = {
    "verified": "已驗證", "unverified": "未驗證", "unknown": "未知",
    "match": "相符", "mismatch": "不符", "unavailable": "無預期值",
    "approved": "核准", "pending": "待審", "rejected": "拒絕",
}


def render_page(values=None, message=""):
    values = values or {"origin": "unknown", "checksum": "unavailable", "review": "pending"}
    fields = []
    for key, categories in FEATURES.items():
        options = []
        for category in categories:
            selected = " selected" if values.get(key) == category else ""
            options.append(f'<option value="{category}"{selected}>{NAMES[category]}</option>')
        fields.append(f'<label for="{key}">{TITLES[key]}</label>'
                      f'<select name="{key}" id="{key}">{"".join(options)}</select>')
    return f"""<!doctype html>
<html lang="zh-Hant">
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>文件完整性檢查</title>
<style>
body {{ font: 1rem/1.6 system-ui, sans-serif; margin: 3rem auto; padding: 0 1rem;
        max-width: 38rem; color: #15312c; background: #f4f8f6; }}
main {{ background: white; padding: 1.5rem; border: 1px solid #c9d9d3; border-radius: .6rem; }}
h1 {{ margin-top: 0; line-height: 1.2; }}
label, select {{ display: block; }}
select, button {{ font: inherit; padding: .5rem; margin: .3rem 0 1rem; }}
button {{ background: #115747; color: white; border: 0; border-radius: .3rem; cursor: pointer; }}
output:not(:empty) {{ display: block; padding: .7rem; background: #e4f3ec; }}
</style>
<main><h1>文件完整性檢查</h1>
<p>選擇已知的驗證結果，取得文件匯入前的複核提示。</p>
<form method="post" action="/">
{''.join(fields)}
<button type="submit">檢查</button>
</form>
<output aria-live="polite">{escape(message)}</output>
<p>模型以合成資料訓練。分數只供複核參考。</p>
</main></html>"""


class Handler(BaseHTTPRequestHandler):
    def reply(self, page, status=HTTPStatus.OK):
        body = page.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/":
            self.reply(render_page())
        else:
            self.send_error(HTTPStatus.NOT_FOUND)

    def do_POST(self):
        if self.path != "/":
            self.send_error(HTTPStatus.NOT_FOUND)
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 1 <= length <= 1024:
                self.send_error(HTTPStatus.BAD_REQUEST)
                return
            form = parse_qs(self.rfile.read(length).decode("utf-8"), max_num_fields=len(FEATURES))
            values = {key: entries[0] for key, entries in form.items()}
            result = predict(self.server.model, values)
        except ValueError as exc:
            self.reply(render_page(message=str(exc)), HTTPStatus.BAD_REQUEST)
            return
        label = "建議複核" if result["label"] == "malicious" else "低風險"
        self.reply(render_page(values, f"{label}｜風險分數 {result['malicious_score']:.1%}"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--model", default=MODEL_PATH)
    args = parser.parse_args()
    model = load_model(args.model)
    with ThreadingHTTPServer(("127.0.0.1", args.port), Handler) as server:
        server.model = model
        print(f"http://127.0.0.1:{server.server_port}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
