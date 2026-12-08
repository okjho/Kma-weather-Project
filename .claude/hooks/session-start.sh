#!/bin/bash
# Claude Code를 켤 때마다 ROADMAP.md에서 지금 단계와 남은 할 일을 뽑아 Claude에게 알려준다.
set -euo pipefail

roadmap="${CLAUDE_PROJECT_DIR:-.}/ROADMAP.md"
[ -f "$roadmap" ] || exit 0

awk '
  /^## / {
    stage = substr($0, 4); n++; names[n] = stage; total[n] = 0; done[n] = 0; next
  }
  n && /^- \[[ xX]\] / {
    total[n]++
    if ($0 ~ /^- \[[xX]\]/) done[n]++
    else todo[n, total[n] - done[n]] = substr($0, 7)
  }
  END {
    cur = 0
    for (i = 1; i <= n; i++) if (done[i] < total[i]) { cur = i; break }
    print "[DevOps 로드맵 진행 상황 — ROADMAP.md]"
    for (i = 1; i <= n; i++) {
      mark = (done[i] == total[i]) ? "완료" : (i == cur ? "진행 중" : "대기")
      printf "- %s (%d/%d) %s\n", names[i], done[i], total[i], mark
    }
    if (!cur) { print "모든 단계를 끝냈습니다!"; exit }
    printf "\n지금 단계: %s\n남은 할 일:\n", names[cur]
    for (j = 1; j <= total[cur] - done[cur]; j++) printf "  - [ ] %s\n", todo[cur, j]
  }
' "$roadmap"
