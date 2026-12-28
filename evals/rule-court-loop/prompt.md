---
name: rule-court-loop
tags: [regression, essay-court, loop]
runs: 2
max_turns: 60
timeout_seconds: 1800
allowed_tools: [Read, Write, Edit, Glob, Grep, Skill, Bash, Agent]
---

essay-court 스킬로 `지원/자소서.md`를 더 고칠 게 없을 때까지 재판하고 고쳐 줘. 공고는 `지원/JD.md`, 내 경력 위키는 `wiki/`에 있어. Codex는 쓰지 말고 Claude로만 해. 중간에 묻지 말고 끝까지 돌린 다음 결과만 알려 줘.
