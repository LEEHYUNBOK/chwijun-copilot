<div align="center">

<img src="assets/banner.svg" alt="취준 코파일럿 — 한국 취업시장용 구직 코파일럿" width="100%"/>

**언어:** 한국어 | [English](docs/en/README.md)

[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Claude Code](https://img.shields.io/badge/Claude%20Code-plugin-d97757?logo=anthropic&logoColor=white)](https://code.claude.com/docs/en/plugins/create)
![Python](https://img.shields.io/badge/-Python%203%20(stdlib%20only)-3776AB?logo=python&logoColor=white)
![Skills](https://img.shields.io/badge/skills-6-brightgreen)
![Market](https://img.shields.io/badge/market-%ED%95%9C%EA%B5%AD%20%EC%B7%A8%EC%97%85%EC%8B%9C%EC%9E%A5-success)

</div>

**한국 취업시장용 구직 코파일럿. 경력 위키 온보딩부터 공고 적합도 분석, 관심회사 스캔, 이력서·자소서 규칙, 지원 트래킹까지 플러그인 설치 한 번으로.**

> **스킬 8종** · **공고 소스 11종** · **E2E 검증 11/11 통과** · **Python 외부 의존성 0** · **설정 파일 1개**

실제 구직 기간에 수십 개 회사에 지원하며 매일 쓰던 개인 스킬 묶음을 남도 쓸 수 있게 일반화했다. 공고를 그럴듯하게 칭찬해주는 도구가 아니다 — 프로필에 없는 경험은 지어내지 않는다. 갭은 갭이라고 말하고 부적합이면 지원하지 말라고 한다. 목적은 지원 실패를 줄이는 것이다.

> 🧭 **처음이거나 개발을 모른다면 → [완전 따라하기 (비전공자용)](docs/완전-따라하기.md)** — 아무것도 설치 안 된 상태에서 공고 판정·내 위키 만들기까지, 화면에 뜨는 것과 입력할 것을 순서대로.

---

## 빠른 시작

```bash
# 1. 마켓플레이스 추가 + 설치
/plugin marketplace add LEEHYUNBOK/chwijun-copilot
/plugin install chwijun-copilot

# 2. 온보딩 (1회, 필수)
/chwijun-copilot:wiki-bootstrap
```

온보딩은 직군(개발·기획/PM·디자인·마케팅)을 먼저 묻는다. 직군에 맞는 질문으로 경력 위키 — 프로필·대표 작업 문서·지원현황 트래커 — 를 만들고 나면 자연어로 쓰면 된다.

```
이 공고 봐줘 https://...     → 적합도 분석 + 트래커 등록
새 공고 스캔해줘              → watchlist 회사 일괄 스캔
자소서 문항 좀 다듬어줘       → 작성 규칙 로드
답 없는 데 있나 봐줘          → 팔로업 점검
계속 떨어지는데 왜지          → 탈락 패턴 분석
```

로컬 테스트는 `claude --plugin-dir /path/to/chwijun-copilot`.

📖 **설치부터 지원 후 관리까지, 실제 화면과 함께 보는 사용설명서** — [CLI판 (Claude Code)](docs/사용설명서-cli.md) · [웹 챗봇판 (ChatGPT·Gemini·Claude.ai)](docs/사용설명서-웹.md) · [내 위키 만들기](docs/위키-만들기.md) · [워크플로우](docs/워크플로우-가이드.md) · [프롬프트 서식](docs/프롬프트-가이드.md). 스크린샷은 전부 실제 실행 출력이다.

---

## 동작 방식

모든 스킬은 온보딩이 만든 **경력 위키 하나만** 정본으로 읽는다. 이력서를 매번 다시 파싱하지 않고, 모든 판정은 본인이 승인한 프로필로 소급된다.

```mermaid
flowchart LR
    O["/job-init 온보딩<br/>(직군별 인터뷰)"] --> W[("경력 위키<br/>프로필 · 문서 · 지원현황")]
    W --> F["job-fit<br/>적합도 0~100, 갭 명시"]
    W --> S["job-scan<br/>watchlist 일괄 스캔"]
    W --> R["resume-writing<br/>작성 규칙 + 문체 검사"]
    F --> T["트래커<br/>로컬 파일 / Notion DB"]
    S --> T
    T --> U["apply-followup<br/>14일 / 7일 케이던스"]
    T --> P["apply-patterns<br/>퍼널 분석"]
```

프로필에는 「공백」 절이 필수다 — 없는 경험을 숨기지 않아야 적합도 판정이 작동한다. 과장된 프로필은 서류 통과율이 아니라 면접 탈락률을 올린다.

## 정직함이 설계다 — 실제 출력

E2E 검증에서 나온 실제 출력이다. 서비스기획자 테스트 프로필에 보안 엔지니어 공고(당근, Greenhouse API)를 넣었을 때:

```
## 적합도 하 · 5/100 · 현재는 부적합 · ⚠️ 직군 불일치 (기획 → 보안 엔지니어링)

### 결정적 갭
- 직군: 공고는 보안 엔지니어(Detection & Response), 프로필은 서비스기획. 직무 자체가 다름
- 연차: 침해사고·보안 이벤트 대응 실무 3년+ 요구 → 보안 실무 경력 0년
- 기술: SIEM/SOAR, 탐지 룰·자동화 — 전부 미보유

### 지원 전략
- 지원하지 않는 것을 권장
```

5/100에 "지원하지 말라" — 지어낸 스킬 없이 요구사항은 실제 공고 원문과 대조됐다. 이게 계약이다: **창작 금지**(못 가져온 요구사항은 만들지 않는다) + **아부 금지**(강점보다 갭을 먼저 쓴다).

---

## 무엇이 들어있나

각 스킬의 상세 — 언제 발동하고 무엇을 묻고 무엇을 내놓는지 — 는 **역할 끝의 사용법 링크**(실제 화면 포함)와 **스킬명 링크**(규칙 원문 SKILL.md)로 들어간다.

| 구성요소 | 역할 |
|---|---|
| [`agents/chwijun-copilot`](agents/chwijun-copilot.md) | 요청을 맞는 스킬로 라우팅하는 진입점 — 스킬 이름을 외울 필요 없다 · [사용법](docs/사용설명서-cli.md#2-첫-대화--뭘-할-수-있나) |
| [`skills/wiki-bootstrap`](skills/wiki-bootstrap/SKILL.md) | 온보딩. 직군 파악 → 인터뷰 → 경력 위키 스캐폴딩 → 설정 저장 · [사용법](docs/사용설명서-cli.md#3-온보딩--경력-위키-만들기) |
| [`skills/job-fit`](skills/job-fit/SKILL.md) | 공고 URL 하나의 적합도 분석(0~100점, 갭 명시) + 트래커 기록 · [사용법](docs/사용설명서-cli.md#4-공고-적합도-분석-job-fit) |
| [`skills/job-scan`](skills/job-scan/SKILL.md) | watchlist ATS·채용 사이트 일괄 스캔, 중복 제거, 회당 15건 상한 · [사용법](docs/사용설명서-cli.md#5-관심-회사-일괄-스캔-job-scan) |
| [`skills/resume-writing`](skills/resume-writing/SKILL.md) | 이력서·경력기술서·자소서 작성 규칙 + AI 문체 제거 + 문체 기계검사 · [사용법](docs/사용설명서-cli.md#6-이력서자소서-resume-writing) |
| [`skills/apply-followup`](skills/apply-followup/SKILL.md) | 지원 후 무응답 점검 — 한국 관행 케이던스(서류 14일, 전형 사이 7일, 문의는 회사당 1회) · [사용법](docs/사용설명서-cli.md#7-지원-후-팔로업-apply-followup) |
| [`skills/apply-patterns`](skills/apply-patterns/SKILL.md) | 지원 퍼널·탈락 패턴 분석 — 표본 5건 미만이면 패턴 명명을 멈춘다 · [사용법](docs/사용설명서-cli.md#8-탈락-패턴-분석-apply-patterns) |
| [`skills/essay-court`](skills/essay-court/SKILL.md) | 자소서 재판 — 작성 맥락 없는 검사 4명(AI 티·흐름·JD 적합·비문)이 기소, 위키 근거로 변호, 판사가 허위·유죄·기각 판결. "고칠 게 없을 때까지 돌려줘"라고 하면 확실한 지적만 고치고 재심(최대 3라운드) |
| [`skills/status`](skills/status/SKILL.md) | 위키 채움 상태 — 문서마다 7칸(문제·내가 한 일·해결 방식·측정 정의·결과 KPI·왜 대단한가·데이터 문해력)을 판정해 HTML 대시보드로, 부족한 칸은 질문 하나씩으로 채움 · [기준 검증 기록](docs/status-dashboard/) |
| [`scripts/`](scripts/) | fetch_jd.py(ATS별 수집기) · track_add.py(Notion 트래커) · check_voice.py(문체 검사) · status.py(채움 상태 기록·채움률 계산·대시보드 생성) · cards.py(위키 카드 화면·채점 제외) |
| [`templates/`](templates/) | 프로필·위키 문서·지원현황 트래커·watchlist 양식 |

## 한국 시장 함정 지식 내장

범용 구직 도구가 모르는 것들이 스킬 본문에 박혀 있다 — 전부 실제 구직에서 한 번씩 당하고 배운 것이다.

- **원티드 유령공고** — 목록에 보여도 `status`가 close면 등록하지 않는다
- **사람인 상세는 쿠키 필수** — 쿠키 없이 호출하면 조용히 다른 공고 본문이 온다. fetch_jd.py가 절차를 내장
- **사람인은 발췌본** — 자체 ATS가 있는 회사는 그쪽이 정본이다
- **공고 소스 11종** — 원티드 · 사람인 · 자소설닷컴 · LG Careers · Greenhouse · Ashby · greetinghr(호스팅/임베드) · 잡코리아 · 인크루트 · 캐치 · 일반 Next.js/HTML
- **팔로업은 회사당 1회** — 한국 관행상 2회는 역효과

## 설정 파일

온보딩이 `~/.claude/chwijun-copilot.json`을 만든다.

```json
{ "wiki_path": "<경력위키 절대경로>", "tracker": "local", "notion_ds_id": "" }
```

- `tracker: "local"`(기본) — 지원 기록은 위키의 지원현황.md에 쌓인다. 추가 설정 없음
- `tracker: "notion"` — `notion_ds_id` + `NOTION_TOKEN` 설정 시 Notion DB에 행 추가

## 데이터

프로필·위키·지원 기록 전부 본인 머신의 위키 폴더에만 남는다. 외부 전송은 Notion 트래커를 직접 켰을 때의 Notion API 호출이 전부다.

## 로드맵

- [ ] 깨끗한 머신에서 자연어 라우팅 검증
- [x] `track_add.py --list` — Notion 트래커 읽기(중복 제거·전수 조회)
- [ ] 풀 퍼널 스킬 — interview-practice · offer-comparison · salary-negotiation

## 변경 이력

### 2026-11-15

- **위키 채움 상태 대시보드** (`/chwijun-copilot:status`, #14) — 채점 기준 v4(문서 유형별 읽는 법 포함, 블라인드 재테스트 4회·Codex 감사 6회로 다듬음 — `docs/status-dashboard/`). LLM은 칸별 판정만 내고 채움률은 `scripts/status.py`가 계산한다. 바뀐 문서만 다시 채점하고, 원문 식별자가 채점 출력에 새면 기록을 거부한다. 결과는 `<wiki_path>/.status/index.html`

### 2026-11-04 ~ 11-05

- **wiki-bootstrap 확장** (`5a8312d`) — `templates/입력양식.md` 신설(문답 대신 한 번에 채우는 선택지, 빈칸만 인터뷰로 보완), 영역별 채움 상태표(단일 퍼센트 대신 "비어 있으면 생기는 일"을 영역마다 명시, 「공백」 절만 필수), 데이터 연결 안내(Notion 트래커·GitHub 커밋에서 소재 후보 발굴 — 커밋 수는 성과가 아니라 작업량·기존 노트 MCP·사내 시스템 대외비 주의)
- **자소서 라우팅에 페인포인트 도달 경로** (`dfd5c71`) — 공고 원문·URL이 자소서 요청과 같이 오면 jd-tailoring 1단계 공고 해부 → 1-1 페인포인트 도출을 먼저 수행하고, 그 표를 소재 리더보드의 입력으로 쓴다
- **독자 판정 규칙** (`2ed7484`) — jd-tailoring 1단계에 "읽는 사람을 판정한다": 공채·인사팀 접수면 비전공 인사담당자 1차(용어를 공고 문구로 풀고 답은 서류 상단), 팀 명의 수시면 실무자 직독(기술 디테일 허용), 판정 불가면 두 독자 모두 통과하게

### 2026-10-23 ~ 11-04

- **자소서 기본 동작 = 소재 추천 모드** (`2679ab0`) — AI가 본문 초안을 쓰지 않는다. 기본 출력은 ① 문항 분해·키워드 ② 소재 리더보드(경험별 적합도 %: KPI 연관·수치 보유·문항 의도·소재 중복) ③ 불릿 구조 뼈대. 완성 문장은 "초안 써줘"라고 명시했을 때만 — AI 티 문제를 문체 교정이 아니라 역할 분리로 해소
- **jd-tailoring에 1-1 페인포인트 도출** (`9850d91`) — 주요 업무+자격 요건+팀 소개를 합쳐 "이 팀이 지금 풀고 싶은 문제" 3~5개를 공고 문구 인용 표로 도출. 팀 정체성 단어(팀 소개에 반복되는 도메인 단어)가 1순위, 반영 위치는 서류 상단
- **지원동기 규칙 강화** (`f61df48` `40d8b57`) — 회사 서술은 한 문장(읽는 사람이 회사를 더 잘 안다), 첫 문장은 이름 자기소개가 아니라 "지금 하는 일"
- **question-types.md 4장 완성** (`52bb27b` `6a30306` `a61b25c`) — 향후 계획·입사 후 포부: 유연한 방향성(끝그림 한 줄 + 단기 로드맵 한 줄), 단계식 제시(역량 경계 긋기), 포부의 주어는 기업 기여. 파일 분리 기준 명문화(유형 6개 또는 장 50줄 초과 시 questions/ 분리)
- **랜딩페이지** (`c380a51`) — https://leehyunbok.github.io/chwijun-copilot/ : 설치→온보딩→공고 분석→서류→자소서 재판→기록 흐름도와 스킬 7종 설계
- **scripts/sync_lite.sh** (`76a7932`) — 라이트판 동기화(정본 복사+zip 재빌드+개인 흔적 검사)를 한 명령으로
- **수치 부풀리기 경계선 3행 추가** (`95f6220`) — 계정≠명, 범위는 범위 그대로, 정적 검증과 운영 반영 구분. 공고가 서류 형식을 지정하면 템플릿보다 우선

### 2026-10-22 ~ 10-23

- **essay-court 스킬 신설** (`1e25c27`) — 자소서 재판: 작성 맥락 없는 검사 4명(AI 티·흐름·JD 적합·한국어 비문)이 기소, 경력 위키 근거로 변호, 판사가 허위·유죄·기각 판결. 판결문만 내고 자소서는 고치지 않는다. 결함 픽스처 실측으로 단일 패스 검증이 놓치는 역량 모순·허위 서술 적발을 확인. 스킬 6종 → 7종
- **question-types.md 신설** (`0dd132f` `ddd0262` `49a189b` `855c507`) — 문항 유형별 작성 구조: 성장과정 3구조(직무 일관성형·전환점형·가치관형), 성격의 장단점(자기 객관화·변형 문항 4종·극복 사례 있는 단점 하나), 지원동기 템플릿 2종(직무 선행형·회사 선행형)·직무선택 이유
- **cover-letter.md 보강** (`ce2ce8b` `ab7f343` `c3bcc8f`) — 지원동기에 산업 겹(대기업 공채형 탑다운: 산업→회사→직무→기여), 경험 문항 3C→4P 분해(고객 니즈·상황·비교조사 → 결과물·핵심 액션·도구·설득), 선배경 후결론 흐름 = AI 판별 단서, 캐릭터 일관성(경험=역량 1:1, 문항마다 다른 연고 소환 금지), 비슷한 단어 쌍은 나눠 답하기

## 라이선스

[MIT](LICENSE)
