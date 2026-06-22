# AI-BOS — AI Business Operating System

> Autonomous AI-powered business platform — generate leads, run campaigns, manage HR, track finances, and analyze performance through natural language commands.

---

## Quick Start

### Step 1 — Add your Gemini API key
```
Open .env and set: GEMINI_API_KEY=your_key_here
Get it free: https://aistudio.google.com/apikey
Model: gemini-2.0-flash
```

### Step 2 — Start databases
```bash
docker-compose up -d postgres redis qdrant
docker run -d -p 8080:8080 searxng/searxng
```

### Step 3 — Start backend
```bash
pip install -r requirements.txt
uvicorn main:app --reload
# Running on http://localhost:8000
# API docs: http://localhost:8000/docs
# Metrics: http://localhost:8000/metrics
```

### Step 4 — Start frontend
```bash
cd frontend
npm install
npm run dev
# Running on http://localhost:3000
```

### Step 5 — Open browser
```
http://localhost:3000
→ Register (creates tenant + account)
→ Login with your tenant ID
→ Go to Command Center
→ Type: "Generate 50 leads for AI SaaS in UK"
→ Watch it execute in real time!
```

### Step 6 — Optional: Start Prometheus + Grafana
```bash
docker-compose up -d prometheus grafana
# Prometheus: http://localhost:9090
# Grafana:    http://localhost:3001 (admin / aibos123)
```

---

## How the data flows

```
You type a command
    ↓
Frontend sends POST /api/v1/commands
    ↓
Backend: Budget check → CEO Brain (Gemini AI) → Rule Engine → Risk Score
    ↓
Tasks created in PostgreSQL (T1, T2, T3)
    ↓
T1 pushed to Redis queue (T2/T3 handled internally by pipeline)
    ↓
Workers execute agents sequentially:
    T1: Research Agent → finds companies (SearXNG or AI-generated)
    T2: Sales Agent    → scores leads HOT/WARM/COLD
    T3: CRM Agent      → stores leads to PostgreSQL
    ↓
WebSocket broadcasts real-time updates to dashboard
    ↓
Dashboard auto-refreshes with new data
    ↓
Audit log records every action forever
```

---

## 8 Business Agents

| Agent | Command Example | What it does |
|---|---|---|
| CEO Agent | Any command | Routes to correct agent via Gemini AI |
| Research Agent | `Generate 50 leads for fintech in India` | Finds companies via SearXNG or AI |
| Sales Agent | (auto) | Scores leads HOT/WARM/COLD |
| CRM Agent | (auto) | Stores scored leads to PostgreSQL |
| Marketing Agent | `Create email campaign for SaaS companies in UK` | Generates campaign copy via Gemini |
| Finance Agent | `What is our monthly budget status?` | Analyzes LLM costs from DB |
| HR Agent | `Update salary of Rohan to 40000` | Processes HR operations |
| Analytics Agent | `Analyze sales performance this week` | Generates insights from real DB data |

---

## Project Structure

```
aibos-full/
├── main.py                        ← FastAPI app entry + WebSocket + AutoScaler
├── .env                           ← All config (API keys, DB URLs)
├── TODO.md                        ← Action items for boss + future roadmap
├── docker-compose.yml             ← All services including Prometheus + Grafana
│
├── core/                          ← CEO Brain, Rule Engine, Risk Validator, Model Registry
├── services/                      ← 8 Business Agents
│   ├── research/agent.py          ← SearXNG + AI-generated companies
│   ├── sales/agent.py             ← HOT/WARM/COLD scoring
│   ├── crm/agent.py               ← PostgreSQL storage
│   ├── marketing/agent.py         ← Gemini campaign creation
│   ├── finance/agent.py           ← Real DB cost analysis
│   ├── hr/agent.py                ← HR operations
│   └── analytics/agent.py        ← Real DB stats + AI insights
│
├── infrastructure/
│   ├── workers/worker_manager.py  ← Sequential pipeline (T1→T2→T3)
│   ├── scaling/auto_scaler.py     ← Auto-scales workers (2-10) based on queue
│   ├── ab_testing/framework.py    ← A/B test AI models
│   ├── websocket/manager.py       ← Real-time WebSocket broadcasts
│   └── task_queue/queue.py        ← Redis Streams queue
│
├── data/                          ← PostgreSQL models + repositories
├── gateway/versioning/            ← All API routes (/api/v1/)
├── observability/
│   ├── metrics/collector.py       ← Prometheus metrics from DB
│   └── cost_monitoring/tracker.py ← LLM cost tracking
│
├── deployments/
│   ├── prometheus/                ← Prometheus config
│   ├── grafana/                   ← Grafana dashboard + provisioning
│   └── k8s/                       ← Kubernetes manifests + deploy.sh
│
└── frontend/                      ← Next.js 15 + Tailwind
    └── src/
        ├── app/                   ← 15 pages (dashboard, command, crm, ...)
        ├── hooks/useWebSocket.ts  ← WebSocket auto-reconnect hook
        ├── components/            ← Sidebar, AppLayout
        ├── lib/api.ts             ← All backend API calls
        ├── store/                 ← Zustand state (auth + tenant)
        └── types/                 ← TypeScript types
```

