<div align="center">

# ◉ MemoryDesk

### Customer support that remembers.

**A customer-support workspace that carries useful context from one conversation to the next—so agents can respond with continuity, care, and less repetition.**

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/API-FastAPI-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Memory](https://img.shields.io/badge/Memory-Hindsight-6758F5)](https://github.com/vectorize-io/hindsight)
[![LLM](https://img.shields.io/badge/LLM-Groq%20%7C%20OpenAI--compatible-F55036)](https://groq.com/)

</div>

---

## 💭 The idea

Support conversations often start with a familiar question: *“Can you remind us what happened last time?”*

MemoryDesk explores a better workflow. It gives a support agent a customer-specific context layer that can recall relevant details from earlier tickets, use them while drafting a reply, and make the context visible to the agent. The agent can inspect and manage saved memories, and compare a reply with memory enabled against one without it.

The project is an interactive prototype with fictional customer profiles and sample support histories. It demonstrates how persistent, customer-scoped memory can improve support continuity.

## ✨ Explore MemoryDesk

| Workspace feature | What it demonstrates |
|---|---|
| **Customer relationship desk** | Switch between customer accounts and see their current issue, company, and plan. |
| **Context-aware conversation** | Draft replies grounded in relevant history for the selected customer. |
| **Memory signal panel** | See saved-memory counts, past-ticket context, and the context used for a reply. |
| **Controlled comparison** | Compare a first-touch draft with a context-aware draft for the same customer message. |
| **Memory controls** | Seed demo history, pin or edit eligible memories, and clear customer context. |
| **Voice playback** | Listen to assistant messages using browser speech synthesis support. |
| **Guided tour** | Follow an in-product walkthrough of the customer and memory workflow. |

### Demo customers

| Customer | Account | Example context |
|---|---|---|
| **Maria Chen** | Acme Robotics · Pro | Large exports, performance follow-up, and an upcoming board review. |
| **Devon Wright** | Northwind Logistics · Enterprise | Recurring SSO issues and operational urgency during peak shipping. |
| **Priya Iyer** | Iyer Freelance Design · Free | Project limits, CSV exports, and budget-conscious plan questions. |

All names, companies, tickets, and histories included for the demo are fictional.

## 🔁 The memory workflow

```mermaid
flowchart LR
    A[Select a customer] --> B[Read support message]
    B --> C[Recall relevant context<br/>for that customer]
    C --> D[Draft context-aware reply]
    D --> E[Show reply and context trace]
    D --> F[Retain useful conversation details]
    F --> G[(Customer-specific memory bank)]
    G --> C
    H[Memory controls<br/>pin · edit · forget] --> G
    I[Same message with memory off] --> J[First-touch draft]
    E --> K[Compare drafts]
    J --> K
```

MemoryDesk keeps the selected customer's context scoped to that customer. The comparison view makes the impact of recalled context visible; it is a drafting aid, and agents should review replies before sending them.

## 🧱 Built with

- **Frontend:** HTML, CSS, and JavaScript
- **Backend API:** Python, FastAPI, and Uvicorn
- **Request models:** Pydantic
- **Language model:** Groq by default through an OpenAI-compatible client; configurable for compatible providers
- **Long-term memory:** Hindsight integration
- **Local demo state:** JSON-backed demo memories and browser local storage for conversation transcripts

## 🚀 Run it locally

### Requirements

- Python 3.10 or newer
- `pip`

### 1. Clone and install

```bash
git clone https://github.com/disha2345/MemoryDesk.git
cd MemoryDesk

python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Start the app

From the repository root:

```bash
cd backend
uvicorn main:app --reload --port 8000
```

Open [http://localhost:8000](http://localhost:8000).

The app starts in local demo mode without API keys. It includes three fictional accounts and sample support histories. Choose **Seed history** to add a customer's past tickets to the memory panel.

## 🔌 Optional integrations

Copy `.env.example` to `backend/.env` and set the values for the integrations you want to use:

```bash
cp .env.example backend/.env
```

- **Generated replies:** Set `GROQ_API_KEY`; `GROQ_MODEL` can select the model.
- **Hindsight memory service:** Set `HINDSIGHT_BASE_URL` to a reachable Hindsight service. Add `HINDSIGHT_API_KEY` when required by that service.
- **Hindsight model calls:** The environment template includes provider and model settings used by Hindsight. Supply credentials for the configured provider.

Restart the backend after changing environment variables. Never commit real credentials or private keys.

## 🗂️ Repository layout

```text
MemoryDesk/
├── backend/
│   ├── main.py                 # FastAPI application and workspace routes
│   ├── hindsight_memory.py     # Customer-scoped recall and memory operations
│   ├── llm.py                  # Model-provider client and reply drafting
│   ├── models.py               # API request and response models
│   ├── seed_data.py            # Fictional customer and ticket history
│   ├── customers.json          # Demo customer records
│   └── tests/                  # Backend tests
├── frontend/
│   ├── index.html              # Workspace structure
│   ├── style.css               # Responsive interface
│   ├── speech.css              # Voice playback styles
│   └── app.js                  # Customer, chat, and memory interactions
├── .env.example                # Optional integration settings
├── demo_script.md              # Guided demonstration
└── requirements.txt
```

## 🎬 Suggested demo

1. Open MemoryDesk and choose **Maria Chen**.
2. Select **Seed history** to load the fictional support timeline.
3. Ask a follow-up about the large export or board review.
4. Review the reply draft and context trace in the memory panel.
5. Open **Compare** to see the same message handled with and without customer memory.
6. Switch to another customer and observe that the account context changes.

## 🛡️ Prototype and privacy note

MemoryDesk is a demonstration project, not a production customer-support system. The included records are fictional. Before using real customer data, add appropriate authentication, authorization, retention policies, encryption, audit controls, and operational safeguards for the deployment environment. Review AI-generated drafts before using them.

## 🤝 Contributing

Ideas and improvements are welcome. Open an issue to discuss a larger change, then submit a pull request with a concise description of what changed.

## 📄 License

This repository does not currently specify a license. Until one is added, usage and redistribution permissions have not been granted.
