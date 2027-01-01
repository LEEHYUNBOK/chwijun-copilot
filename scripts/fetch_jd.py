#!/usr/bin/env python3
"""채용공고 본문 수집기 — job-fit/job-scan의 ATS별 curl 조합을 코드로 고정.

사용: python3 scripts/fetch_jd.py <공고URL>
출력: 마크다운(메타 헤더 + 본문). 못 가져오면 retrieved=false와 이유를 출력하고 exit 1.

지원 ATS: 원티드 · 사람인(쿠키 절차 포함) · 자소설닷컴 · LG Careers ·
Greenhouse · Ashby · greetinghr · 그 외 Next.js(__NEXT_DATA__) · 일반 HTML
"""
import html
import ipaddress
import json
import os
import re
import socket
import sys
import tempfile
import threading
import urllib.error
import urllib.parse
import urllib.request
from http.client import HTTPSConnection
from datetime import datetime, timedelta, timezone
from http.cookiejar import CookieJar
from html.parser import HTMLParser

UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
      "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36")


def http(url, data=None, headers=None, opener=None, timeout=20, limit=None, raw=False):
    h = {"User-Agent": UA, "Accept-Language": "ko,en"}
    h.update(headers or {})
    if data is not None and not isinstance(data, bytes):
        data = json.dumps(data).encode()
        h.setdefault("Content-Type", "application/json")
    req = urllib.request.Request(url, data=data, headers=h)
    op = opener or urllib.request.build_opener()
    r = op.open(req, timeout=timeout)
    body = r.read(limit)
    if limit and len(body) < limit and r.length:  # read(limit)는 중간에 끊겨도 받은 만큼만 조용히 돌려준다
        raise OSError("전송이 중간에 끊김")
    return body if raw else body.decode("utf-8", "replace")


def get_json(url, **kw):
    kw["headers"] = {"Accept": "application/json", **kw.get("headers", {})}
    return json.loads(http(url, **kw))


def strip_html(s):
    s = re.sub(r"<(style|script)[^>]*>.*?</\1>", " ", s, flags=re.S | re.I)
    s = re.sub(r"<(br|/p|/li|/div|/h[1-6]|/tr)[^>]*>", "\n", s, flags=re.I)
    s = re.sub(r"<li[^>]*>", "- ", s, flags=re.I)
    s = re.sub(r"<[^>]+>", " ", s)
    s = html.unescape(s)
    s = re.sub(r"[ \t]+", " ", s)
    return re.sub(r"\n\s*\n+", "\n\n", s).strip()


def next_data(page_html):
    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', page_html, re.S)
    return json.loads(m.group(1)) if m else None


def long_strings(obj, minlen=200, acc=None):
    """JSON 트리에서 본문일 법한 긴 문자열을 전부 수집(구조를 모르는 Next.js용)."""
    if acc is None:
        acc = []
    if isinstance(obj, dict):
        for v in obj.values():
            long_strings(v, minlen, acc)
    elif isinstance(obj, list):
        for v in obj:
            long_strings(v, minlen, acc)
    elif isinstance(obj, str) and len(obj) >= minlen:
        acc.append(obj)
    return acc


def out(title, company, body, url, source, status="", deadline="", note="", images=()):
    lines = [f"# {title or '(제목 미상)'}" + (f" — {company}" if company else "")]
    lines.append(f"- source: {source}")
    lines.append(f"- url: {url}")
    if status:
        lines.append(f"- status: {status}")
    if deadline:
        lines.append(f"- deadline: {deadline}")
    if note:
        lines.append(f"- note: {note}")
    # 공고 값에 줄바꿈을 넣어 머리말에 가짜 `- image:` 줄을 끼우지 못하게 한다
    lines = [" ".join(x.splitlines()) for x in lines] + list(images)
    print("\n".join(lines) + "\n\n" + (body or "(본문 없음)"))


def fail(url, why):
    print(f"# retrieved=false\n- url: {url}\n- reason: {why}\n"
          "- 조치: 사용자에게 본문 붙여넣기를 요청한다. 창작 금지.")
    sys.exit(1)


def q(url, key):
    return urllib.parse.parse_qs(urllib.parse.urlparse(url).query).get(key, [None])[0]


# ---------- ATS별 핸들러 ----------

