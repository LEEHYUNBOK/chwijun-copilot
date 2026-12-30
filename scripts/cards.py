#!/usr/bin/env python3
"""위키 카드 화면 — 문서를 카드로 보고, X 버튼으로 채점에서 뺀다.

사용: cards.py <wiki> [--port 8766] [--no-open] | --selftest
파일로 열면 저장할 수 없어서 127.0.0.1 서버로 띄운다. 다른 로컬 서버에 붙일 때는 handle()을 부른다.
"""
import json
import re
import sys
import unicodedata
import webbrowser
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

import status

ASSETS = Path(__file__).resolve().parent / "cards"
BASE = "/wiki-cards"
LINK = re.compile(r"\]\(<?([^)>#]+)")
TYPES = {".pdf": "application/pdf", ".png": "image/png", ".jpg": "image/jpeg", ".html": "text/html; charset=utf-8"}


def front(text):
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    meta = dict(re.findall(r'^(title|summary):\s*"?(.*?)"?\s*$', m[1], re.M)) if m else {}
    return meta, re.sub(r"<!--.*?-->", "", text[m.end():] if m else text, flags=re.S).strip()


def page(wiki):
    scores, skip, docs = status.load(wiki)["docs"], status.excluded(wiki), []
    for key, path in status.wiki_docs(wiki).items():
        meta, body = front(path.read_text(encoding="utf-8"))
        e = scores.get(key)
        d = {"key": key, "title": meta.get("title") or path.stem, "summary": meta.get("summary", ""),
             "body": body, "pct": None, "type": "채점 전", "off": key in skip}
        if e:
            d.update(type=e["type"], stale=status.sha(path) != e.get("sha256"), at=e.get("scored_at", ""))
            if e["type"] != "제외":
                s, n = status.rate(e["cells"])
                d["pct"] = round(s / n * 100, 1) if n else None
                d["cells"] = [{"name": status.CELL_NAMES[i], "v": r["verdict"], "why": r["why"], "ask": r["ask"]}
                              for i, r in enumerate(e["rows"])]
        docs.append(d)
    docs.sort(key=lambda d: (d["pct"] is None, d["pct"] or 0, d["key"]))
    data = json.dumps({"built": datetime.now().strftime("%Y-%m-%d %H:%M"), "docs": docs}, ensure_ascii=False)
    # 본문의 </script>·<!-- 가 페이지를 깨지 않게 <를 모두 이스케이프한다
    return ((ASSETS / "template.html").read_text(encoding="utf-8")
            .replace("/*MARKED*/", (ASSETS / "marked.umd.js").read_text(encoding="utf-8"))
            .replace("/*DATA*/", data.replace("<", "\\u003c")))


def linked_file(wiki, doc, target):
    """위키 문서가 실제로 링크한 파일만 내준다. 아무 경로나 읽히지 않게 한다."""
    nfc = lambda s: unicodedata.normalize("NFC", unquote(s)).removeprefix("./")
    src = status.wiki_docs(wiki).get(doc)
    if not src or nfc(target) not in {nfc(m) for m in LINK.findall(src.read_text(encoding="utf-8"))}:
        return None
    f = (src.parent / unquote(target)).resolve()
    return f if f.is_file() else None


