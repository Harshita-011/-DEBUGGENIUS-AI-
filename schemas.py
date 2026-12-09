from pydantic import BaseModel, Field
from typing import Optional, Literal

Language = Literal["python", "javascript", "typescript", "c", "cpp", "java", "html", "css", "php"]

class CodeRequest(BaseModel):
    code: str = Field(max_length=50000)
    language: Language = "python"
    version: str = "Original"

class ProposalRequest(CodeRequest):
    modes: list[str] = []
    issue_ids: list[str] = []

class ApplyRequest(BaseModel):
    code: str
    language: Language = "python"
    version: str = "Original"
    operation: str = "edit"

class AssistantRequest(BaseModel):
    question: str
    code: str = ""
    language: Language = "python"
    analysis: dict = {}