def wanted(url):
    jid = re.search(r"/wd/(\d+)", url).group(1)
    j = get_json(f"https://www.wanted.co.kr/api/v4/jobs/{jid}")["job"]
    status = j.get("status", "")
    if status != "active":
        status += " ⚠️ 유령공고 가능성 — 등록 금지"
    d = j.get("detail") or {}
    body = "\n\n".join(f"## {k}\n{d[k]}" for k in
                       ("intro", "main_tasks", "requirements", "preferred_points", "benefits")
                       if d.get(k))
    skills = ", ".join(t["title"] for t in j.get("skill_tags", []))
    if skills:
        body += f"\n\n## skill_tags\n{skills}"
    out(j.get("position"), (j.get("company") or {}).get("name"), body, url,
        "wanted-api", status, j.get("due_time") or "상시")


class Shown(HTMLParser):
    """화면에 보이는 글자와 이미지. 주석·스크립트 속 내용은 표준 파서가 걸러 준다. imgs 값이 False면 받을 수 없는 모양이다."""
    # ponytail: 실제 이미지 공고 9건이 모두 src="https://…" 모양. 지연 로딩 같은 다른 모양은 못 받은 것으로 센다
    def __init__(self, page):
        super().__init__()
        self.imgs, self.parts, self.skip = {}, [], False
        # 3.9는 주소 속 &region을 ®ion으로 바꾸므로 &를 감싸 넣고 글자는 나중에 푼다
        self.feed(re.sub(r"&(?!#)", "&amp;", page.replace("&amp;", "&")))
        self.close()
        self.text = html.unescape("\n".join(self.parts))

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        src = a.get("src") or ""
        self.skip = tag in ("script", "style")
        if tag in ("img", "source"):  # <picture>의 source는 못 받은 것으로 센다
            plain = src.startswith("https://") and not {"data-src", "srcset"} & set(a)
            self.imgs[src if plain else self.get_starttag_text()] = plain

    def handle_endtag(self, tag):
        self.skip = False

    def handle_data(self, data):
        if data.strip() and not self.skip:
            self.parts.append(data.strip())


def public_connect(address, *a, **k):
    """공고에 적힌 주소는 믿을 수 없다 — 이름을 한 번만 조회해 공인 IP인지 보고, 바로 그 IP로 연결한다."""
    ip = socket.getaddrinfo(*address, type=socket.SOCK_STREAM)[0][4][0]
    addr = ipaddress.ip_address(ip)
    if not addr.is_global or addr.is_multicast or getattr(addr, "is_site_local", False):
        raise OSError(f"내부망 주소: {ip}")
    return socket.create_connection((ip, address[1]), *a, **k)


class PublicHTTPS(HTTPSConnection):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self._create_connection = public_connect  # 인증서는 원래 이름으로 확인된다


class PublicHTTPSHandler(urllib.request.HTTPSHandler):
    def https_open(self, req):
        return self.do_open(PublicHTTPS, req)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a):
        return None


def save_images(imgs, limit=30, max_bytes=15_000_000, seconds=60):
    """본문 이미지를 임시 폴더에 받아 머리말에 넣을 줄로 돌려준다. 못 받은 것이 있으면 마지막 줄에 알린다."""
    op, lines = urllib.request.build_opener(urllib.request.ProxyHandler({}), PublicHTTPSHandler(), NoRedirect()), []

    def work():
        # getproxies()는 NO_PROXY 하나만 있어도 OS 설정을 보지 않으므로 맥·윈도우 설정을 따로 합친다
        system = [getattr(urllib.request, n, dict)() for n in ("getproxies_macosx_sysconf", "getproxies_registry")]
        if {"https", "all"} & set().union(urllib.request.getproxies(), *system):
            return  # 프록시를 써야 하는 망에서는 직접 연결하지 않는다 — 못 받음으로 알린다
        for src in [s for s, plain in imgs.items() if plain][:limit]:
            try:
                src = urllib.parse.quote(src, safe=":/?&=%#+,;@~")  # 한글 파일명
                data = http(src, opener=op, timeout=10, limit=max_bytes, raw=True)
                ext = next(e for m, e in ((b"\x89PNG", "png"), (b"\xff\xd8\xff", "jpg"), (b"GIF8", "gif"), (b"RIFF", "webp"))
                           if data.startswith(m) and len(data) < max_bytes)
                # 치우는 일은 OS의 임시 폴더 정리에 맡긴다
                path = os.path.join(tempfile.mkdtemp(prefix="chwijun_jd_img_"), f"{len(lines) + 1}.{ext}")
                with open(path, "wb") as f:
                    f.write(data)
                lines.append(f"- image: {path} (원본: {src})")
            except Exception:  # 이미지 하나 때문에 공고 전체를 잃지 않는다. 아래에서 못 받음으로 센다
                continue

    th = threading.Thread(target=work, daemon=True)
    th.start()
    th.join(seconds)  # 느린 서버가 스캔 전체를 붙잡지 못하게. 그때까지 받은 것만 쓴다
    lines = list(lines)
    if len(imgs) > len(lines):
        lines.append(f"- image 못 받음: {len(imgs) - len(lines)}장")
    return lines


