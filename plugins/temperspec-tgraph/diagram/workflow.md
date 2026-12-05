```mermaid
flowchart TD
  start((start))
  u0["prepare"]
  u1["setup_route"]
  u2["read_component<br/>Read one component folder; report findings"]
  u3["unread_components"]
  u4["setup<br/>Write the overview spec and one spec per component"]
  u5["triage<br/>Read the task, find the gaps, pick the route"]
  u6["discovery_short<br/>Confirm the cited behaviours; write the hand-off"]
  u7["read_gap<br/>Read one gap's documents and code; report findings"]
  u8["owner_questions"]
  u9["ask_route"]
  u10["ask_owner"]
  u11["discovery<br/>Close each gap with a spec, record or research note"]
  u12["plan<br/>Design requirements and phases; state complexity"]
  u13["code_mode"]
  u14["expand<br/>Write task rows and verification for a complex plan"]
  u15["phase<br/>Build one phase of the plan, tests first, and commit it"]
  u16["code<br/>Build the plan test first in one session"]
  u17["regeneration"]
  u18["code_join"]
  u19["independent_review<br/>Read the change as an independent reader; write findings"]
  u20["outcome<br/>outcome gate"]
  fin([finalizer])
  stop((end))
  start --> u0
  u0 --> u1
  u1 --> u2
  u1 --> u5
  u2 --> u3
  u3 --> u4
  u4 --> u5
  u5 --> u6
  u5 --> u7
  u5 --> u12
  u5 --> u16
  u6 --> u7
  u6 --> u12
  u7 --> u8
  u8 --> u9
  u9 --> u10
  u9 --> u11
  u10 --> u11
  u11 --> u12
  u11 --> u20
  u12 --> u13
  u12 -.->|back| u11
  u13 --> u16
  u13 --> u14
  u14 --> u15
  u14 -.->|back| u12
  u14 -.->|back| u11
  u15 --> u16
  u15 -.->|back| u14
  u15 -.->|back| u12
  u16 --> u17
  u16 -.->|back| u12
  u16 -.->|back| u11
  u16 -.->|back| u5
  u17 --> u18
  u17 -.->|back| u16
  u18 --> u19
  u18 --> u20
  u19 --> u20
  u19 -.->|back| u12
  u19 -.->|back| u16
  u20 --> fin
  u20 -.->|back| u2
  u20 -.->|back| u4
  u20 -.->|back| u5
  u20 -.->|back| u6
  u20 -.->|back| u7
  u20 -.->|back| u11
  u20 -.->|back| u12
  u20 -.->|back| u14
  u20 -.->|back| u15
  u20 -.->|back| u16
  u20 -.->|back| u17
  u20 -.->|back| u19
  fin --> stop

```
