from enum import StrEnum
from pydantic import BaseModel, Field

class Route(StrEnum): INTERNAL = "internal"; EXTERNAL = "external"; DIRECT = "direct"
class Confidence(StrEnum): LOW = "low"; MEDIUM = "medium"; HIGH = "high"
class RoutingDecision(BaseModel):
    route: Route; reason: str = Field(min_length=1, max_length=500); requires_current_information: bool = False; external_fallback_allowed: bool = False
class RelevanceDecision(BaseModel): relevant: bool; reason: str = Field(min_length=1, max_length=500)
class RewriteDecision(BaseModel): rewritten_query: str = Field(min_length=3, max_length=1000); reason: str = Field(min_length=1, max_length=500)
class EvidenceDecision(BaseModel): relevant: bool; reason: str = Field(min_length=1, max_length=500)
class AnswerDraft(BaseModel):
    answer: str = Field(min_length=1, max_length=8000)
    citation_ids: list[str] = Field(default_factory=list, max_length=20)
    confidence: Confidence
    insufficient_evidence: bool = False
