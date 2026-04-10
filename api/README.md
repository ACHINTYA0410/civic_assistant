# 🏛️ Citizen Sathi – AI Civic Assistant
### Multi-Agent System for Indian Government Scheme Guidance

A production-quality **FastAPI + React** full-stack application that uses a **3-agent AI pipeline** to help Indian citizens discover government welfare schemes they are eligible for — and guides them step-by-step on how to apply.

---

## 📁 Project Structure

```
civic_assistant project/
├── frontend/                     ← React + Vite + Tailwind frontend
│   ├── src/
│   │   ├── pages/Index.tsx       ← Main page: form state + API call
│   │   ├── components/
│   │   │   ├── InputForm.tsx     ← Citizen profile input form
│   │   │   ├── ResultsView.tsx   ← Scheme results display
│   │   │   └── SchemeCard.tsx    ← Individual scheme card UI
│   │   └── lib/constants.ts      ← States, categories, genders
│   ├── .env                      ← VITE_API_URL=http://localhost:8000
│   └── package.json
│
└── project/                      ← FastAPI Python backend
    ├── app.py                    ← Entry point; wires the 3 agents
    ├── .env                      ← LLM provider + API keys
    ├── agents/
    │   ├── planner.py            ← Agent 1: Profile normalisation
    │   ├── retriever.py          ← Agent 2: Scheme filtering & ranking
    │   └── advisor.py            ← Agent 3: LLM-powered explanation
    ├── tools/
    │   └── scheme_tool.py        ← Rule-based scoring engine
    ├── data/
    │   └── schemes.json          ← 40 Indian government schemes corpus
    ├── models/schemas.py         ← Pydantic request/response models
    ├── config/settings.py        ← Central config (LLM, paths, limits)
    └── requirements.txt
```

---

## 🏗️ Architecture: How the 3 Agents Work Together

```
User fills form in browser (React)
         │
         │  POST /recommend  { age, income, state, category, gender }
         ▼
┌─────────────────────────────────────────────────────────────┐
│                     FastAPI  app.py                         │
│                                                             │
│   ┌──────────────────┐                                      │
│   │  AGENT 1         │  PLANNER (planner.py)                │
│   │  "Understand"    │                                      │
│   │                  │  • Resolves category aliases          │
│   │  Input:          │    ("farming" → "farmer")            │
│   │  UserProfile     │  • Detects missing critical fields   │
│   │                  │  • Optionally uses LLM to infer      │
│   │  Output:         │    category from context             │
│   │  StructuredProfile│ • Attaches warning flags             │
│   └────────┬─────────┘                                      │
│            │ StructuredProfile                              │
│            ▼                                                │
│   ┌──────────────────┐                                      │
│   │  AGENT 2         │  RETRIEVER (retriever.py)            │
│   │  "Fetch & Rank"  │                                      │
│   │                  │  • Calls scheme_tool.py              │
│   │  Input:          │  • Scores each scheme 0–100          │
│   │  StructuredProfile│   (category 40pts + income 30pts    │
│   │                  │    + age 20pts + state 10pts)        │
│   │  Output:         │  • Hard-filters ineligible schemes   │
│   │  top_schemes +   │  • Falls back to relaxed search      │
│   │  other_schemes   │    if zero results found             │
│   └────────┬─────────┘                                      │
│            │ {top_schemes, other_schemes}                   │
│            ▼                                                │
│   ┌──────────────────┐                                      │
│   │  AGENT 3         │  ADVISOR (advisor.py)                │
│   │  "Explain &      │                                      │
│   │   Guide"         │  • ONLY agent that calls the LLM    │
│   │                  │  • Sends structured prompt to Groq  │
│   │  Input:          │  • Gets back personalised JSON:      │
│   │  Profile +       │     - "reason" per scheme            │
│   │  scheme lists    │     - step-by-step "next_steps"      │
│   │                  │     - overall "reasoning" narrative  │
│   │  Output:         │  • Falls back to rule-based text     │
│   │  Recommendation  │    if LLM call fails                 │
│   │  Response        │                                      │
│   └──────────────────┘                                      │
│                                                             │
└─────────────────────────────────────────────────────────────┘
         │
         │  JSON response
         ▼
React renders ResultsView with scheme cards
```

### Why This 3-Agent Separation?

| Agent | Role | Uses LLM? | Why Separated |
|-------|------|-----------|---------------|
| **Planner** | Input understanding | Optional (category inference only) | Can add NLP/intent detection without touching retrieval or advice logic |
| **Retriever** | Fetch + rank schemes | No — fully deterministic | Can swap to vector DB / semantic search without changing LLM layer |
| **Advisor** | Generate explanations | Yes — **only this agent** | LLM provider can be changed (Groq → OpenAI) without touching data layer |

---

## 🚀 Quick Start

### Terminal 1 — Start the Backend

```powershell
cd "civic_assistant project\project"

# (First time only)
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt

# Start
uvicorn app:app --reload --port 8000
```

✅ Backend ready when you see:
```
INFO | All agents initialised and ready.
INFO:     Uvicorn running on http://127.0.0.1:8000
```

### Terminal 2 — Start the Frontend

```powershell
cd "civic_assistant project\frontend"

# (First time only)
npm install

# Start
npm run dev
```

✅ Frontend ready at **http://localhost:8080**

---

