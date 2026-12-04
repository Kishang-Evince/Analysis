# Diagrams: Request Intake and Triage Agent

The charts are written in Mermaid. View them in Markdown preview with a Mermaid extension. The same charts appear in the proposal.

## From message to owner

The agent reads each new message in the shared mailbox, skips automatic replies, newsletters and calendar mail, and classifies the message by category, product and confidence. A confident message is routed using the routing rules table. A message the agent is not sure about goes to the named triage owner. Each request gets a log entry, and the person who sent the message gets an acknowledgement email.

```mermaid
flowchart TD
  S["Perimeter team member sends an idea, question or problem"] --> M["Shared mailbox glean@perimeterhealthcare.com"]
  M --> RD["Agent reads each new message and skips auto replies, newsletters and calendar mail"]
  RD --> C["Classify: category, product, confidence"]
  C --> D{"Confident?"}
  D -->|no| TO["Named triage owner decides"]
  TO --> RT
  D -->|yes| RT["Choose the owner from the routing rules table"]
  RT --> X1["Data team: data question"]
  RT --> X2["Evince: build or change an agent"]
  RT --> X3["Micah: new idea to discuss"]
  RT --> X4["Glean support: Glean platform issue"]
  RT --> L["Request log entry"]
  RT --> K["Acknowledgement email to the person who sent the message"]
```

## Fixed notices and the review loop

When a receiving party emails a fix, the agent matches it to the request, marks it fixed only with a confirming message, tells the requester, and passes released items to the Release Notes agent. On the regular call, misroutes are raised and corrected by hand, each correction is recorded, and Evince updates the routing rules table.

```mermaid
flowchart LR
  subgraph F["When the owner finishes"]
    direction LR
    F1["Owner fixes it and emails the mailbox"] --> F2["Agent matches it to a logged request"] --> F3{"Confirming message found?"}
    F3 -->|yes| F4["Status becomes fixed"] --> F5["Requester told it is fixed"] --> F6["If released, pass to the Release Notes agent"]
    F3 -->|no| F7["Exception list for a person to check"]
  end
  subgraph W["On the regular call"]
    direction LR
    W2["Team reviews misroutes"] --> W3["Manual re-routes recorded"] --> W4["Evince updates the routing rules table"] --> W5["Better routing next week"]
  end
```

## Worked example: a data question

A requester emails that an AP data answer is wrong. The agent classifies it as a data question, routes it to the data team, and acknowledges the requester. When the data team emails that it is fixed, the agent matches it to the request, marks it fixed, and tells the requester.

```mermaid
sequenceDiagram
  actor R as Requester
  participant A as Triage agent
  participant D as Data team
  R->>A: Emails the mailbox, the AP data answer is wrong
  A->>A: Classifies as a data question
  A->>D: Routes it with a short summary and a link
  A->>R: Received, the data team has it
  D->>A: Emails the mailbox, this is fixed
  A->>A: Matches it to the request and marks it fixed
  A->>R: Your answer has been fixed
```
