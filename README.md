# HCP CRM Interaction Rep-Agent (hcp-crm-agent)

> [!TIP]
> **User Guide PDF Manual:**
> A complete, print-ready manual describing how to launch, configure, and use this application is compiled at the root of the repository: [HCP_CRM_User_Guide.pdf](file:///d:/project%20naukri/aivoa/HCP_CRM_User_Guide.pdf).

This is a cleanly decoupled, production-grade full-stack application designed for pharmaceutical field representatives to log and manage interactions with **Healthcare Professionals (HCPs)**. 

The application utilizes a **Python FastAPI** backend hosting a **LangGraph** conversational agent powered by the **Groq API** with an automatic SQLite database fallback and **React (Vite + TypeScript + Redux Toolkit + Tailwind CSS v3.4)** frontend.

---

## Technical Stack & Architecture

### Backend: Python FastAPI & LangGraph
- **API Endpoint:** `/api/run-agent` runs the compiled LangGraph execution graph asynchronously.
- **Workflow State:** Strongly-typed `AgentState` schema using `TypedDict` and `Pydantic` schemas for API validation.
- **Tools:** Exactly 5 specialized tools for pharma CRM workflows:
  1. `log_interaction_tool`: Parses raw rep text notes via the LLM, resolves the HCP against database records, and logs the visit.
  2. `edit_interaction_tool`: Takes an interaction reference and a change description, calculates modified fields, saves updates, and creates change audit trails.
  3. `get_hcp_profile_tool`: Fetches details of the HCP and returns their last 3 logged interaction histories.
  4. `schedule_followup_tool`: Sets follow-up actions and deadlines.
  5. `summarize_interaction_history_tool`: Generates an LLM analysis of sentiment shifts, product discussion trends, and outstanding action items.
- **Memory:** Per-session conversation caching mapped by session ID.
- **Guardrails:** A conditional routing node inside the LangGraph workflow that aborts loops if `step_count >= 20` to prevent infinite loops.
- **Database Engine:** PostgreSQL using SQLAlchemy + Alembic, with a dynamic local fallback to SQLite if PostgreSQL is unreachable (guaranteeing out-of-the-box runnability).

### Frontend: React + Redux Toolkit
- **State Management:** Strict Redux store routing via `hcpsSlice`, `interactionsSlice`, and `chatSlice`.
- **Layout:** Split-screen responsive design:
  - **Left Side (Tabbed Panes):** Chat Assistant (natural language logging) vs. Structured Form (manual form validation logging). Both log records to the same SQL tables.
  - **Right Side:** Real-time **Agent Execution Trace Log** visualizing steps, safety checks, tool metrics, and structured context.
  - **Footer:** Full interactive database table displaying logs and inline descriptions to edit records.
- **Font & Theme:** Google Inter font with deep tailwind-styled slate themes and custom scrollbars.

---

## Repository Structure

```
hcp-crm-agent/
├── docker-compose.yml          # Postgres service setup
├── backend/
│   ├── app/
│   │   ├── main.py            # FastAPI entrypoint, routing, CORS, exception handling
│   │   ├── database.py        # SQLAlchemy session & base setup
│   │   ├── models.py          # SQLAlchemy models (HCP, Interaction, AuditLog)
│   │   ├── schemas.py         # Pydantic validation schemas
│   │   ├── agent.py           # LangGraph workflow, nodes, and loop guards
│   │   ├── state.py           # LangGraph AgentState TypedDict schema
│   │   ├── tools.py           # The 5 specialized CRM tools
│   │   ├── memory.py          # Session memory cache manager
│   │   └── config.py          # Groq configuration settings
│   ├── alembic/               # Alembic database migrations
│   ├── requirements.txt       # Python packages
│   └── .env                   # Configuration settings & API keys
├── frontend/
│   ├── src/
│   │   ├── app/store.ts       # Redux Toolkit store setup
│   │   ├── features/          # Redux slices (chat, hcps, interactions)
│   │   ├── components/        # UI components (ChatPanel, StructuredForm, TraceLog, HistoryTable)
│   │   ├── App.tsx            # Main layout wrapper
│   │   ├── index.css          # Core CSS and Inter font
│   │   └── main.tsx           # React mounting
│   ├── package.json
│   ├── tailwind.config.js     # Tailwind v3.4 setup
│   └── vite.config.ts         # Vite bundler options
└── README.md                  # This documentation file
```

---

## Getting Started & Installation

### Prerequisites
1. **Python 3.10+** (with `pip` and `venv`)
2. **Node.js v18+** (with `npm`)
3. **Docker Desktop** (optional, for local PostgreSQL testing)

---

### Step-by-Step Installation

#### 1. Setup Backend Environment

Open a terminal at the root of the repository:

```bash
# Navigate to backend directory
cd backend

# Create a virtual environment
python -m venv .venv

# Activate the virtual environment
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

Verify your environment configuration file `.env` is created in the `backend/` directory:
```env
# Groq LLM API Key (Replace with your own if needed)
GROQ_API_KEY=YOUR_GROQ_API_KEY_HERE
GROQ_MODEL=gemma2-9b-it

# Database connection
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/hcp_crm
SQLITE_FALLBACK_URL=sqlite:///./hcp_crm.db
```

#### 2. Start the Database

**Option A: PostgreSQL via Docker (Recommended)**
```bash
# From the repository root directory
docker-compose up -d
```

**Option B: SQLite Fallback (No installation required)**
If you do not have Docker or PostgreSQL running, the backend automatically detects this on launch, outputs a console warning, and creates a local SQLite file (`hcp_crm.db`) inside the `backend` folder. **Everything will function identically.**

#### 3. Run Database Migrations
Apply schemas to your database:
```bash
# Inside the backend directory
alembic upgrade head
```
*(The startup routine will also automatically run table initializations and seed mock HCP entries: Dr. Jane Smith, Dr. Robert Chen, and Dr. Sarah Jenkins).*

#### 4. Setup Frontend Environment

Open a new terminal at the root of the repository:

```bash
# Navigate to frontend directory
cd frontend

# Install node dependencies
npm install
```

---

## Running the Application

### 1. Launch Backend API Server
```bash
# Inside activated virtual environment in backend/
python -m uvicorn backend.app.main:app --port 8000 --reload
```
The backend API is exposed on: `http://localhost:8000`. You can inspect the API swagger documentation on `http://localhost:8000/docs`.

### 2. Launch Frontend Development Server
```bash
# Inside frontend/
npm run dev
```
The React dashboard will be running on: `http://localhost:5173`. Open this URL in your web browser.

---

## Local Testing Guide

### 1. Verification of Seeding
Upon launching the dashboard, the **Logged Interactions Directory** table at the bottom will start empty, but the **HCP Selection Dropdown** in the **Structured Log Form** tab should pre-populate with:
*   Dr. Jane Smith (Cardiology - Johns Hopkins Hospital)
*   Dr. Robert Chen (Oncology - Mayo Clinic)
*   Dr. Sarah Jenkins (Pediatrics - Boston Children's Hospital)

### 2. Conversational Logging (Chat Panel)
1. In the **AI Agent Assistant** tab, select the **Log New Visit** quick starter or type:
   > *"Log an in-person visit with Dr. Jane Smith. Discussed Nexium and left some samples. Sentiment was positive and next steps are to email study reports next Monday."*
2. Click Send.
3. Observe the **Agent Execution Trace Log** on the right side:
   - The step counter will increment.
   - It will log: `Trace: Invoking tool 'log_interaction' with arguments...`
   - It will resolve Dr. Jane Smith automatically.
   - The JSON Memory State will populate.
4. Check the **Logged Interactions Directory** table below — a new row will be created with the extracted products, samples, and positive sentiment.

### 3. Record Edits via LLM
1. Click the **Edit** button (pencil icon) on a row in the Interactions Directory table.
2. In the inline input box that expands, describe your modification, for example:
   > *"Change the sentiment to Neutral and add 'Provide pediatric brochures' to next steps."*
3. Click Apply.
4. The agent will compare current values, edit columns, and write before/after changes to the **Audit Log**.
5. Click the **History** (clock icon) button on the row to inspect the updated audit trail.
