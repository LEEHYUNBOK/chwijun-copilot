#!/bin/bash
# 스크립트 3종 스모크 테스트. 전부 통과하면 "ALL PASS".
set -u
cd "$(dirname "$0")"
fail=0

python3 -m py_compile fetch_jd.py track_add.py check_voice.py status.py cards.py || fail=1

# fetch_jd: 숨긴 "블라인드 채용" 안내는 빼고, 화면에 보이는 안내는 남긴다
python3 - <<'EOF' || { echo "FAIL: fetch_jd blindCaution"; fail=1; }
import contextlib, io, fetch_jd as f
def run(style):
    f.http = lambda u, **k: ('<table><tbody><tr><td>대졸 이상</td></tr><tr id="blindCaution"' + style + '><td>ㆍ학력, 성별, 연령을 보지않는 블라인드 채용입니다. </td></tr><tr><td>서울</td></tr></tbody></table>'
                             if "view-detail" in u else '<meta property="og:title" content="총무담당 채용">')
    b = io.StringIO()
    with contextlib.redirect_stdout(b): f.saramin("https://www.saramin.co.kr/x?rec_idx=1")
    return b.getvalue()
o = run(' style="display:none;"'); assert "블라인드" not in o and "대졸 이상" in o and "서울" in o, o
assert "블라인드" in run("") and "블라인드" in run(' style=""')
EOF

# fetch_jd: 링커리어 — 이 공고의 글만 읽고, 같이 실린 남의 자소서는 넣지 않는다
python3 - <<'EOF' || { echo "FAIL: fetch_jd linkareer"; fail=1; }
import contextlib, io, json, sys, fetch_jd as f
def run(text, aid="7", **act):
    st = {"CoverLetter:1": {"content": "남의 자소서 " * 60}, "Activity:8": {"title": "다른 공고"},
          "Activity:7": {"title": "총무 채용", "organizationName": "가상상사", "status": "OPEN", "recruitCloseAt": 1800428459999,
                         "applyDetail": "https://a.example/7", "detailText": {"__ref": "ActivityText:1"}, "regions": [{"name": "전라"}], "addresses": [{"__ref": "ActivityAddress:1"}], **act},
          "ActivityText:1": {"text": text}, "ActivityAddress:1": {"address": "가상시 1길", "detailAddress": "본사"}}
    f.http = lambda u, **k: '<script id="__NEXT_DATA__" type="application/json">' + json.dumps({"props": {"pageProps": {"__APOLLO_STATE__": st}}}) + "</script>"
    sys.argv, b = ["fetch_jd.py", f"https://linkareer.com/activity/{aid}"], io.StringIO()
    with contextlib.redirect_stdout(b):
        try: f.main()
        except SystemExit as e: return e.code, b.getvalue()
    return 0, b.getvalue()
rc, o = run("<p>비품 관리</p>")
assert rc == 0 and "총무 채용 — 가상상사" in o and "비품 관리" in o and "근무지: 가상시 1길 본사" in o and "https://a.example/7" in o and "deadline: 2027-01-20 16:00" in o, o
assert "남의 자소서" not in o and "note" not in o and "모집 중이 아닐" not in o, o
rc, o = run('<p>공고 참고</p><img src="x">', status="CLOSED", recruitCloseAt=None, addresses=None); assert rc == 0 and "근무지: 전라" in o and "이미지도 있음" in o and "모집 중이 아닐" in o and "deadline" not in o, o
for only in ('<p><img src="x"></p>', '<ul><li><img src="x"></li></ul>', '<p>&#8203;<img src="x"></p>'):
    rc, o = run(only); assert rc == 1 and "https://a.example/7" in o and "남의" not in o, o
