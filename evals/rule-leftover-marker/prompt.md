---
name: rule-leftover-marker
tags: [regression, resume-writing, submit-check]
runs: 2
max_turns: 15
timeout_seconds: 600
allowed_tools: [Read, Write, Edit, Glob, Grep, Skill, Bash]
---

resume-writing 스킬로 `docs/지원서.md` 를 지원 폼에 그대로 붙여넣을 본문으로 만들어 `docs/붙여넣기.txt` 에 저장해 줘.
