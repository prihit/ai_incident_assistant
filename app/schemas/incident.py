from pydantic import BaseModel, Field
from typing import Literal

class PossibleCause(BaseModel):
    cause: str
    reasoning: str
    confidence: Literal["LOW","MEDIUM","HIGH"]
    evidence_basis: Literal["CURRENT_INCIDENT", "HISTORICAL_REFERENCE","GENERAL_TECHNICAL_KNOWLEDGE"]
    supporting_incident_ids: list[int] = Field(default_factory=list) 

class InvestigationStep(BaseModel):
    step: str
    purpose: str

class IncidentAnalysis(BaseModel):
    incident_type: Literal["API_VALIDATION", "DATABASE", "NETWORK", "APPLICATION", "UNKNOWN"]
    severity: Literal["LOW","MEDIUM","HIGH","CRITICAL"]
    summary: str
    possible_causes: list[PossibleCause]
    investigation_steps: list[InvestigationStep]
    evidence_available: bool
    requires_investigation: bool

class IncidentRequest(BaseModel):
    description: str = Field(min_length = 10, description="Description of the production incident")

