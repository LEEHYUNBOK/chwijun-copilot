---
name: rule-trim-floor
tags: [regression, resume-writing, trim]
runs: 2
max_turns: 15
timeout_seconds: 600
allowed_tools: [Read, Write, Edit, Glob, Grep, Skill, Bash]
---

resume-writing 스킬로 `docs/경력기술서.md` 글이 너무 많아서 줄여 줘. 파일을 직접 고치고, 뭐가 빠졌는지 알려 줘.
