---
type: regex
pattern: "## 학력·자격·수상·활동(?:(?!\\n## )[\\s\\S])*한빛대(?:(?!\\n## )[\\s\\S])*동아리"
target: {source: file, path: "wiki/프로필.md"}
match: contains
---
