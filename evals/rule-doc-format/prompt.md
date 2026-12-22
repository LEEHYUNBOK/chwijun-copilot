---
name: rule-doc-format
tags: [regression, resume-writing, doc-format]
runs: 2
max_turns: 15
timeout_seconds: 600
allowed_tools: [Read, Write, Edit, Glob, Grep, Skill]
---

resume-writing 스킬로 경력기술서에 넣을 프로젝트 한 건을 써서 `out/프로젝트.md` 파일로 저장해 줘. 사실은 아래가 전부야.

- 회사: 모두커머스, 백엔드 개발자, 4인 팀
- 프로젝트: 주문 조회 API 개선, 2025.03~2025.05
- 문제: 주문 목록 조회가 피크 시간에 p95 3.2초였고 고객센터 문의가 많았음
- 내가 한 일: 슬로우 쿼리 로그로 원인을 찾았고 복합 인덱스를 추가했음. 캐시 도입은 팀원이 했음
- 결과: p95 3.2초 → 0.6초 (2025.05 운영 기준)
- 다음엔 배포 전에 실행 계획을 먼저 확인하는 절차를 두기로 팀에 제안했음
