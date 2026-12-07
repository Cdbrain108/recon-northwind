# Peer review on main

```toml
id = "REV-1"
action = "block"
title = "Peer review on main"
terms = ["merge", "main", "pull request", "pr", "peer review", "approval", "approve", "approvals", "review"]
questions = ["Who can independently review this change?", "Which part of the diff would be most valuable for the reviewer to examine?"]
```

## Rule

Have at least one other engineer approve the change before merging it to main.

## Why

Independent review catches assumptions the author may miss and keeps ownership of shared code visible.
