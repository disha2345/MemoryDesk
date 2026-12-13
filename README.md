# MemoryDesk

A fresh support workspace prototype with three fictional demo accounts, saved customer context, and a working chat flow.

## Run locally

1. Open Terminal in the `MemoryDesk_Working_Model` folder.
2. Create and activate a Python environment:

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

3. Start the app:

   ```bash
   cd backend
   uvicorn main:app --reload --port 8000
   ```

4. Open [http://localhost:8000](http://localhost:8000).

The app starts in local demo mode without API keys. It includes Maria Chen, Devon Wright, and Priya Iyer, with sample ticket history and contextual replies. Choose **Seed history** to add their past tickets to the saved memory panel. Use the **+** button in the customer rail to add accounts and the **×** beside an account to remove it. Account changes are stored in `backend/customers.json`; demo memories are stored in `backend/demo_state.json`; conversation transcripts are stored in this browser. Removing an account permanently deletes its saved memory and this browser's transcript.

## Optional: connect an LLM and Hindsight

Copy `.env.example` to `backend/.env` and add your provider credentials and Hindsight URL. Set `GROQ_API_KEY` to use Groq for generated replies. Set `HINDSIGHT_BASE_URL` when you have a Hindsight service running; otherwise the app uses its local memory store. Keep `.env` private and never commit API keys.

The interface is served by FastAPI from `frontend/`. The initial customer records and sample ticket history live in `backend/seed_data.py`.
