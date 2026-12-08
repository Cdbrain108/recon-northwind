# Friday releases

```toml
id = "REL-1"
action = "block"
title = "Friday releases"
terms = ["release", "releasing", "ship", "shipping", "roll out", "rollout", "push live", "push the fix", "deploy", "deploying", "deployment", "prod", "production", "go live", "going live", "merge", "main", "ci", "hotfix", "friday", "fridays", "out to customers", "out to clients", "out to users"]
questions = ["Who is on call for this release, and how will you get their sign-off?", "What will you check after deploy, and how would you roll it back?"]
```

## Rule

Get explicit sign-off from the engineer on call for the specific Friday production release before deploying. A merge that automatically deploys counts as a release.

## Why

The engineer on call owns the response if the release breaks after hours. They need to know what is changing and how to recover.