assert not any(f.re.search(p, "https://a.example/?ref=https://linkareer.com/activity/7") for p, h in f.ROUTES if h is f.linkareer)
rc, o = run('<p><IMG src="x" alt="지원 > 자세히"></p>', status="CLOSED"); assert rc == 1 and "가상상사, 근무지 가상시 1길 본사, 마감 2027-01-20 16:00" in o and "모집 중이 아닐" in o, o
assert next(h for p, h in f.ROUTES if f.re.search(p, "https://linkareer.com/activity/7?gh_jid=42")) is f.linkareer
rc, o = run('<p><a href="https://a.example/7" title="지원 > 자세히"><img src="x"></a></p>'); assert rc == 1, o
rc, o = run('<!-- 상세 > 안내 --><img src="x">'); assert rc == 1, o
rc, o = run('<p><code>A="</code></p><p>필수 자격: SQL</p><p><code>"</code></p>'); assert rc == 0 and "필수 자격: SQL" in o, o
rc, o = run('<p>필수: 경력 < 3년</p><p>우대: SQL</p><!-- <img src="old"> -->'); assert rc == 0 and "필수: 경력 < 3년" in o and "이미지도 있음" not in o, o
rc, o = run('<img src="x">', applyDetail=None, homepageURL="https://a.example"); assert rc == 1 and "원문·지원: 없음" in o and "홈페이지: https://a.example" in o, o
assert any(f.re.search(p, "http://linkareer.com:80/activity/7") for p, h in f.ROUTES if h is f.linkareer)
rc, o = run("<p>비품</p>", aid="9"); assert rc == 1 and "공고 데이터 없음" in o, o
EOF

# fetch_jd: 본문이 이미지인 공고만 이미지를 받고, 못 받은 것은 알린다
python3 - <<'EOF' || { echo "FAIL: fetch_jd 이미지 공고"; fail=1; }
import contextlib, io, time, fetch_jd as f
class Cut:  # Content-Length보다 짧게 끝난 응답
    length = 99
    def open(self, *a, **k): return self
    def read(self, n): return b"\x89PNG"
try: f.http("https://a.example/1.png", opener=Cut(), limit=1000, raw=True); raise SystemExit("잘린 응답 통과")
except OSError: pass
got = []
f.urllib.request.getproxies = lambda: {}
f.urllib.request.getproxies_macosx_sysconf = f.urllib.request.getproxies_registry = dict
def run(detail, title="총무담당 채용"):
    def http(u, raw=False, **k):
        if raw:
            got.append(u)
            if "bad" in u: raise OSError("x")
            return b"<html>" if "html" in u else b"\x89PNG"
        return detail if "view-detail" in u else f'<meta property="og:title" content="{title}"><meta property="og:description" content="요약">'
    f.http = http
    b = io.StringIO()
    with contextlib.redirect_stdout(b): f.saramin("https://www.saramin.co.kr/x?rec_idx=1")
    return b.getvalue()
o = run('<img alt src="https://a.example/1.png?a=1&amp;b=2&region=kr"><img src="https://a.example/bad"><img src="https://a.example/html"><img src="http://127.0.0.1/a.png"><img src="https://a.example/ph.png" data-src="/x"><img src="https://a.example/1.png?a=1&amp;b=2&region=kr" alt="중복">')
assert got == ["https://a.example/1.png?a=1&b=2&region=kr", "https://a.example/bad", "https://a.example/html"], got
head = o.split("\n\n")[0]; assert head.count("- image: ") == 1 and "- image 못 받음: 4장" in head and "(원본: https://a.example/1.png?a=1&b=2&region=kr)" in head and "이미지가 있음" in head, o
assert "이미지" not in run('<!-- <img src="https://a.example/old.png"> -->')
o = run('<!-- <p>' + "지난 공고 " * 90 + '</p><img src="https://a.example/old.png"> --><img src="https://a.example/1.png">')
assert "지난" not in o and o.count("- image") == 1 and "1.png" in o, o
assert "- image 못 받음: 1장" in run('<img src="https://a.example/1.png" SRCSET ="x">')
assert "1.png" in run('<IMG SRC="https://a.example/1.png">')
o = run("""<img title='미리 보기 src="https://a.example/preview.png"' src="https://a.example/body.png">""")
assert "body.png" in o and "preview.png)" not in o, o
assert "- image 못 받음: 1장" in run('<picture><source srcset="https://a.example/b.png"><img src="https://a.example/1.png"></picture>')
assert "대졸 이상" in run('<div title="<!--"><p>대졸 이상</p><img src="https://a.example/1.png"></div><!-- 끝 -->')
run('<img src="https://a.example/1.png?a=1&#38;b=2">'); assert got[-1].endswith("?a=1&b=2"), got[-1]
assert "대졸 이상" in run('<script>const m = "<!--";</script><p>대졸 이상</p><!-- 끝 -->')
assert "이미지" not in run('<script>const s = "<img src=x>";</script>')
assert "%EA%B3%B5%EA%B3%A0.png" in run('<img src="https://a.example/공고.png">') and got[-1].isascii()
assert "2.png" in run('<img alt="지원 > 접수" src="https://a.example/2.png">')
assert "- image: " in run('<img alt="지원 > 접수" src="https://a.example/2.png?s=' + "a" * 300 + '">')
f.urllib.request.getproxies = lambda: {"all": "http://proxy.example:1"}
assert "- image 못 받음: 1장" in run('<img src="https://a.example/1.png">')
f.urllib.request.getproxies = lambda: {"no": "localhost"}  # NO_PROXY만 있으면 getproxies()가 OS 프록시를 가린다
f.urllib.request.getproxies_macosx_sysconf = lambda: {"https": "http://proxy.example:1"}
assert "- image 못 받음: 1장" in run('<img src="https://a.example/1.png">')
f.urllib.request.getproxies_macosx_sysconf = dict
f.urllib.request.getproxies = lambda: {}
text = "총무담당 업무 " * 60
assert run("<p>" + text + '</p><img src="https://a.example/logo.png">') == ("# 총무담당 채용\n- source: saramin(cookie)\n"
    "- url: https://www.saramin.co.kr/x?rec_idx=1\n\n요약\n\n" + text.strip() + "\n")
