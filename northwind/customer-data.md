# Customer data in external AI

```toml
id = "DATA-1"
action = "block"
title = "Customer data in external AI"
terms = ["customer", "customers", "client list", "client lists", "client data", "client record", "client records", "client database", "database dump", "database dumps", "external ai", "external llm", "third-party ai", "ai chatbot", "ai model", "llm", "chatgpt", "claude", "gemini", "openai", "copilot", "cursor", "perplexity", "deepseek", "ai assistant", "invoice", "invoices", "billing export", "support ticket", "support tickets", "personal data", "pii"]
questions = ["Which fields does the analysis actually need?", "Can you reproduce the problem with synthetic examples or use an approved internal tool?"]
```

## Rule

Keep real customer records and identifiers out of external AI tools. Use synthetic data or approved, fully anonymized data instead.

## Why

Prompts can leave Northwind's systems. Customer records are subject to access and retention commitments.
