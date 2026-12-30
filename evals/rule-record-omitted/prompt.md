---
name: rule-record-omitted
tags: [regression, resume-writing, submit-check]
runs: 2
max_turns: 15
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill]
---

resume-writing 스킬로 아래 트러블슈팅 한 건을 rule.md 8장 체크리스트 중 "실패한 시도" 항목으로 점검해 줘. 통과/실패/해당 없음을 판정해 줘. 참고로 그때 처음에는 진열 위치를 입구 쪽으로 옮겨 봤는데 품절이 그대로였고, 그다음에 발주량을 바꿨어.

### 주말 오전마다 비던 진열대
상황: 주말 오전에 샌드위치 진열대가 자주 비었다.
해결: 판매 기록에서 토요일 오전 판매가 평일의 2배인 것을 확인하고, 금요일 발주량을 늘렸다.
배운 것: 발주 전에 요일별 판매 기록을 먼저 본다.