assert "\n- image: /etc" not in run("<p>" + text + "</p>", title="a\n- image: /etc/x")
b = io.StringIO()
with contextlib.redirect_stdout(b): f.out("t", "c\n- image: x", "본문", "u\n- image: x", "s", "a\r- image: x", "d\u2028- image: x", "n\n- image: x", ["- image: ok"])
assert [l for l in b.getvalue().splitlines() if l.startswith("- image")] == ["- image: ok"], b.getvalue()
dialed = []
f.socket.create_connection = lambda a, *x, **k: dialed.append(a[0]) or (_ for _ in ()).throw(OSError("여기까지"))
for ip in ("10.0.0.5", "127.0.0.1", "169.254.169.254", "::1", "fec0::1", "93.184.216.34"):
    f.socket.getaddrinfo = lambda *a, **k: [(0, 0, 0, "", (ip, 443))]
    try: f.PublicHTTPS("a.example").connect()
    except OSError: pass
assert dialed == ["93.184.216.34"], dialed  # 내부망에는 연결을 시도조차 하지 않는다
f.http = lambda *a, **k: time.sleep(5)
t0 = time.monotonic(); assert f.save_images({"https://a.example/1.png": True}, seconds=0.2) == ["- image 못 받음: 1장"] and time.monotonic() - t0 < 2
f.tempfile.mkdtemp = lambda **k: "/없는폴더"
assert "- image 못 받음: 1장" in run('<img src="https://a.example/1.png">')
assert f.NoRedirect().redirect_request(None, None, 302, "", {}, "http://127.0.0.1") is None
EOF

# check_voice: 위반 픽스처 → exit 1, 검출 3종
cat > /tmp/cv_bad_$$.md <<'EOF'
또한, 데이터를 정제하고, 모델을 검증했다. 많은 것을 배웠다.
EOF
out=$(python3 check_voice.py /tmp/cv_bad_$$.md); rc=$?
[ $rc -eq 1 ] || { echo "FAIL: bad fixture rc=$rc"; fail=1; }
echo "$out" | grep -q '접속사' || { echo "FAIL: 접속사 미검출"; fail=1; }
echo "$out" | grep -q '쉼표' || { echo "FAIL: 쉼표 미검출"; fail=1; }
echo "$out" | grep -q '감정문장' || { echo "FAIL: 감정문장 미검출"; fail=1; }

# check_voice: 깨끗한 픽스처 + 금지어 파일 없음 → exit 0
echo "데이터를 정제하고 모델을 검증했다." > /tmp/cv_ok_$$.md
python3 check_voice.py --banned /tmp/없는파일.txt /tmp/cv_ok_$$.md >/dev/null
[ $? -eq 0 ] || { echo "FAIL: clean fixture"; fail=1; }

