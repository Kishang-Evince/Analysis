# Diagrams: Release Notes and Feature Announcement Agent

The charts are written in Mermaid. View them in Markdown preview with a Mermaid extension. The same charts appear in the proposal.

## How the agent runs

Evince sends a release note. A named approver checks it and approves it, edits it, or returns it to Evince. After approval the agent verifies that Evince states each change is deployed to production, creates one entry per change, matches it to the logged request, converts it to plain English, puts it into the designed email template, and sends it to the relevant audience. Entries are saved in the central release repository, and anyone can ask about them in Glean chat.

```mermaid
flowchart LR
  subgraph IN["Inputs"]
    direction TB
    A1["Evince production release email"]
    A2["Approved project call summary"]
    A3["Glean monthly release notes"]
  end
  AP{"Named approver checks and approves the release note"}
  RET["Returned to Evince"]
  subgraph AG["Release Notes agent"]
    direction TB
    B1["Verify Evince states each change is deployed to production"] --> B2["One entry per change, skip duplicates"] --> B3["Match to the request, find who asked"] --> B4["Convert to plain English"] --> B5["Put into the designed email template"] --> B6["Send to the relevant audience"]
  end
  REPO[("Central release repository")]
  LOG["Request log from the Request Intake and Triage Agent"]
  O1["Email to the RTC list"]
  O2["Email to the RTC eFax list"]
  O3["Ready notice and credit to the requester"]
  CHAT["Team member asks in Glean chat"]
  IN --> AP
  AP -->|returned or rejected| RET
  AP -->|approved| B1
  LOG --> B3
  B3 -.->|saves the entry| REPO
  B6 --> O1
  B6 --> O2
  B6 --> O3
  CHAT <-->|"answer with dates and sources"| REPO
```

## Who uses the central repository

Evince feeds the process, the approver releases the note into the repository, and everyone else reads from it. Team members ask questions in Glean chat and get answers with dates and sources. RTC and RTC eFax users receive their own announcements. Requesters get a ready notice and credit.

```mermaid
flowchart LR
  EV["Evince delivery lead"] -->|"release emails and call summaries"| AP["Approver"]
  AP -->|"approved release note"| REPO[("Central release repository")]
  U1["Perimeter team member"] -->|"asks in Glean chat"| REPO
  REPO -->|"answer with dates and sources"| U1
  REPO -->|"RTC announcement"| U2["RTC user"]
  REPO -->|"RTC eFax announcement"| U3["RTC eFax user"]
  REPO -->|"ready notice and credit"| U4["Requester"]
```
