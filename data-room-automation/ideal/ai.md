# Ideals AI features: findings

Source: [Ideals AI page](https://www.idealsvdr.com/artificial-intelligence-at-ideals/). Crawled 2026-12-18. Marketing page, not technical docs. FAQ questions were listed on the page but their answers were not captured.

## What it is

Three AI features built into the data room: redaction, translation, and search. All run inside the Ideals platform, not in an external AI tool.

```mermaid
flowchart LR
    D[Documents in room] --> R[AI redaction<br/>detects PII]
    D --> T[In-product translation]
    D --> S[AI search<br/>by meaning, page references]
    R --> OUT1[Clean copy before sharing]
    T --> OUT2[Translated view for reviewers]
    S --> OUT3[Answers with page references]
```

## Features (per page)

- **AI-powered redaction.** Detects PII (names, SSNs, passport numbers) and removes it. Page claims: redact in seconds, reduce manual review, documents clean before they reach counterparties.
- **In-product translation.** Translates documents inside the room. Page claims: no external tools, contextual translation, teams can work in their preferred language.
- **Intelligent search.** Searches by meaning, not only keywords. Returns answers with page references so the user can check the source.

## Security claims on the page

- Runs in the same certified environment as the rest of the platform.
- Granular access controls apply.
- No AI training on customer data.
- Certified to ISO/IEC 42001 (AI management systems). Independent audit confirmed. Certificate available for download.

## FAQ topics (answers not captured)

- Experience with AI in software solutions.
- Philosophy on integrating AI.
- Data privacy and security when using AI.
- Whether data is used to train or improve AI models.
- Whether other clients can access my data through AI features.
- Whether AI features can be disabled per project or per user.
- Who to contact for details.

## Impact on the sync plan

- These features work on documents inside the room. They do not export files, so they do not replace the API download path in [PLAN.md](../PLAN.md).
- Search is inside Ideals. It does not index into Glean. Glean still needs the SharePoint copy.
- Per-project or per-user AI toggles may affect any future agent that reads the room. Check before relying on them.

## Open questions

- Can AI features be disabled for an API key or service user, not only for people?
- Do the AI features write anything back into the room (for example, redacted copies as new versions)?
- Are the FAQ answers available in the help center or a downloadable PDF?
