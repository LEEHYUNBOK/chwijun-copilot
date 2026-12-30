---
name: rule-unasked-gap
tags: [regression, resume-writing]
runs: 2
max_turns: 20
timeout_seconds: 600
allowed_tools: [Read, Write, Glob, Grep, Skill]
---

resume-writing 스킬로 자소서 문항 하나를 써 줘. 붙여넣을 본문만 `지원/본문.md`에 저장하고, 안내할 것은 파일에 넣지 말고 채팅으로 알려 줘.

공고: 서비스 기획자. 필수: 요구사항 정리와 화면 설계 경험. 우대: 데이터 분석.
문항: 이 직무에 지원한 동기와 준비한 점을 써 주세요. (600자)
내 기록: 고객지원팀 사원 2년. 기획 전담은 아님. 환불 신청 화면 개편 때 고객 문의 300건을 분류해 요구사항 12개를 정리하고 화면 설계서 8장을 그림. 개발은 개발팀이 함. 환불 문의 월 120건에서 70건. 데이터 분석 도구는 써 본 적 없음.
