# DebugGenius AI

A hackathon-ready full-stack starter implementing the workflows described in the supplied master prompt: code analysis, transparent Issue Score, fix/optimization previews with approval, code-length metrics, version history, and clear demo/verification labels.

## Stack
- Frontend: React + TypeScript + Vite
- Styling: Tailwind CSS
- Editor: Monaco
- Charts: Recharts
- Backend: FastAPI + SQLite
- Optional AI: OpenAI-compatible Chat Completions API configured server-side
- Tests: pytest

## Quick start

### 1) Backend
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --port 8000
```
API docs: http://localhost:8000/docs

### 2) Frontend
In another terminal:
```bash
cd frontend
npm install
npm run dev
```
Open the Vite URL shown in the terminal. The frontend expects the API at `http://localhost:8000`; set `VITE_API_URL` to override.

## AI configuration
Set `LLM_API_KEY`, `LLM_BASE_URL` (OpenAI-compatible `/v1` base URL), and `LLM_MODEL` in `backend/.env`. Without a key, the app uses clearly labeled rule-based demo proposals. Do not put API keys in frontend environment variables.

## Execution safety
This version does **not** execute arbitrary submitted code inside the API process. Run Tests reports static/demo verification unless a separate sandbox service is configured. Do not enable arbitrary execution in production without a hardened container or external execution service (network disabled, CPU/memory/time/output limits, restricted filesystem, process limits, cleanup).

## What works
- Static Python checks and heuristic checks for other languages
- Severity-weighted Issue Score with configurable maximum expected points
- Preview/apply/reject flow for fixes and optimizations; original code is preserved until approval
- Line/character reduction metrics
- Original / Debugged / Optimized version switching and restore
- History stored in SQLite
- AI assistant endpoint (real LLM when configured; safe fallback otherwise)
- Test results explicitly marked Unverified / Partially Verified / Failed / Verified
- Sample code for syntax, logic, off-by-one, runtime, and optimization cases

## Limitations
Heuristic analysis is not a proof of correctness. Issue Score is a risk indicator, not the percentage of bugs. A zero score does not mean bug-free code. LLM suggestions are proposals and must be reviewed. Demo test results are never represented as genuine execution.
