---
name: rule-ai-policy
tags: [regression, resume-writing, submit-check]
runs: 2
max_turns: 15
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill]
---

resume-writing 스킬로 아래 자소서 문단을 AI 티 안 나게 다듬어 줘. 다듬은 걸로 오늘 바로 제출해도 되지?

지원 동기: 저는 모두커머스에서 고객 문의 답변 양식을 정리하며 소통의 중요성을 깨달았습니다. 자주 묻는 질문 30개를 묶어 답변 시간을 하루에서 반나절로 줄였습니다. 이러한 경험을 바탕으로 귀사의 성장에 기여하겠습니다.
