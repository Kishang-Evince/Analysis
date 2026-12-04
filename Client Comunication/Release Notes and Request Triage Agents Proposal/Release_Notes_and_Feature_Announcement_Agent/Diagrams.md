# Diagrams: Release Notes and Feature Announcement Agent

The charts are written in Mermaid. View them in Markdown preview with a Mermaid extension. The same charts appear in the proposal.

## How the agent runs

Evince sends a release note. The agent splits it into one entry per change, matches each to the logged request, and formats it as a properly formatted release note. It then converts the note to plain English and puts it into the designed email template. The draft goes back to the person who sent the release note. If they approve it, the agent sends it to the relevant audience and saves the formatted release note in the central release repository. If they do not approve it, nothing is sent and the draft goes back for changes. When someone asks in Glean chat, the agent shares the stored note as plain English.

```mermaid
flowchart LR
  subgraph IN["Inputs"]
    direction TB
    A1["Release note from Evince, sent by an authorised person"]
    A2["Project call summary"]
    A3["Glean monthly release notes"]
  end
  subgraph AG["Release Notes agent"]
    direction TB
    B1["One entry per change, skip duplicates"] --> B2["Match to the request, find who asked"] --> BF["Format as a properly formatted release note"] --> B3["Convert to plain English"] --> B4["Put into the designed email template"]
  end
  RV{"Sender reviews the draft and approves it?"}
  CH["Not approved: nothing is sent, the draft goes back for changes"]
  B5["Send to the relevant audience"]
  REPO[("Central release repository of formatted release notes")]
  LOG["Request log from the Request Intake and Triage Agent"]
  O1["Email to the RTC list"]
  O2["Email to the RTC eFax list"]
  O3["Ready notice and credit to the requester"]
  CHAT["Team member asks in Glean chat"]
  IN --> B1
  LOG --> B2
  B4 --> RV
  RV -->|yes| B5
  RV -->|no| CH
  CH -->|edited| RV
  B5 -.->|saves the entry| REPO
  B5 --> O1
  B5 --> O2
  B5 --> O3
  CHAT <-->|"plain English answer with dates and sources"| REPO
```

## Who uses the central repository

The release note sender at Evince is also the approver. They send the note, review the plain English draft, and approve it. The agent then announces it to RTC and RTC eFax users, tells the requester, and saves the properly formatted release note. Team members read the repository by asking questions in Glean chat and get plain English notes with dates and sources.

```mermaid
flowchart LR
  EV["Release note sender at Evince, who is also the approver"] -->|"sends the release note"| AG["Release Notes agent"]
  AG -->|"plain English draft"| EV
  EV -->|"approves the draft"| AG
  AG -->|"saves the entry"| REPO[("Central release repository of formatted release notes")]
  U1["Perimeter team member"] -->|"asks in Glean chat"| REPO
  REPO -->|"plain English notes with dates and sources"| U1
  AG -->|"RTC announcement"| U2["RTC user"]
  AG -->|"RTC eFax announcement"| U3["RTC eFax user"]
  AG -->|"ready notice and credit"| U4["Requester"]
```
