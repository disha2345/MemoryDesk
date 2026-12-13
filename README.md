# MemoryDesk

**Customer support that remembers.** MemoryDesk is an AI support workspace prototype that keeps customer histories available across conversations, so customers can get help without repeating the context they have already shared.

The project includes a polished support dashboard, three fictional demo customers, sample ticket histories, a contextual chat flow, and a panel showing saved customer context. It can run locally in demo mode without API credentials. Optional Groq and Hindsight integrations can provide generated replies and an external long-term memory service.

> This is a project prototype. The included customer profiles and support histories are fictional demo data.

## Features

- Three ready-to-explore demo customers with distinct support histories
- Customer-specific chat and contextual demo replies
- Memory on/off control to compare context-aware and context-free replies
- Saved memory panel and an indicator of context used for the latest reply
- Seed history, clear conversation, and clear saved memories controls
- Responsive dark interface with a warm amber accent
- Local demo memory saved on the server and chat transcripts saved in the browser
- Optional Groq and Hindsight configuration

## Demo customers

| Customer | Company | Plan | Example support context |
| --- | --- | --- | --- |
| Maria Chen | Acme Robotics | Pro | Large data exports, async export performance, and a board review deadline |
| Devon Wright | Northwind Logistics | Enterprise | SAML single sign-on issues and peak shipping season urgency |
| Priya Iyer | Iyer Freelance Design | Free | Project limits, CSV exports, and budget-conscious plan questions |

Select **Seed history** in the app to load the sample tickets into the memory panel. The seed action avoids adding duplicate tickets in local demo mode.

## Tech stack

- **Frontend:** HTML, CSS, and JavaScript
- **Backend:** Python, FastAPI, and Uvicorn
- **AI replies (optional):** Groq through an OpenAI-compatible client
- **Long-term memory (optional):** Hindsight
- **Local demo storage:** JSON file for memories; browser local storage for transcripts

## Run locally

### Requirements

- Python 3.10 or newer
- `pip`

### Install and start

From the repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cd backend
uvicorn main:app --reload --port 8000
```

Open [http://localhost:8000](http://localhost:8000) in your browser.

The app works in local demo mode without API keys. Demo memories are stored in `backend/demo_state.json` and browser conversation transcripts are stored in local storage. Use **Clear all demo memories** to remove the saved demo memories.

## Optional AI and memory integrations

To connect a model provider and Hindsight:

1. Copy `.env.example` to `backend/.env`.
2. Add your provider credentials and service settings.
3. Restart the backend.

Set `GROQ_API_KEY` to generate replies with Groq. Set `HINDSIGHT_BASE_URL` and the matching Hindsight settings to use an external Hindsight service. Without those settings, MemoryDesk uses its local demo memory and deterministic sample replies.

Never commit `backend/.env` or publish API keys.

## Project structure

```text
MemoryDesk_Working_Model/
├── backend/
│   ├── main.py                 # FastAPI routes and local demo mode
│   ├── seed_data.py            # Demo customers and ticket histories
│   ├── hindsight_memory.py     # Hindsight integration
│   ├── llm.py                  # Optional Groq/OpenAI-compatible replies
│   └── models.py               # API request and response models
├── frontend/
│   ├── index.html              # App structure
│   ├── style.css               # Responsive visual design
│   └── app.js                  # Customer, chat, and memory interactions
├── .env.example
├── demo_script.md
└── requirements.txt
```

## Demo flow

1. Start the app and choose a customer.
2. Select **Seed history** to load their past support tickets.
3. Ask a related question in the chat and observe the customer context panel.
4. Turn memory off and send another message to compare the reply without saved context.

## License

No license has been specified yet. Add a `LICENSE` file before granting permissions for others to use, modify, or distribute this project.