def saramin(url):
    rec = q(url, "rec_idx") or re.search(r"rec_idx=(\d+)", url).group(1)
    view = f"https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx={rec}"
    op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(CookieJar()))
    page = http(view, opener=op)  # 쿠키 먼저 — 없이 detail 치면 남의 공고가 온다
    og = dict(re.findall(r'<meta property="og:(title|description)" content="([^"]*)"', page))
    if not og.get("title"):
        fail(url, "og:title 없음 — 공고 소멸/마감으로 판단")
    detail = http(f"https://www.saramin.co.kr/zf_user/jobs/relay/view-detail?rec_idx={rec}",
                  opener=op, headers={"Referer": view})
    # 사람인은 블라인드 채용이 아닌 공고에도 이 안내를 숨긴 채 남겨 둔다. 본문에 섞이면 학력 요건 판정이 틀어진다.
    # ponytail: 판정을 바꾸는 이 줄만 뺀다. 다른 숨은 서식은 빈 제목 정도라 둔다
    detail = re.sub(r'<tr id="blindCaution" style="display: ?none;?">\s*<td>[^<]*</td>\s*</tr>', "", detail)
    body, shown = strip_html(detail), Shown(detail)
    # ponytail: 150자 기준은 실제 공고 88건에서 잡음(이미지 공고 101자 이하, 글자 공고 267자 이상)
    image_only = shown.imgs and len(re.sub(r"[\W_]+", "", shown.text)) < 150
    if image_only:
        body = shown.text  # 이미지 공고는 주석에 지난 공고가 통째로 남아 있기도 해 보이는 글자만 쓴다
    # 회사명이 본문에 안 나오는 공고가 흔해 기계 판정은 오탐한다.
    # ponytail: 쿠키 플로우가 오배송(타 공고 서빙)의 근본 원인을 막고, 의미 대조는 호출자 몫.
    tokens = [t for t in re.findall(r"[가-힣A-Za-z0-9]{3,}", og["title"]) if t != "사람인"][:5]
    note = ("" if any(t in body for t in tokens)
            else "본문에 og:title 토큰 없음 — og:title 직무와 본문이 같은 공고인지 대조할 것")
    images = ()
    if image_only:
        images = save_images(shown.imgs)
        note = " / ".join(filter(None, [note, "본문 글자가 적고 이미지가 있음 — 아래 이미지를 열어 읽을 것"]))
    out(og["title"], "", (og.get("description", "") + "\n\n" + body).strip(), url,
        "saramin(cookie)", note=note, images=images)


def jasoseol(url):
    jid = re.search(r"/recruit/(\d+)", url).group(1)
    j = get_json(f"https://jasoseol.com/api/v1/employment_companies/{jid}")
    emp = "\n".join(f"- {e.get('field')} (duty={e.get('duty_group_ids')}, "
                    f"졸업={e.get('graduate_condition')}, 어학={e.get('english_score_requirement')})"
                    for e in j.get("employments", []))
    body = f"## 모집 직무\n{emp}\n\n원문(자격요건·근무지는 여기서 확인): {j.get('employment_page_url')}"
    out(j.get("title") or j.get("name"), j.get("name"), body, url, "jasoseol-api",
        deadline=str(j.get("end_time") or ""), note="상세 본문은 employment_page_url 원문 필요")