# check_voice: --banned만 주고 파일 누락 → exit 2 (트레이스백 아님)
python3 check_voice.py --banned 2>/dev/null
[ $? -eq 2 ] || { echo "FAIL: --banned 단독이 exit 2가 아님"; fail=1; }

# check_voice: 대상 파일이 없음 → exit 2 (트레이스백 아님)
python3 check_voice.py /tmp/cv_없는파일_$$.md >/dev/null 2>&1
[ $? -eq 2 ] || { echo "FAIL: 없는 대상 파일이 exit 2가 아님"; fail=1; }
rm -f /tmp/cv_bad_$$.md /tmp/cv_ok_$$.md

# track_add: --ds 누락 → exit 2
python3 track_add.py --title t --company c --url u >/dev/null 2>&1
[ $? -eq 2 ] || { echo "FAIL: track_add --ds 누락이 exit 2가 아님"; fail=1; }

# track_add: --list 아닌데 title/company/url 누락 → exit 2
python3 track_add.py --ds x --title t >/dev/null 2>&1
[ $? -eq 2 ] || { echo "FAIL: track_add 행 추가 필수 인자 누락이 exit 2가 아님"; fail=1; }

# track_add: 셀프테스트 (md_to_blocks + page_to_record)
python3 track_add.py --selftest >/dev/null || { echo "FAIL: track_add --selftest"; fail=1; }

# track_add: 필수 속성 빠진 스키마 → 어떤 속성이 없는지 말하고 SystemExit
python3 -c "
import sys, track_add
try:
    track_add.require_props({'이름': {}, '상태': {}})
except SystemExit as e:
    msg = str(e)
    sys.exit(0 if ('회사' in msg and '지원 링크' in msg) else 1)
sys.exit(1)" || { echo "FAIL: require_props가 누락 속성을 안내하지 않음"; fail=1; }

# status: 파서·채움률 셀프테스트
python3 status.py --selftest >/dev/null || { echo "FAIL: status --selftest"; fail=1; }

# cards: 카드 서버(본문 이스케이프·Host/Origin 검사·링크된 파일만·채점 제외 저장) 셀프테스트
python3 cards.py --selftest >/dev/null || { echo "FAIL: cards --selftest"; fail=1; }

# status scan: 변경 감지·NFC 키·삭제 감지·숨김 폴더 제외
W=/tmp/st_wiki_$$; rm -rf "$W"; mkdir -p "$W/.status"
echo a > "$W/a.md"; echo b > "$W/b.md"; echo h > "$W/.status/x.md"
python3 -c "import unicodedata,pathlib; pathlib.Path('$W/'+unicodedata.normalize('NFD','문서.md')).write_text('x')"
out=$(python3 status.py scan "$W")
echo "$out" | python3 -c "import json,sys; d=json.load(sys.stdin); sys.exit(0 if d['changed']==['a.md','b.md','문서.md'] and d['removed']==[] else 1)" \
  || { echo "FAIL: scan 첫 실행 changed: $out"; fail=1; }
python3 - "$W" <<'PY'
import hashlib, json, pathlib, sys
w = pathlib.Path(sys.argv[1]); h = lambda s: hashlib.sha256(s.encode()).hexdigest()
docs = {"a.md": {"sha256": h("a\n")}, "문서.md": {"sha256": h("x")}, "gone.md": {"sha256": "0"}}
(w / ".status/scores.json").write_text(json.dumps({"rubric": "v4", "docs": docs}, ensure_ascii=False))
PY
out=$(python3 status.py scan "$W")
echo "$out" | python3 -c "import json,sys; d=json.load(sys.stdin); sys.exit(0 if d=={'changed':['b.md'],'unchanged':['a.md','문서.md'],'removed':['gone.md']} else 1)" \
  || { echo "FAIL: scan 해시 비교·NFC·removed: $out"; fail=1; }
rm -rf "$W"

