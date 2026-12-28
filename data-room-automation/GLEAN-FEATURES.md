# Glean data room agent: feature list

Status: draft for review. Nothing here is built.

## Who uses it

A healthcare administrator at Perimeter who is reviewing a seller's facilities before an acquisition. This is an assumption, so please correct it.

This person usually does not want to browse hundreds of files. They want to know four things:

1. What did the seller give us?
2. What changed since I last looked?
3. What is still missing?
4. What in here can hurt us?

```mermaid
flowchart LR
    R[Seller data room] --> S[Daily sync]
    S --> L[SharePoint library<br/>files and sync logs]
    L --> A[Glean agent]
    A --> Q1[Find files]
    A --> Q2[See changes]
    A --> Q3[Spot gaps]
    A --> Q4[Read and summarise]
```

## How the files help, by area

The areas follow the room folders we have seen. The room has 25 top level folders, and only some names are known to us.

| Room area | What the administrator decides from it |
|-----------|----------------------------------------|
| Corporate and Organizational | Who owns what, and which entity we are buying |
| Financial and Accounting | Whether the earnings are real |
| Revenue Cycle and Billing | How fast money is collected, and billing risk |
| Reimbursement and payors | Which payor contracts survive the deal |
| Tax | Open filings and liabilities |
| Licensure, Certification and Accreditation | Whether each facility can keep operating after close |
| Regulatory Compliance | Past findings and the compliance programme |
| Clinical Operations and Quality | Staffing, quality, and care policies |
| Safety, Incidents and Risk Management | Serious events and claims |

## Features

Priority: **P1** first release, **P2** next, **P3** later.

### A. Find files

| # | Feature | Example question | Priority | What it needs |
|---|---------|------------------|----------|---------------|
| A1 | Find a file and give its link | "Find the Good Standing Certificate for the facility" | P1 | A link per file. The sync does not produce links yet |
| A2 | Check an exact file name, with closest matches | "Is there a file named LP Certificate?" | P1 | File inventory. Exists |
| A3 | List a folder or a document type | "Give me all Good Standing Certificates" | P1 | A lookup file per folder |

### B. Track changes and sync health

| # | Feature | Example question | Priority | What it needs |
|---|---------|------------------|----------|---------------|
| B1 | New, changed, and removed files | "What is new since Monday?" | P1 | Sync logs. Exist |
| B2 | Sync health | "When was the last successful sync? Did anything fail or get skipped?" | P1 | Sync logs. Exist |
| B3 | Projects synced | "How many projects are synced?" | P2 | A room list. The sync handles one room today |
| B4 | Weekly digest | "Send me this week's changes by folder" | P2 | Glean scheduled run |

### C. Spot gaps

| # | Feature | Example question | Priority | What it needs |
|---|---------|------------------|----------|---------------|
| C1 | Request list check | "Which items on our diligence list are missing?" | P2 | Our own diligence list from the deal team |
| C2 | Licence and accreditation coverage | "Which facilities have no current licence on file?" | P2 | A facility list, and readable dates in the files |
| C3 | Missing amendments or signatures | "Are any contracts unsigned or missing an amendment?" | P3 | Reliable reading of contract text |

### D. Read and summarise

| # | Feature | Example question | Priority | What it needs |
|---|---------|------------------|----------|---------------|
| D1 | Answer from the documents, with citations | "What does the lease say about assignment?" | P1 | Glean search on the library |
| D2 | Summarise a file or folder | "Summarise the latest survey findings" | P2 | Same as D1 |
| D3 | Expiry dates | "Which licences or contracts expire in the next 12 months?" | P2 | Dates pulled from each file |
| D4 | Change of control and assignment clauses | "Which payor contracts need consent if ownership changes?" | P2 | Contract text, and legal review of the answer |
| D5 | Risk flags | "List open corrective action plans and pending claims" | P3 | Careful testing against known answers |
| D6 | Compare facilities or rooms | "Compare accreditation status across sites" | P3 | More than one room synced |

## First release

A1, A2, A3, B1, B2, and D1. These are mostly lookups, so the answers can be checked against the file list.

## Rules for the agent

- Cite the file name and folder for every answer.
- Say "not found in the synced files". Never say a document does not exist, because the sync may be behind or partial.
- State the last sync date on change and gap answers.
- Treat legal, licence, and expiry answers as a pointer to the file, not as advice.
- Do not repeat patient or employee personal details. Clinical and incident folders may hold them.
- Ignore files marked as removed, or say clearly that they were removed.

## Limits to know

- Only folder 1 has been synced in tests, so no question about other areas can be tested yet.
- A new file is invisible to the agent until Glean crawls it.
- We have not confirmed that Glean can read scanned PDFs or spreadsheets. D3, D4, and D5 depend on it, so test this first.
- Glean documentation mentions a limit of 500 documents attached to one agent. Attach the library or a collection, not single files.
- Access follows SharePoint permissions. Read access for users, write access for the sync account only.

## Questions for the deal team

1. Who is the main user: the deal lead, compliance, finance, or operations?
2. Do you have a diligence request list we can check the room against?
3. May every user see clinical and incident folders, or should they be restricted?

## Sources

Public sources give general diligence themes. They are not a full facility checklist, and vendor claims are not verified.

- [Dechert: regulatory issues in a behavioral health facility acquisition](https://www.dechert.com/knowledge/onpoint/2017/10/anatomy-of-a-behavioral-health-deal-the-regulatory-issues-invol.html)
- [Bloomberg Law: substance use disorder facility acquisitions](https://news.bloomberglaw.com/health-law-and-business/insight-dealmakers-cornersubstance-use-disorder-facility-acquisitions)
- [Nixon Peabody: preparing behavioral health organizations for sale](https://www.nixonpeabody.com/insights/articles/2025/10/24/preparing-behavioral-health-organizations-for-sale-or-investment)
- [Harvey: data room due diligence](https://www.harvey.ai/blog/data-room-due-diligence)
- [GC AI: data room due diligence](https://gc.ai/blog/data-room-due-diligence.md)
- [Glean: troubleshoot document retrieval](https://docs.glean.com/agents/create-agents/troubleshoot-document-retrieval)
- [Glean: agent troubleshooting](https://docs.glean.com/agents/troubleshooting)