def lg(url):
    jid = int(q(url, "jobNoticeId"))
    hdr = {"Origin": "https://careers.lg.com", "Referer": "https://careers.lg.com/"}
    d = get_json("https://api.careers.lg.com/rmk/job/retrieveJobNoticesDetail",
                 data={"jobNoticeId": jid}, headers=hdr)["data"]["jobNoticesDetail"]
    # 제목·회사·마감은 목록 API에만 있다
    lst = get_json("https://api.careers.lg.com/rmk/job/retrieveJobNoticesList",
                   data={"lnbSearch": "", "hashTagText": "", "recDate": "CREATION_DATE",
                         "order": "DESC", "careerList": [], "companyCodeList": [],
                         "desireLocList": [], "jobGroupList": []},
                   headers=hdr)["data"]["jobNoticeList"]
    meta = next((x for x in lst if x.get("jobNoticeId") == jid), {})
    secs = []
    for r in d.get("recList", []):
        secs.append(f"## {r.get('jobGroupName') or ''} {r.get('jobCodeName') or ''} ({r.get('locationName') or ''})\n"
                    f"[담당] {strip_html(r.get('mainTask') or '')}\n"
                    f"[필수] {strip_html(r.get('requiredItem') or '')}\n"
                    f"[우대] {strip_html(r.get('preferredItem') or '')}\n"
                    f"{strip_html(r.get('detailContext') or '')}")
    prc = " → ".join(p.get("displayName", "") for p in d.get("prcList", []))
    body = "\n\n".join(secs) + (f"\n\n## 전형\n{prc}" if prc else "")
    out(meta.get("jobNoticeName"), meta.get("companyName"), body, url, "lg-careers-api",
        deadline=str(meta.get("recEndDateTime") or ""),
        note=meta.get("careerTypeName", ""))


def greenhouse(url):
    m = re.search(r"greenhouse\.io/([^/]+)/jobs/(\d+)", url)
    if m:
        org, jid = m.groups()
    else:
        jid = q(url, "gh_jid")
        org = urllib.parse.urlparse(url).hostname.split(".")[0]
    j = get_json(f"https://boards-api.greenhouse.io/v1/boards/{org}/jobs/{jid}")
    out(j.get("title"), org, strip_html(html.unescape(j.get("content", ""))), url,
        "greenhouse-api", deadline="", note=(j.get("location") or {}).get("name", ""))


def ashby(url):
    org, uid = re.search(r"ashbyhq\.com/([^/]+)/([0-9a-f-]{36})", url).groups()
    j = get_json(f"https://api.ashbyhq.com/posting-api/job-board/{org}?includeCompensation=true")
    job = next((x for x in j.get("jobs", []) if x.get("id") == uid), None)
    if not job:
        fail(url, "Ashby job-board에 해당 id 없음 — 마감 추정")
    out(job.get("title"), org, job.get("descriptionPlain") or strip_html(job.get("descriptionHtml", "")),
        url, "ashby-api", note=job.get("location", ""))


def greeting(url):
    nd = next_data(http(url))
    if not nd:
        fail(url, "__NEXT_DATA__ 없음")
    for qr in nd["props"]["pageProps"]["dehydratedState"]["queries"]:
        if "getOpeningById" in str(qr.get("queryKey", "")):
            o = qr["state"]["data"]["data"]["openingsInfo"]
            c = o.get("careerInfo") or {}
            out(o.get("title"), "", strip_html(o.get("detail", "")), url, "greetinghr",
                deadline=str(o.get("dueDate") or ""),
                note=f"요구 연차 {c.get('from')}~{c.get('to')}")
            return
    fail(url, "getOpeningById 쿼리 없음")