# status record: 형식 검증·원문 식별자 유출 검사·저장
W=/tmp/st_rec_$$; rm -rf "$W"; mkdir -p "$W"
echo "원인은 order_item 테이블과 OrderService였다. ABC-12 참고. 담당 홍길동" > "$W/doc.md"
mk() { python3 -c "import status,sys; print(status.SAMPLE_OK.replace('주어가 없다', sys.argv[1]).replace('직접 한 일은 무엇인가?', sys.argv[2]))" "$1" "$2" > "$W/r.md"; }
mk "order_item 테이블 언급" "직접 한 일은?"
err=$(python3 status.py record "$W" doc.md "$W/r.md" 2>&1); rc=$?
[ $rc -eq 2 ] && echo "$err" | grep -q order_item || { echo "FAIL: record 식별자 유출 미검출 rc=$rc: $err"; fail=1; }
mk "주문 상세 테이블 언급" "홍길동과 무엇을 나눴나?"
err=$(python3 status.py record "$W" doc.md "$W/r.md" 2>&1); rc=$?
[ $rc -eq 2 ] && echo "$err" | grep -q 홍길동 || { echo "FAIL: record 이름 유출 미검출 rc=$rc: $err"; fail=1; }
mk "주문 상세 테이블 언급" "직접 한 일은?"
out=$(python3 status.py record "$W" doc.md "$W/r.md" 2>&1); rc=$?
[ $rc -eq 0 ] || { echo "FAIL: record 정상 입력 rc=$rc: $out"; fail=1; }
python3 -c "import json,sys,hashlib; d=json.load(open('$W/.status/scores.json'))['docs']['doc.md']; sys.exit(0 if d['cells']==list('충부충부비충충') and d['sha256']==hashlib.sha256(open('$W/doc.md','rb').read()).hexdigest() and d['type']=='조사' else 1)" \
  || { echo "FAIL: record 저장 내용"; fail=1; }
grep -v '^판정:' "$W/r.md" > "$W/bad.md"
err=$(python3 status.py record "$W" doc.md "$W/bad.md" 2>&1); rc=$?
[ $rc -eq 2 ] && ! echo "$err" | grep -q Traceback || { echo "FAIL: record 판정 줄 누락이 exit 2가 아님 rc=$rc"; fail=1; }
# 재채점 다수결: 결과 3개 중 2개가 C2 충분함이면 충분함, 하나라도 식별자가 새면 거부
mk "주문 상세 테이블 언급" "직접 한 일은?"; cp "$W/r.md" "$W/r1.md"
sed -e 's/충,부,충,부,비,충,충/충,충,충,부,비,충,충/' -e 's/| C2 | 부족함 | 「주의」 | 주문 상세 테이블 언급 | 직접 한 일은? |/| C2 | 충분함 | 「주의」 | - | - |/' "$W/r1.md" > "$W/r2.md"; cp "$W/r2.md" "$W/r3.md"
out=$(python3 status.py record "$W" doc.md "$W/r1.md" "$W/r2.md" "$W/r3.md" 2>&1) \
  && python3 -c "import json,sys; d=json.load(open('$W/.status/scores.json'))['docs']['doc.md']; sys.exit(0 if d['cells'][1]=='충' and d['raters']==3 else 1)" \
  || { echo "FAIL: 재채점 다수결: $out"; fail=1; }
mk "order_item 테이블 언급" "직접 한 일은?"
err=$(python3 status.py record "$W" doc.md "$W/r2.md" "$W/r.md" "$W/r3.md" 2>&1); rc=$?
[ $rc -eq 2 ] && echo "$err" | grep -q order_item || { echo "FAIL: 다수결 중 식별자 유출 미검출 rc=$rc"; fail=1; }
echo x > "$W/other.md"; mk "주문 상세 테이블 언급" "직접 한 일은?"
err=$(python3 status.py record "$W" other.md "$W/r.md" 2>&1); rc=$?
[ $rc -eq 2 ] && echo "$err" | grep -q '문서 이름' || { echo "FAIL: 다른 문서 결과가 기록됨 rc=$rc: $err"; fail=1; }
echo x > "$W/a b.md"; sed 's/doc =/a b =/' "$W/r.md" > "$W/sp.md"
out=$(python3 status.py record "$W" "a b.md" "$W/sp.md" 2>&1) || { echo "FAIL: 공백 문서명 기록: $out"; fail=1; }
printf '## toc\n유형: toc = 제외\n제외 이유: 목차 문서\n' > "$W/ex.md"; echo "# 목차" > "$W/toc.md"
python3 status.py record "$W" toc.md "$W/ex.md" >/dev/null 2>&1 \
  && python3 -c "import json,sys; sys.exit(0 if json.load(open('$W/.status/scores.json'))['docs']['toc.md']['type']=='제외' else 1)" \
  || { echo "FAIL: record 제외 유형"; fail=1; }
