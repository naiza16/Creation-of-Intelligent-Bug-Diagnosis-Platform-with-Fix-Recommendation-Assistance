"""AI assistant endpoints: ask about a bug report, and suggest a code change.

Add to your FastAPI app (main.py):
    from assistant import router as assistant_router
    app.include_router(assistant_router)

Then connect your language model inside ask_llm() below.
"""
import json
import logging
import re

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/ai", tags=["assistant"])


def ask_llm(system: str, prompt: str) -> str:
    """CONNECT YOUR LANGUAGE MODEL HERE.

    Send `system` and `prompt` to the model you already use for your agents,
    and return its answer as plain text.
    """
    raise NotImplementedError("Connect your language model inside ask_llm() in assistant.py")


class ChatBody(BaseModel):
    question: str = Field(..., min_length=1, max_length=1000)
    report: dict


class CodeChangeBody(BaseModel):
    source_code: str = Field(..., min_length=1, max_length=20000)
    report: dict


def _report_text(report: dict) -> str:
    return json.dumps(report, ensure_ascii=False, default=str)[:12000]


def _call(system: str, prompt: str) -> str:
    try:
        return ask_llm(system, prompt)
    except NotImplementedError as exc:
        raise HTTPException(501, str(exc))
    except Exception:
        logger.exception("Language model request failed")
        raise HTTPException(502, "The language model request failed. Please try again.")


@router.post("/chat")
def chat(body: ChatBody):
    system = (
        "You answer questions about ONE bug report. Use only the report provided. "
        "If the report does not contain the answer, say so plainly. "
        "Do not invent code, file names or facts. Keep answers short and clear."
    )
    prompt = f"Bug report (JSON):\n{_report_text(body.report)}\n\nQuestion: {body.question}"
    return {"answer": _call(system, prompt).strip()}


@router.post("/code-change")
def code_change(body: CodeChangeBody):
    system = (
        "You suggest a minimal code fix for a bug. Reply with JSON only, no other text, in this shape: "
        '{"code_before": "...", "code_after": "...", "explanation": "..."}. '
        "code_before must be copied EXACTLY from the pasted source, covering only the lines that change. "
        "code_after is the same lines after the fix. Keep the change as small as possible. "
        "If the pasted source does not contain the problem, return "
        '{"code_before": null, "code_after": null, "explanation": "why not"}.'
    )
    prompt = (
        f"Bug report (JSON):\n{_report_text(body.report)}\n\n"
        f"Pasted source code:\n{body.source_code}\n"
    )
    raw = _call(system, prompt)
    match = re.search(r"\{.*\}", raw, re.DOTALL)
    try:
        data = json.loads(match.group(0)) if match else {}
    except json.JSONDecodeError:
        data = {}
    if not isinstance(data, dict) or "explanation" not in data:
        raise HTTPException(502, "The model returned an unreadable answer. Please try again.")
    before, after = data.get("code_before"), data.get("code_after")
    return {
        "code_before": before,
        "code_after": after,
        "explanation": data.get("explanation", ""),
        "before_matches_source": bool(before) and before.strip() in body.source_code,
    }