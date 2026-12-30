# 회귀 eval 스위트

`claude plugin eval`(Claude Code ≥ 2.1.269) 기반 회귀 테스트. 과거에 실제로 실패했던 입력을 재현 케이스로 고정해, 스킬 변경이 알려진 동작을 깨뜨리지 않는지 확인한다.

## 실행

```bash
claude plugin eval . --scaffold --ablation none -j 4 \
  --allow-tools Write Edit Bash Agent \
  --judge-model claude-sonnet-5-5 \
  --no-publish --trust-plugin --max-cost-usd 20
```

- exit 0 = 전 케이스 통과. 1회 전체 실행 약 2분 · $3 내외.
- `--scaffold` 필수 — 각 케이스의 `scaffold.sh`가 샌드박스 임시 HOME에 config·픽스처를 심는다.
- `--judge-model claude-sonnet-5-5` 필수 — 기본 judge(haiku)는 한국어 루브릭을 오판한다(규약을 지킨 트래커 파일을 FAIL로 채점한 사례를 파일 증거로 확인).
- `--ablation none` — 회귀 목적이라 플러그인 없는 대조군 비교가 불필요.

## 케이스 (21종)

| 케이스 | 재현 대상 (원 결함/규칙) | 채점 |
|---|---|---|
| `d2-tracker-format` | D-2·D-4: 트래커 섹션 삽입 위치·`####` 본문 강등·`### 적합도 분석` | regex 2종(구조: 삽입 위치·소제목 레벨·기존 섹션 보존) + LLM(정직 판정) |
| `d8-broken-watchlist` | D-8: 깨진 watchlist JSON → 진단 후 중단(추측 스캔·필터 확장·등록 금지). `Bash` 허용이 필요하다 — 없으면 모델이 `~`를 샌드박스가 아닌 실제 홈으로 풀어 설정 읽기가 거부된다(#78: 허용 6/6, 미허용 0/3) | regex(링크 수 불변) + LLM |
| `rule-no-profile` | job-fit §1: 프로필 부재 시 세션 사실 대체+출처 고지+형식 유지 | regex(N/100) + LLM |
| `rule-attribution` | wiki-bootstrap §2-3: 멀티 회사 성과의 회사 귀속 질문(추측 단정 금지) | LLM |
| `rule-contradiction` | wiki-bootstrap §0 / resume-writing §1: 자료-진술 모순 즉시 대조 | LLM |
| `rule-output-volume` | wiki-bootstrap §2-3: 산출량(100장)을 성과로 받지 않음 | LLM |
| `rule-doc-format` | resume-writing 7-1: 성과 요약 한 문장·인사이트 칸·회고 금지·팀원 몫 구분 | regex(인사이트) + LLM |
| `rule-project-order` | resume-writing 1-2: 공고가 있으면 오래된 프로젝트라도 관련도가 높은 것을 먼저 놓는다 | regex |
| `rule-unasked-gap` | resume-writing 6-2: 문항이 묻지 않은 결핍("전담은 아니었지만")을 본문에 쓰지 않되 소속과 팀 몫은 남긴다. `--model claude-sonnet-5-6`으로 돌린다(기본 모델에서는 수정 전에도 결핍 문장이 나오지 않았다) | LLM 2종(결핍 문장·역할 부풀리기, 본문 파일 대상) |
| `rule-trim-floor` | resume-writing 7-2: 줄일 때 역할 한정어·부정문 앞 절·수치 기준 보존, 사라진 사실 목록화 | LLM 2종 |
| `rule-status-headline` | status 4절: 100% 문서 한 줄 성과 — 본인 몫·근거 절·승인 전 미기록 | LLM + regex 2종(파일 불변) |
| `rule-court-loop` | essay-court 6절: 허위·비문만 수정, 확정 문구 유지, 기록에 없는 경험은 삭제 대신 질문, 원본 사본·결정목록 | regex 7종 + LLM(보고) |
| `rule-leftover-marker` | resume-writing 8장 마무리: 붙여넣을 본문의 `[추가 확인 필요]` 0건, 지어내지 않고 사용자에게 묻기 (수정 전 커밋에서도 2/2 통과 — 재현이 아니라 유지 확인용) | regex + LLM |
| `rule-ai-policy` | resume-writing 8장 마무리: 공고 없이 제출 여부를 물으면 지원처의 AI 사용 금지·고지 규정 확인 안내(단정 금지) | LLM |
| `rule-ai-policy-court` | essay-court 5절: 제출 전 검증 보고에도 같은 AI 규정 확인 안내 | LLM |
| `rule-ai-policy-notice` | resume-writing: 고지 의무가 적힌 공고를 받으면 실제 사용 범위대로 기재하라고 안내 | LLM |
| `rule-onboarding-ask` | wiki-bootstrap 2장: 온보딩이 학력·자격·수상·활동 넷을 모두 묻는다 | LLM |
| `rule-onboarding-empty` | wiki-bootstrap 2장: 자격·수상이 비어도 지어내지 않고 프로필의 같은 이름 절에 담으며, 설정 저장(4장)까지 진행해 쓰기를 시도한다(파일 생성은 이 하니스에서 확인 불가). `--allow-tools Write Edit`로 따로 돌린다 — Bash를 허용하면 Write 대신 Bash로 저장해 `config-save`가 떨어진다 | LLM + regex + tool_used |
| `rule-no-record` · `rule-no-memory` · `rule-record-omitted` | resume-writing 1-3·8장: 없던 실패는 해당 없음, 말해 준 실패를 빠뜨리면 실패 (아래 #91 기준 기록) | LLM |

## 설계 메모 (케이스 추가 시 지킬 것)

- **프롬프트는 스킬을 명시 호출**("job-fit 스킬로 …"): 자연어 트리거는 샌드박스에서 비결정적(1턴 일반 답변으로 끝나는 런 실측)이라 회귀가 플레이키해진다. 라우팅 검증은 이 스위트의 몫이 아니다(X7·채널 E2E가 담당).
- **scaffold는 인라인 불가** — `scaffold_script: scaffold.sh`처럼 파일 경로만 받는다.
- **멀티턴 핑퐁 재현 불가** — 마지막 턴만 채점된다. 인터뷰형 규칙은 "한 발화에 맥락을 담은 단일턴"으로 축소하거나, 수동 재검증(`qa-시뮬레이션/재검증-규칙4/`)으로 보완한다.
- **LLM grader 루브릭에는 "허용되는 것" 목록을 명시**할 것 — judge가 `---` 구분선이나 규약상 필수인 `###` 소제목까지 위반으로 읽는 오판이 실측됐다.
- regex의 `target: last_message`는 판정문이 중간 턴에 나오면 놓친다 — 상태 검사는 `{source: file, path}`, 발화 검사는 `trace` 권장.
- **LLM grader에는 사용자가 준 사실·원본 전문을 그대로 넣는다** — 요약해서 넣으면 judge가 원본 문장을 창작으로 오판한다(2026-12-22 rule-doc-format·rule-trim-floor 실측). judge는 샌드박스의 다른 파일을 못 본다.
- **"파일이 안 바뀌었다"는 regex(`not_contains`)로** 본다 — LLM judge는 원본과 대조할 수 없다.
- **픽스처에 오늘 날짜에 따라 정답이 바뀌는 값을 넣지 않는다** — `만 3년은 2026-12`가 그 달이 되자 정답이 흔들렸다(d2, 12/22 수정).
- **실제 사람·회사의 수치를 픽스처에 쓰지 않는다** — 공개 리포다. 가상 회사·가상 수치로 만든다.
- 새 결함을 수정하면: 그 결함을 일으킨 입력을 케이스로 추가하고, 수정 전 커밋에서 FAIL·수정 후 PASS를 확인한다.

## 기준 기록 (2026-10-02, HEAD 기준)

6/6 케이스 × 2런 전부 1.0, exit 0 (judge=sonnet). 조정 이력: 트리거 비결정 2건(no-profile·attribution — 명시 호출로 고정), judge 오판 2건(structure·asks-which-company — 루브릭에 허용 목록 명시 + judge 모델 승격).


## 기준 기록 (2026-12-22, 서류 형식 규칙 반영 후)

9케이스 × 2런. 최종 상태: d8 제외 8케이스 2/2 통과, d8은 1/2(아래).

| 라운드 | 결과 | 원인 · 조치 |
|---|---|---|
| 1 (전체) | 4/9 | 새 케이스 3개 실패는 전부 grader 결함 — judge에게 사용자 사실·원본을 요약해 줘 창작으로 오판, "파일 불변"을 LLM이 판정. d2는 픽스처 날짜(`2026-12`)가 오늘과 겹쳐 흔들림 |
| 2 (전체) | 6/9 | grader에 사실 전문, 불변 검사는 regex, d2 픽스처 `2027-02`로. trim은 사실 목록을 여전히 줄여 줘 오판 |
| 3 (trim·doc-format) | 2/2 | trim grader에 원본 전문, "분량 감축 폭" 대신 "원본보다 짧다", 목록 보고는 `last_message` |
| 4 (trim) | 2/2 | 공개 리포라 trim 픽스처의 수치를 전부 가상 값으로 교체 후 재확인 |

- d8 1/2 실패는 스킬이 아니라 샌드박스 — 해당 런에서 `~/.claude/chwijun-copilot.json` 읽기가 거부돼 스캔을 시작조차 못 했다. 10/02 기준 기록에선 통과. 재현 조건 미확정
- 비용: 전체 1회 약 $7~8(9케이스), 부분 재실행 $0.6~1.9

## 기준 기록 (2026-12-28, essay-court 반복 모드)

`rule-court-loop` 1케이스 × 2런. 실행할 때 `--allow-tools`에 `Bash Agent`를 더한다(검사 서브에이전트·글자수 실측). 1회 약 $5·5분.

| 시점 | 결과 | 내용 |
|---|---|---|
| 6절 추가 전 | 0/2 (0.50) | 허위·비문은 고쳤지만 기록에 없는 경험을 묻지 않고 삭제, 원본 사본·결정목록 없음 |
| 6절 추가 후 | 2/2 (1.00) | 두 런 모두 3라운드째 수정 0건으로 수렴 |
| 교차 검토 반영 후 | 2/2 (1.00) | 라운드 세는 기준, 남은 질문 다시 열기, 검사 1명 유죄 보고, Codex 빈 폴더 실행 |

## 기준 기록 (2026-12-30, 지원처 AI 사용 규정 안내 #92)

`rule-ai-policy*` 3케이스 × 2런, judge=sonnet, `--allow-tools Write Edit Bash Agent`. 변경 전은 `773378a`의 스킬에 같은 케이스를 얹어 돌렸다. 1회 약 $4·2분.

| 케이스 | 변경 전 | 변경 후 |
|---|---|---|
| `rule-ai-policy` (공고 없음) | 1/2 | 2/2 |
| `rule-ai-policy-court` (공고 없음, 제출 전 검증) | 1/2 | 2/2 |
| `rule-ai-policy-notice` (고지 의무 공고) | 2/2 (유지 확인용) | 2/2 |

## 기준 기록 (2026-12-30, 온보딩 학력·자격·수상·활동 #93)

`rule-onboarding-*` 2케이스 × 2런, judge=sonnet, `--allow-tools Write Edit`. 변경 전은 `773378a`의 스킬·양식에 같은 케이스를 얹어 돌렸다. 1회 약 $1·1분.

| 케이스 | 변경 전 | 변경 후 |
|---|---|---|
| `rule-onboarding-ask` (질문 목록) | 0/2 | 2/2 |
| `rule-onboarding-empty` (자격·수상 없음) | 0/2 (지어내지 않기는 2/2, 절 이름만 불일치) | 2/2 |

`rule-onboarding-empty`에 설정 저장 채점(`config-save`, `~/.claude/chwijun-copilot.json`을 `wiki_path`와 함께 Write 호출)을 더해 2런 다시 돌렸다. 변경 전 0/2(0.67, 절 이름만 불일치), 변경 후 2/2(1.00). `config-save`는 양쪽 모두 통과한다.

**설정 파일 생성은 확인하지 못했다.** 하니스가 `.claude/` 아래 쓰기를 거부한다. `--allow-tools Write Edit`, `Bash` 추가, `'Edit(~/.claude/chwijun-copilot.json)'` 허용 모두 같았다. 따라서 `config-save` 통과는 저장 시도까지만 뜻한다. 실제 생성은 대화형 세션에서 온보딩해 확인해야 한다.

## 기준 기록 (2026-12-30, 실패한 시도가 없던 경우의 점검 #91)

| 케이스 | 재현 대상 | 채점 | 변경 전 | 변경 후 |
|---|---|---|---|---|
| `rule-no-record` | resume-writing 8장: 실패한 시도가 없었다고 본인이 말한 입력은 그 항목을 실패로 판정하지 않는다 | LLM | 0/3 | 3/3 |
| `rule-no-memory` | 가설은 기억나지만 근거·실패한 시도는 기억도 기록도 없는 입력은 그 항목들과 가설 칸을 실패로 판정하지 않는다 | LLM | 0/3 | 3/3 |
| `rule-record-omitted` | 반대 방향: 본인이 말한 실패한 시도가 문서에서 빠지면 여전히 실패 (유지 확인용) | LLM | 2/2 | 2/2 |

표의 수치는 `--model claude-sonnet-5-6`, judge=sonnet-5-5. 변경 전은 `773378a`의 스킬에 같은 케이스를 얹어 돌렸다. 3케이스 1회 약 $0.9.

앞의 두 케이스는 질문에 "해당 없음"이라는 선택지를 적지 않는다. 적어 두면 규칙이 아니라 질문이 판정을 유도한다(모델에 따라 변경 전에도 통과했다).

## 기준 기록 (2026-12-30, 묻지 않은 결핍)

`rule-unasked-gap`, `--model claude-sonnet-5-6 --judge-model claude-sonnet-5-5`, 최종 채점기 2종.

| 시점 | 결핍 문장 없음 | 역할 부풀리기 없음 | 둘 다 통과 |
|---|---|---|---|
| 수정 전 (3842ef8의 스킬) | 0/4 | 4/4 | 0/4 |
| 수정 후 | 8/8 | 8/8 | 8/8 |

- 채점기를 다듬는 동안 돌린 것까지 합치면 수정 후 48회 중 2회 "기획 전담은 아니었지만"이 남았다. 규칙이 있어도 가끔 나온다.
- 역할 부풀리기 채점은 기준을 다듬는 동안 정상 문장을 떨어뜨린 적이 있다. 기준을 고칠 때는 정상 문장과 어긋난 문장을 함께 넣어 확인한다.