def handle(req, wiki):
    """BaseHTTPRequestHandler 요청 하나를 처리한다. BASE로 시작하는 경로만 넘길 것."""
    def send(code, body, ctype="application/json; charset=utf-8", **extra):
        body = body if isinstance(body, bytes) else body.encode("utf-8")
        req.send_response(code)
        for k, v in {"Content-Type": ctype, "Content-Length": str(len(body)), "Cache-Control": "no-store",
                     "X-Content-Type-Options": "nosniff", **extra}.items():
            req.send_header(k, v)
        req.end_headers()
        req.wfile.write(body)

    # 다른 사이트가 위키를 읽거나 고치지 못하게 Host와 Origin을 확인한다
    host = req.headers.get("Host", "")
    if host.rsplit(":", 1)[0] not in ("127.0.0.1", "localhost"):
        return send(403, '{"error":"host"}')
    url = urlsplit(req.path)
    if req.command == "GET" and url.path.rstrip("/") == BASE:
        return send(200, page(wiki), "text/html; charset=utf-8")
    if req.command == "GET" and url.path == BASE + "/file":
        q = parse_qs(url.query)
        f = linked_file(wiki, q.get("doc", [""])[0], q.get("p", [""])[0])
        if not f:
            return send(404, "파일을 찾을 수 없어요. 옮겼거나 폴더 링크일 수 있어요.", "text/plain; charset=utf-8")
        return send(200, f.read_bytes(), TYPES.get(f.suffix.lower(), "text/plain; charset=utf-8"),
                    **({"Content-Security-Policy": "sandbox allow-scripts"} if f.suffix.lower() == ".html" else {}))
    if req.command == "POST" and url.path == BASE + "/exclude":
        if req.headers.get("Origin") != f"http://{host}":
            return send(403, '{"error":"origin"}')
        try:
            d = json.loads(req.rfile.read(int(req.headers.get("Content-Length", 0))))
            if not isinstance(d.get("off"), bool):
                raise ValueError("off는 true/false")
            status.set_excluded(wiki, d.get("key"), d["off"])
        except (ValueError, AttributeError, TypeError) as err:
            return send(400, json.dumps({"error": str(err)}, ensure_ascii=False))
        return send(200, '{"ok":true}')
    return send(404, '{"error":"not found"}')


def server(wiki, port):
    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            handle(self, wiki)
        do_POST = do_GET

        def log_message(self, *a):
            pass
    return ThreadingHTTPServer(("127.0.0.1", port), H)


def selftest():
    import tempfile
    import threading
    from urllib.error import HTTPError
    from urllib.request import Request, urlopen
    with tempfile.TemporaryDirectory() as t:
        wiki = Path(t) / "wiki"
        wiki.mkdir()
        (wiki / "a.md").write_text('---\ntitle: "가"\n---\n</script><b>x</b> [근거](../근거.txt)', encoding="utf-8")
        (wiki / "b.md").write_text("나", encoding="utf-8")
        (Path(t) / "근거.txt").write_text("증거", encoding="utf-8")
        (Path(t) / "비밀.txt").write_text("비밀", encoding="utf-8")
        s = server(wiki, 0)
        threading.Thread(target=s.serve_forever, daemon=True).start()
        root = f"http://127.0.0.1:{s.server_port}"

        def call(path, data=None, **h):
            try:
                with urlopen(Request(root + path, data and json.dumps(data).encode(), h)) as r:
                    return r.status, r.read().decode()
            except HTTPError as e:
                return e.code, ""
        code, html = call(BASE)
        assert code == 200 and "</script><b>x" not in html and "\\u003c/script>" in html
        assert call(BASE, Host="evil.test")[0] == 403
        assert call(BASE + "/file?doc=a.md&p=../%EA%B7%BC%EA%B1%B0.txt") == (200, "증거")
        assert call(BASE + "/file?doc=a.md&p=../%EB%B9%84%EB%B0%80.txt")[0] == 404
        ex = BASE + "/exclude"
        assert call(ex, {"key": "a.md", "off": True})[0] == 403  # Origin 없음
        assert call(ex, {"key": "../x.md", "off": True}, Origin=root)[0] == 400
        assert call(ex, {"key": "a.md", "off": True}, Origin=root)[0] == 200
        assert list(status.excluded(wiki)) == ["a.md"] and status.scan(wiki)["changed"] == ["b.md"]
        assert call(ex, {"key": "a.md", "off": False}, Origin=root)[0] == 200
        assert status.excluded(wiki) == {} and status.scan(wiki)["changed"] == ["a.md", "b.md"]
        s.shutdown()
    print("selftest OK")


def main(argv):
    if argv == ["--selftest"]:
        return selftest()
    port = 8766
    if "--port" in argv:
        i = argv.index("--port")
        port = int(argv[i + 1])
        del argv[i:i + 2]
    show = "--no-open" not in argv
    argv = [a for a in argv if a != "--no-open"]
    if len(argv) != 1 or not Path(argv[0]).is_dir():
        sys.exit(__doc__)
    s = server(Path(argv[0]), port)
    url = f"http://127.0.0.1:{s.server_port}{BASE}"
    print(f"{url}  (끄려면 Ctrl+C)", flush=True)
    if show:
        webbrowser.open(url)
    try:
        s.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main(sys.argv[1:])
