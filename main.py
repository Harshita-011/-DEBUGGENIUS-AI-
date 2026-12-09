from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
from .schemas import CodeRequest, ProposalRequest, ApplyRequest, AssistantRequest
from .analyzer import analyze, metrics
from .ai_service import propose
from .db import init_db, add_history, get_history

load_dotenv()
app = FastAPI(title="DebugGenius AI API", version="1.0.0", description="Code analysis, approval-based proposals, metrics, and history.")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173","http://127.0.0.1:5173"], allow_methods=["*"], allow_headers=["*"])

@app.on_event("startup")
def startup(): init_db()

def validate_code(code):
    if len(code) > 50000: raise HTTPException(413, "Code exceeds the 50,000 character limit.")

@app.get("/api/health")
def health(): return {"status":"ok","execution":"disabled by default","ai_configured": bool(__import__("os").getenv("LLM_API_KEY"))}

@app.post("/api/analyze")
def analyze_code(req: CodeRequest):
    validate_code(req.code)
    result = analyze(req.code, req.language)
    result["analysis_mode"] = "static/heuristic"
    result["verification_status"] = "Unverified"
    return result

@app.post("/api/fix/preview")
async def fix_preview(req: ProposalRequest):
    validate_code(req.code)
    analysis = analyze(req.code, req.language)
    result = await propose("Propose a minimal bug fix for the identified issues. Do not change unrelated code.", req.code, req.language, {"issues": analysis["issues"], "requested_issue_ids": req.issue_ids})
    result["analysis"] = analysis
    result["preview_only"] = True
    return result

@app.post("/api/optimize/preview")
async def optimize_preview(req: ProposalRequest):
    validate_code(req.code)
    if not req.modes: raise HTTPException(400, "Choose at least one optimization mode.")
    result = await propose("Optimize the code for these user-approved modes: " + ", ".join(req.modes) + ". Preserve behavior and safety.", req.code, req.language, {"modes": req.modes})
    result["metrics"] = metrics(req.code, result["proposed_code"])
    result["preview_only"] = True
    return result

@app.post("/api/fix/verify")
@app.post("/api/optimize/verify")
def verify(req: CodeRequest):
    validate_code(req.code)
    analysis = analyze(req.code, req.language)
    # No untrusted code is executed by this API. Static parse checks are not full tests.
    status = "Partially Verified" if req.language == "python" and not any(i["category"] == "Syntax" for i in analysis["issues"]) else "Unverified"
    return {"verification_status": status, "tests_total": 0, "tests_passed": 0, "tests_failed": 0,
            "pass_percent": 0, "execution_performed": False, "message": "No program was executed. Static checks are not a substitute for tests.", "analysis": analysis}

@app.post("/api/fix/apply")
@app.post("/api/optimize/apply")
def apply(req: ApplyRequest):
    validate_code(req.code)
    mid = metrics("", req.code)
    hid = add_history(req.language, req.operation, f"User-approved {req.operation}", "", req.code, mid)
    return {"applied": True, "code": req.code, "history_id": hid, "message": "Approved version recorded. The client retains the original version separately."}

@app.post("/api/tests/run")
def run_tests(req: CodeRequest):
    validate_code(req.code)
    analysis = analyze(req.code, req.language)
    syntax = [i for i in analysis["issues"] if i["category"] == "Syntax"]
    return {"verification_status": "Failed" if syntax else "Unverified", "tests_total": 0,
            "tests_passed": 0, "tests_failed": len(syntax), "pass_percent": 0,
            "execution_performed": False,
            "message": "Secure execution sandbox is not configured; no code was executed.",
            "static_findings": syntax}

@app.get("/api/history")
def history(): return {"items": get_history()}

@app.post("/api/restore")
def restore(req: CodeRequest):
    validate_code(req.code)
    return {"restored_code": req.code, "message": "Original code returned to the client unchanged."}

@app.post("/api/assistant")
async def assistant(req: AssistantRequest):
    validate_code(req.code)
    result = await propose("Answer the user's question clearly and concisely: " + req.question, req.code, req.language, req.analysis)
    return {"answer": result.get("explanation", ""), "mode": result.get("mode", "demo"), "proposed_code": result.get("proposed_code", req.code)}
