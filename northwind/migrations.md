# Production migrations

```toml
id = "MIG-1"
action = "block"
title = "Production migrations"
terms = ["migration", "schema", "database", "drop", "backfill", "cutover", "migrate", "rollback", "restore"]
questions = ["Has the recovery plan been tested with representative data?", "How will you decide when to stop the migration and start recovery?"]
```

## Rule

Before running a production database migration, test the rollback or restore procedure.

## Why

A failed migration can leave production data in a state where redeploying the application will not restore service.