def linkareer(url):
    # 페이지 데이터에 추천 합격 자소서와 커뮤니티 글이 함께 들어 있다. 이 공고의 글만 읽는다
    aid = re.search(r"/activity/(\d+)", url).group(1)
    nd = next_data(http(url)) or {}
    state = ((nd.get("props") or {}).get("pageProps") or {}).get("__APOLLO_STATE__") or {}
    act = state.get(f"Activity:{aid}")
    if not act:
        fail(url, "공고 데이터 없음 — 삭제됐거나 주소가 다름")
    raw = (state.get((act.get("detailText") or {}).get("__ref")) or {}).get("text") or ""
    # 주석을 빼고, 글자로 쓴 < 는 남기고, 태그 속성값 안의 > 에서 태그가 끝난 것으로 읽지 않게 바꾼다
    body = re.sub(r"<(?![a-zA-Z/])", "&lt;", re.sub(r"<!--.*?-->", "", raw, flags=re.S))
    text = strip_html(re.sub(r"""</?[a-zA-Z](?:"[^"]*"|'[^']*'|[^>"'])*>""", lambda m: m[0][:-1].replace(">", "&gt;") + ">", body))
    origin = act.get("applyDetail") or "없음"
    home = act.get("homepageURL") or "없음"
    status = act.get("status") or ""
    if status != "OPEN":
        status += " ⚠️ 모집 중이 아닐 수 있음 — 마감 여부 확인"
    close = act.get("recruitCloseAt")
    deadline = datetime.fromtimestamp(close / 1000, timezone(timedelta(hours=9))).strftime("%Y-%m-%d %H:%M") if close else ""
    places = [state.get(a.get("__ref")) or {} for a in act.get("addresses") or []]
    place = " / ".join(f"{p.get('address') or ''} {p.get('detailAddress') or ''}".strip() for p in places if p.get("address"))
    place = place or ", ".join(r.get("name") or "" for r in act.get("regions") or [])
    if not re.search(r"\w", text):  # 목록 기호나 보이지 않는 문자만 남은 것도 빈 글이다
        fail(url, f"상세요강이 이미지뿐이거나 비어 있음 — 회사 원문·지원: {origin} / 회사 홈페이지: {home} / {act.get('title')} — {act.get('organizationName')}, 근무지 {place or '적혀 있지 않음'}, 마감 {deadline or '적혀 있지 않음'}, 상태 {status}")
    out(act.get("title"), act.get("organizationName"), f"{text}\n\n근무지: {place or '적혀 있지 않음'}\n회사 원문·지원: {origin}\n회사 홈페이지: {home}", url, "linkareer", status,
        deadline,
        "상세요강에 이미지도 있음 — 아래 글자에 담당업무나 자격요건이 없으면 회사 원문을 읽고, 그래도 없으면 \"잠정\"을 붙이고 붙여넣기를 요청할 것"
        if "<img" in body.lower() else "")


def page_title(page):
    m = (re.search(r'<meta property="og:title" content="([^"]+)"', page)
         or re.search(r"<title[^>]*>(.*?)</title>", page, re.S))
    return html.unescape(m.group(1)).strip() if m else ""


def generic(url):
    page = http(url)
    nd = next_data(page)
    if nd:
        chunks = long_strings(nd)
        if chunks:
            out(page_title(page), "", "\n\n---\n\n".join(strip_html(c) for c in chunks[:8]),
                url, "next-data(generic)", note="구조 미상 — 긴 텍스트 필드만 추출")
            return
    body = strip_html(page)
    if len(body) < 300:
        fail(url, f"본문이 비어 있음({len(body)}자) — JS 렌더링 페이지로 추정")
    out(page_title(page), "", body, url, "html(generic)")


ROUTES = [
    (r"(?i:^https?://([\w-]+\.)*linkareer\.com)(?::\d+)?/activity/\d+", linkareer),
    (r"wanted\.co\.kr/wd/", wanted),
    (r"saramin\.co\.kr/.*rec_idx=", saramin),
    (r"jasoseol\.com/recruit/", jasoseol),
    (r"careers\.lg\.com/.*jobNoticeId=", lg),
    (r"greenhouse\.io/[^/]+/jobs/\d+|[?&]gh_jid=", greenhouse),
    (r"jobs\.ashbyhq\.com/", ashby),
    (r"career\.greetinghr\.com/", greeting),
]


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    url = sys.argv[1].strip()
    fn = next((f for pat, f in ROUTES if re.search(pat, url)), generic)
    try:
        fn(url)
    except (urllib.error.URLError, OSError, KeyError, AttributeError, IndexError,
            TypeError, ValueError, json.JSONDecodeError) as e:
        fail(url, f"{type(e).__name__}: {e}")


if __name__ == "__main__":
    main()