## 📡 API Reference

### `POST /recommend`

**Minimal request:**
```json
{ "age": 22, "income": 250000, "category": "student" }
```

**Full request:**
```json
{
  "age": 22,
  "income": 250000,
  "state": "Tamil Nadu",
  "category": "student",
  "gender": "female",
  "name": "Priya"
}
```

**Valid categories:** `student` · `farmer` · `bpl` · `self_employed` · `senior` · `parent`

**Response:**
```json
{
  "top_schemes": [
    {
      "name": "National Scholarship Portal",
      "benefits": "₹500–₹20,000/year depending on level",
      "reason": "Priya, aged 22, is a student with income ₹2,50,000 — well within the ₹4,50,000 limit.",
      "next_steps": [
        "Visit scholarships.gov.in and register with Aadhaar",
        "Upload Class 12 marksheet and income certificate",
        "Apply before the October deadline"
      ],
      "apply_link": "https://scholarships.gov.in"
    }
  ],
  "other_schemes": [...],
  "reasoning": "As a female student from Tamil Nadu with modest income, Priya qualifies for 5 schemes...",
  "next_steps": ["Keep Aadhaar and income certificate ready", "..."],
  "warnings": []
}
```

### `GET /health`
```json
{ "status": "ok", "llm_provider": "groq" }
```

**Interactive API docs (Swagger):** http://localhost:8000/docs

---

## 📊 Scheme Scoring Algorithm

Each scheme in `data/schemes.json` is scored 0–100 against the user profile:

| Criterion | Points | Logic |
|-----------|--------|-------|
| Category match | 0 or 40 | Exact category match = 40, else 0 |
| Income within limit | 0–30 | Within limit = 30; proportionally lower as income approaches limit |
| Age within range | 0–20 | Within range = 20; scaled by proximity to limits |
| State match | 5–10 | Nationwide scheme = 5; exact state match = 10 |

**Hard filters** (scheme excluded entirely if any of these fail):
- `income > scheme.max_income`
- `age < scheme.min_age` or `age > scheme.max_age`

---

## 🔑 LLM Configuration

Edit `project/.env` to switch providers:

| `LLM_PROVIDER` | Cost | Provider |
|----------------|------|----------|
| `groq` | **Free** | Groq API (llama3-70b-8192) — recommended |
| `mock` | Free | Fully offline rule-based mode — no API key needed |
| `nvidia` | Free tier | NVIDIA NIM (Llama 3.1) |
| `openai` | Paid | GPT-4o-mini |

```env
# project/.env
LLM_PROVIDER=groq
GROQ_API_KEY=gsk_...        # get free key at console.groq.com
GROQ_MODEL=llama3-70b-8192
```

---

## 🗂️ Scheme Corpus (40 Schemes)

| Category | Count | Key Schemes |
|----------|-------|-------------|
| `student` | 8 | PM Scholarship, NSP, PMKVY, DDU-GKY, Post Matric SC Scholarship |
| `farmer` | 6 | PM Kisan, Fasal Bima, Kisan Credit Card, Kisan Maan Dhan |
| `bpl` | 8 | Ayushman Bharat, PMAY-G, PMAY-U, Ujjwala, MGNREGS, PDS |
| `self_employed` | 9 | Mudra, SVANidhi, PMEGP, PMJJBY, PMSBY, Startup Seed Fund |
| `senior` | 4 | NSAP, SCSS, PM Vaya Vandana Yojana, Widow Pension |
| `parent` | 5 | Sukanya Samriddhi, PMMVY, Janani Suraksha, BBBP, Mid-Day Meal |

---

## 🔌 How to Extend

### Add more schemes
Edit `data/schemes.json`. Each scheme needs these fields:
```json
{
  "id": "S041",
  "name": "Scheme Name",
  "category": "student",
  "max_income": 500000,
  "min_age": 18,
  "max_age": 35,
  "state": "all",
  "benefits": "Description of benefits",
  "description": "Detailed description",
  "apply_link": "https://official.gov.in/link",
  "tags": ["tag1", "tag2"]
}
```

### Add a new category
1. Add to `VALID_CATEGORIES` in `agents/planner.py`
2. Add aliases in `CATEGORY_ALIASES`
3. Add matching schemes in `data/schemes.json`

---

## 🛠 Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | React 18 + Vite + TypeScript + Tailwind CSS + shadcn/ui |
| Backend API | FastAPI + Uvicorn |
| Data Validation | Pydantic v2 |
| LLM Integration | LangChain (Groq / NVIDIA / OpenAI) |
| AI Model | Groq FREE tier – llama3-70b-8192 |
| Scheme DB | JSON corpus (40 schemes, easily extensible) |

---

## 🚨 Troubleshooting

| Problem | Fix |
|---------|-----|
| `Unable to connect to server` on frontend | Ensure backend is running on port 8000; check `frontend/.env` has `VITE_API_URL=http://localhost:8000` |
| `uvicorn not recognised` | Activate venv first: `.\venv\Scripts\Activate.ps1` |
| `langchain-core version conflict` | Requirements.txt is already fixed: `langchain-core>=0.3.33,<0.4.0` |
| `GROQ_API_KEY not set` | Add key to `project/.env`, or set `LLM_PROVIDER=mock` for offline mode |
| PowerShell `Activate.ps1` blocked | Run: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` |
