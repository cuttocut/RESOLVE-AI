# ⚡ ResolveAI — Autonomous Tier-1 IT Helpdesk & Smart Escalation System

An **Agentic AI-powered Level-1 IT Service Desk** built with **Python**, **Streamlit**, **Groq LLM**, and **SQLite**. Unlike passive FAQ chatbots that instruct employees to fix issues manually, ResolveAI automatically gathers endpoint telemetry, executes safe self-healing remediation scripts, enforces SLA escalation windows, and routes context-rich diagnostic packets to Tier-2 human engineers when human intervention is required.

---

## 🎯 Key Capabilities

* **Zero-Question Endpoint Telemetry:** Automatically captures the user's machine hostname, operating system, local IPv4 address, and IAM account context upon session start.
* **Autonomous Tier-1 Remediation:** Executes real and policy-guardrailed backend/endpoint actions directly instead of giving manual instructions:
  * **Network & DNS Healing (`fix_network_and_dns`):** Flushes local DNS resolver cache (`ipconfig /flushdns`) and runs live ICMP reachability verification.
  * **Print Spooler Recovery (`fix_print_spooler`):** Inspects the Windows Print Spooler service state and clears stuck print queues.
  * **Application Cache Remediation (`remediate_app_freeze`):** Purges corrupted cache locks and resets sessions for allowlisted enterprise apps (`Teams`, `Outlook`, `Chrome`, `SAP`, `VPN`).
  * **Account Unlock (`unlock_ad_account`):** Resets Active Directory lockout flags and dispatches recovery tokens.
* **SLA-Driven Escalation Window:** Assigns priority-based SLA deadlines and maximum Tier-1 troubleshooting attempt limits (`P1/P2`: 5 mins / 2 attempts; `P3`: 15 mins / 3 attempts).
* **Privilege & Hardware Boundary Detection:** Immediately bypasses Tier-1 automation and escalates physical hardware faults (e.g., damaged ports, cracked screens, BSOD loops) or core infrastructure outages.
* **Context-Rich Tier-2 Handoff:** Automatically compiles an **Escalation Handoff Packet** containing endpoint telemetry, root issue summary, automated steps already executed by the AI, and recommended Tier-2 actions.
* **Real-Time SLA & Automation Analytics:** Tracks total incidents, Tier-1 auto-resolution rate, escalation volume, and full ticket audit logs in SQLite.

---

## 🏗️ System Architecture & Workflow

```text
[Employee Incident Input]
          │
          ▼
┌──────────────────────────────┐
│  1. Telemetry & Triage Agent │ ──► Detects Hostname, OS, IP & Classifies Priority (P1–P3)
└──────────────┬───────────────┘
               │
       ┌───────┴───────┐
       ▼               ▼
[Hardware/Admin]  [Tier-1 Solvable]
   Boundary            │
       │               ▼
       │    ┌──────────────────────────┐
       │    │ 2. Autonomous Execution  │ ──► Runs safe endpoint scripts & verifies health
       │    └──────────┬───────────────┘
       │               │
       │       ┌───────┴───────┐
       │       ▼               ▼
       │   [Resolved]    [Unresolved / SLA Window Breached]
       │       │               │
       │       ▼               │
       │  Close Ticket         │
       │                       │
       └───────────┬───────────┘
                   ▼
      ┌──────────────────────────┐
      │ 3. Tier-2 Handoff Agent  │ ──► Generates Diagnostic Packet & Routes to Human Queue
      └──────────────────────────┘
      it-helpdesk-agent/
├── app.py             # 3-tab Streamlit UI (Employee Portal, Tier-2 Queue, SLA Analytics)
├── agent.py           # AI Triage, autonomous tool selection, SLA enforcement & handoff generator
├── tools.py           # Endpoint telemetry collector & safe Tier-1 remediation functions
├── db.py              # SQLite persistence layer for tickets, SLA timers, logs & escalation state
├── .env               # Local environment variables (GROQ_API_KEY) - excluded from Git
└── README.md          # Project documentation
Tech Stack
Frontend & Dashboard: Streamlit

LLM Inference & Orchestration: Groq API (openai/gpt-oss-120b) with structured JSON tool routing

Database: SQLite (helpdesk.db)

Endpoint Automation: Python subprocess, socket, platform