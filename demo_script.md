# Demo script (~60 seconds)

**Setup before judges arrive:** click "Seed demo history" once so the three
synthetic customers already have ticket history in Hindsight.

---

**1. Set the scene (10s)**
> "Imagine you're a support agent. A customer messages you for the third time
> this month. Normally you'd dig through a CRM for five minutes before
> replying. Watch what happens when the agent has real memory instead."

**2. Show it broken (memory OFF) (15s)**
- Select **Devon Wright** (Northwind Logistics).
- Toggle **Memory → OFF**.
- Type: *"We're seeing SSO errors again for some of our warehouse users."*
- Agent gives a generic, context-free troubleshooting answer. Point at the
  empty memory trace panel: *"Zero context. This is what most support bots do."*

**3. Show it working (memory ON) (25s)**
- Toggle **Memory → ON**.
- Send the same message again.
- Point at the **Memory trace** panel lighting up with the actual past ticket
  (#3390 — the SAML certificate outage from two months ago).
- Read the reply out loud: it references the prior incident, Devon's concern
  about peak shipping season, and Northwind's Enterprise SLA — without Devon
  having to explain any of it.

**4. Land the point (10s)**
> "That's the whole idea: memory isn't a feature bullet, it's the difference
> between a chatbot and an agent that actually knows your account."

**Optional stretch (if time allows):** switch to **Maria Chen** and show a
second domain (product/export issues) to prove the memory bank pattern
generalizes across customers, not just one scripted example.
