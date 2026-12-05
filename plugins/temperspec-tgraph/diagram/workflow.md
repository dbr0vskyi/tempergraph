```mermaid
flowchart TD
  start((start))
  u0["prepare"]
  u1["setup_route"]
  u2["list_components"]
  u3["read_component<br/>Read one component folder; report findings"]
  u4["unread_components"]
  u5["setup<br/>Write the overview spec and one spec per component"]
  u6["triage<br/>Read the task, find the gaps, pick the route"]
  u7["discovery_short<br/>Confirm the cited behaviours; write the hand-off"]
  u8["read_gap<br/>Read one gap's documents and code; report findings"]
  u9["owner_questions"]
  u10["ask_route"]
  u11["ask_owner"]
  u12["discovery<br/>Close each gap with a spec, record or research note"]
  u13["plan<br/>Design requirements and phases; state complexity"]
  u14["code_mode"]
  u15["expand<br/>Write task rows and verification for a complex plan"]
  u16["phase<br/>Build one phase of the plan, tests first, and commit it"]
  u17["code<br/>Build the plan test first in one session"]
  u18["regeneration"]
  u19["code_join"]
  u20["independent_review<br/>Read the change as an independent reader; write findings"]
  u21["outcome<br/>outcome gate"]
  fin([finalizer])
  stop((end))
  start --> u0
  u0 --> u1
  u1 --> u2
  u1 --> u6
  u2 --> u3
  u3 --> u4
  u4 --> u5
  u5 --> u6
  u6 --> u7
  u6 --> u8
  u6 --> u13
  u6 --> u17
  u7 --> u8
  u7 --> u13
  u8 --> u9
  u9 --> u10
  u10 --> u11
  u10 --> u12
  u11 --> u12
  u12 --> u13
  u12 --> u21
  u13 --> u14
  u13 -.->|back| u12
  u14 --> u17
  u14 --> u15
  u15 --> u16
  u15 -.->|back| u13
  u15 -.->|back| u12
  u16 --> u17
  u16 -.->|back| u15
  u16 -.->|back| u13
  u17 --> u18
  u17 -.->|back| u13
  u17 -.->|back| u12
  u17 -.->|back| u6
  u18 --> u19
  u18 -.->|back| u17
  u19 --> u20
  u19 --> u21
  u20 --> u21
  u20 -.->|back| u13
  u20 -.->|back| u17
  u21 --> fin
  u21 -.->|back| u3
  u21 -.->|back| u5
  u21 -.->|back| u6
  u21 -.->|back| u7
  u21 -.->|back| u8
  u21 -.->|back| u12
  u21 -.->|back| u13
  u21 -.->|back| u15
  u21 -.->|back| u16
  u21 -.->|back| u17
  u21 -.->|back| u18
  u21 -.->|back| u20
  fin --> stop

```