---

## Tech Stack

| Layer | Technology |
|---|---|
| Backend | FastAPI + Python 3.13 |
| Frontend | Next.js 15 + Tailwind CSS |
| Database | PostgreSQL + SQLAlchemy async |
| Queue | Redis Streams |
| Vector DB | Qdrant |
| AI | Gemini 2.0 Flash |
| Search | SearXNG (self-hosted) |
| Monitoring | Prometheus + Grafana |
| Deployment | Docker Compose + Kubernetes |
| Auth | JWT + Multi-tenancy |
| Real-time | WebSocket |

---

## API Endpoints (19 total)

```
POST /api/v1/commands              ← Submit business command
GET  /api/v1/commands              ← List commands
GET  /api/v1/leads                 ← List leads (HOT/WARM/COLD)
POST /api/v1/leads                 ← Create lead
GET  /api/v1/analytics/dashboard   ← Dashboard stats
GET  /api/v1/costs/summary         ← LLM cost summary
GET  /api/v1/agents                ← Agent status
GET  /api/v1/staging               ← Pending approvals
GET  /api/v1/audit                 ← Audit log
GET  /api/v1/campaigns             ← List campaigns
POST /api/v1/campaigns             ← Create campaign
GET  /api/v1/knowledge             ← Knowledge documents
POST /api/v1/knowledge/upload      ← Upload CEO training doc
DELETE /api/v1/knowledge/{id}      ← Remove document
POST /api/v1/auth/register         ← Register tenant
POST /api/v1/auth/login            ← Login
GET  /api/v1/scaling/status        ← AutoScaler status
GET  /api/v1/ab-testing/stats      ← A/B test results
GET  /metrics                      ← Prometheus metrics
```

---

## Environment Variables (.env)

```env
APP_NAME=AI-BOS
DATABASE_URL=postgresql+asyncpg://postgres:password@localhost:5432/aibos
REDIS_URL=redis://localhost:6379/0
QDRANT_URL=http://localhost:6333
GEMINI_API_KEY=your_gemini_key         ← Get from aistudio.google.com/apikey
JWT_SECRET=your_secret_min_32_chars
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your_email@gmail.com
SMTP_PASSWORD=your_app_password
EMAIL_FROM=your_email@gmail.com
SEARXNG_URL=http://localhost:8080
COST_BUDGET_USD_MONTHLY=50.0
LOG_LEVEL=INFO
```

---

## Testing the API

All endpoints require the `x-tenant-id` header. Use **Swagger UI** to test — not the browser directly.

- **Swagger UI:** `http://localhost:8000/docs` — full interactive API testing with headers
- **Browser:** Only works for simple GET endpoints without required headers
- **curl:** Use for scripted testing (see Swagger UI for auto-generated curl commands)

Quick test URLs (open in browser — no headers needed):
```
http://localhost:8000/api/v1/billing/plans
http://localhost:8000/api/v1/billing/nemoclaw/status
```

All other endpoints → use `http://localhost:8000/docs`

---

## V2 Enterprise Features

| Feature | Description | Status |
|---|---|---|
| NEMOCLAW Governance | Risk scoring + Policy engine + Compliance + Human approval | ✅ Active |
| DAG Task Executor | Parallel task execution for complex workflows | ✅ Active |
| Memory System | Short-term (Redis) + Long-term (PostgreSQL) memory | ✅ Active |
| Billing System | Free/Starter/Pro/Enterprise plans | ✅ Active |
| Stripe Integration | Payment processing ready to activate | ✅ Ready |
| Rate Limiting | Redis sliding window — prevents API abuse | ✅ Active |
| RBAC | Admin/Manager/Agent/Viewer roles | ✅ Active |
| MFA / TOTP | Hard-lock for DELETE/salary commands | ✅ Active |
| Cost Circuit Breaker | Auto-freezes system if budget exceeded | ✅ Active |
| Data Cleaner Agent | Deduplication + email validation before CRM storage | ✅ Active |
| Recursive Learning | Feedback loop — AI learns from conversion data | ✅ Active |
| Human-in-Loop UI | Approve/Reject modal with full workflow | ✅ Active |

---

## Pending Items

See `TODO.md` for:
- Items waiting for boss (API keys, SMTP, deployment)
- Future feature roadmap

---

*Built with ❤️ — AI-BOS v1.0*