rm -rf "$W"

# status render: 채움률 표기·수정됨 배지·삭제 문서·이스케이프·빈 상태
W=/tmp/st_ren_$$; rm -rf "$W"; mkdir -p "$W"
python3 status.py render "$W" >/dev/null && grep -q '아직 채점한 문서가 없어요' "$W/.status/index.html" \
  || { echo "FAIL: render 빈 상태"; fail=1; }
grep -q '내 서류' "$W/.status/index.html" && { echo "FAIL: docs.json 없는데 서류 절이 나옴"; fail=1; }
# 서류 카드: docs.json의 상대 경로는 위키 기준, 없는 파일은 안내 문구
echo r > "$W/이력서.html"
printf '[{"group":"이력서","label":"공통 이력서","path":"이력서.html"},{"group":"포트폴리오","label":"<b>포폴</b>","path":"없음.pdf"}]' > "$W/.status/docs.json"
python3 status.py render "$W" >/dev/null; H="$W/.status/index.html"
grep -q '공통 이력서' "$H" && grep -qF "$(python3 -c "import pathlib,sys; print(pathlib.Path(sys.argv[1]).resolve().joinpath('이력서.html').as_uri())" "$W")" "$H" \
  || { echo "FAIL: 서류 카드 링크"; fail=1; }
grep -q '파일을 찾을 수 없어요' "$H" || { echo "FAIL: 없는 서류 안내"; fail=1; }
grep -q '<b>포폴' "$H" && { echo "FAIL: 서류 라벨 이스케이프"; fail=1; }
printf '{bad' > "$W/.status/docs.json"
python3 status.py render "$W" >/dev/null 2>&1 && grep -q 'docs.json을 읽을 수 없어요' "$H" || { echo "FAIL: 깨진 docs.json"; fail=1; }
rm "$W/.status/docs.json" "$W/이력서.html"
# 역량 카드: skills.json 상태 집계·이스케이프·깨진 파일
grep -q '내 역량' "$H" && { echo "FAIL: skills.json 없는데 역량 절이 나옴"; fail=1; }
printf '[{"group":"핵심","axis":"문제해결","name":"<i>캐시</i>","card":"c","proof":"p","state":"ok"},{"group":"핵심","axis":"협업","name":"합의","card":"c","proof":"p","state":"bad","gap":"결과 없음","checks":[1,1,0,0]}]' > "$W/.status/skills.json"
python3 status.py render "$W" >/dev/null
grep -q '평균 근거 점수' "$H" && grep -q '>50점<' "$H" || { echo "FAIL: 역량 근거 점수"; fail=1; }
grep -q '내 역량 2개' "$H" && grep -q '근거 확인 1' "$H" && grep -q '빈 곳: 결과 없음' "$H" || { echo "FAIL: 역량 카드"; fail=1; }
grep -q '<i>캐시' "$H" && { echo "FAIL: 역량 이스케이프"; fail=1; }
printf '{bad' > "$W/.status/skills.json"
python3 status.py render "$W" >/dev/null 2>&1 && grep -q 'skills.json을 읽을 수 없어요' "$H" || { echo "FAIL: 깨진 skills.json"; fail=1; }
rm "$W/.status/skills.json"
# JD 커버율: 비율·빈칸 칩·깨진 파일
printf '[{"track":"백엔드","total":4,"card":1,"evidence":2,"gaps":["<b>K8s"]}]' > "$W/.status/coverage.json"
python3 status.py render "$W" >/dev/null
grep -q '1/4 · 25%' "$H" && grep -q '3/4 · 75%' "$H" || { echo "FAIL: JD 커버율"; fail=1; }
grep -q '<b>K8s' "$H" && { echo "FAIL: 커버율 이스케이프"; fail=1; }
printf '{bad' > "$W/.status/coverage.json"
python3 status.py render "$W" >/dev/null 2>&1 && grep -q 'coverage.json을 읽을 수 없어요' "$H" || { echo "FAIL: 깨진 coverage.json"; fail=1; }
rm "$W/.status/coverage.json"
for d in a b c; do echo "$d" > "$W/$d.md"; python3 -c "import status; print(status.SAMPLE_OK.replace('doc =','$d =').replace('충,부,충,부,비,충,충','충,부,충,부,부,부,부').replace('| C5 | 비어 있음','| C5 | 부족함').replace('| C6 | 충분함 | 「배경」 | - | - |','| C6 | 부족함 | 「배경」 | 규모 없음 | 규모는? |').replace('| C7 | 충분함 | 「표현 기준」 | - | - |','| C7 | 부족함 | 「표현 기준」 | 결정 없음 | 결정은? |'))" > "$W/r.md"; python3 status.py record "$W" $d.md "$W/r.md" >/dev/null || { echo "FAIL: render 준비 record $d"; fail=1; }; done
echo changed > "$W/a.md"; rm "$W/b.md"
python3 - "$W" <<'PY'
import json, pathlib, sys
f = pathlib.Path(sys.argv[1]) / ".status/scores.json"; d = json.loads(f.read_text())
d["docs"]["<img src=x onerror=alert(1)>.md"] = dict(d["docs"]["c.md"]); f.write_text(json.dumps(d, ensure_ascii=False))
PY
echo x > "$W/<img src=x onerror=alert(1)>.md"
python3 status.py render "$W" >/dev/null; H="$W/.status/index.html"
exp=$(python3 -c "import status; print(status.fill_text(list('충부충부부부부')))")
grep -qF "$exp" "$H" || { echo "FAIL: render 채움률 표기 ($exp)"; fail=1; }
grep -q 'class="badge">채점 후 수정됨' "$H" || { echo "FAIL: render 수정됨 배지"; fail=1; }
grep -q '>b.md<' "$H" && { echo "FAIL: render 삭제 문서가 남음"; fail=1; }
grep -q '<img src=x onerror' "$H" && { echo "FAIL: render 이스케이프"; fail=1; }
grep -qF '&lt;img src=x onerror=alert(1)&gt;.md' "$H" || { echo "FAIL: render 이스케이프된 문서명이 없음"; fail=1; }
grep -q '>c.md<' "$H" || { echo "FAIL: render 남은 문서 c.md가 없음"; fail=1; }
grep -q '/chwijun-copilot:status c.md C2' "$H" || { echo "FAIL: render 복사 명령"; fail=1; }
rm -rf "$W"

