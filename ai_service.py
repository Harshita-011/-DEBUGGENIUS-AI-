import os, json, httpx

async def propose(task: str, code: str, language: str, context: dict | None = None) -> dict:
    key = os.getenv("LLM_API_KEY", "").strip()
    base = os.getenv("LLM_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    model = os.getenv("LLM_MODEL", "gpt-4o-mini")
    prompt = f"""You are a careful code review assistant. Task: {task}
Language: {language}
Context: {json.dumps(context or {}, ensure_ascii=False)}
Return ONLY valid JSON with keys: proposed_code (string), explanation (string), changes (array of strings), tradeoffs (array of strings).
Preserve intended behavior, validation, security checks and error handling. Do not claim tests were run.
Code:
```{language}
{code}
```"""
    if not key:
        return {"proposed_code": code, "explanation": "Demo fallback: no LLM_API_KEY is configured, so no AI-generated code was produced. Review the analysis findings and configure an API key for proposals.",
                "changes": [], "tradeoffs": ["This is a fallback response, not an AI-generated proposal."], "mode": "demo"}
    try:
        async with httpx.AsyncClient(timeout=45) as client:
            response = await client.post(f"{base}/chat/completions",
                headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                json={"model": model, "temperature": 0.1, "messages":[{"role":"user","content":prompt}]})
            response.raise_for_status()
            content = response.json()["choices"][0]["message"]["content"]
            content = content.strip().removeprefix("```json").removesuffix("```").strip()
            data = json.loads(content)
            data["mode"] = "ai"
            return data
    except Exception as exc:
        return {"proposed_code": code, "explanation": f"AI service unavailable; no changes proposed. Details: {type(exc).__name__}",
                "changes": [], "tradeoffs": ["Proposal unavailable; code was preserved."], "mode": "fallback"}
