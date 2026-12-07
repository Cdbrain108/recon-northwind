# Billing reliability

```toml
id = "GOAL-1"
action = "warn"
title = "Billing reliability"
terms = ["billing", "checkout", "payment", "payments", "invoice", "invoices", "canary", "monitoring", "observability", "alerts"]
questions = ["Which billing failure could go unnoticed with this plan?", "What small validation step would preserve speed and catch that failure?"]
```

## Goal

Prioritize billing correctness and early detection when changing payment or billing flows. Keep a suitable rollout check or monitor in place.

## Why

Billing errors can affect customers before Northwind receives a support ticket. Teams can weigh the cost of validation against the risk of the change.