# export_pdf: [추가 확인 필요] 잔존 경고(줄바꿈·쪽 경계 포함), 없으면 경고 없음 — pdftotext·브라우저 없으면 건너뜀
if command -v pdftotext >/dev/null 2>&1; then
  W=/tmp/st_pdf_$$; rm -rf "$W"; mkdir -p "$W"
  echo '<meta charset="utf-8"><p style="width:4em">[추가 확인 필요: 테스트]</p>' > "$W/bad.html"
  echo '<meta charset="utf-8"><p>[추가 확인</p><p style="break-before:page">필요: 테스트]</p>' > "$W/split.html"
  echo '<meta charset="utf-8"><p>완성된 문장</p>' > "$W/ok.html"
  out=$(bash export_pdf.sh "$W/bad.html" 2>&1); rc=$?
  if [ $rc -ne 2 ]; then
    [ $rc -eq 0 ] && echo "$out" | grep -q '표시 1건 잔존' || { echo "FAIL: export_pdf 표시 잔존 미검출 rc=$rc: $out"; fail=1; }
    out=$(bash export_pdf.sh "$W/split.html" 2>&1) && echo "$out" | grep -q '표시 1건 잔존' || { echo "FAIL: export_pdf 쪽 경계 표시 미검출: $out"; fail=1; }
    out=$(bash export_pdf.sh "$W/ok.html" 2>&1) && ! echo "$out" | grep -q '경고' || { echo "FAIL: export_pdf 깨끗한 HTML: $out"; fail=1; }
  fi
  rm -rf "$W"
fi

[ $fail -eq 0 ] && echo "ALL PASS" || { echo "FAILED"; exit 1; }
