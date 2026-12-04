import ollama
from pydantic import BaseModel
from typing import Literal

class PossibleCause(BaseModel):
    cause: str
    reasoning: str
    confidence: Literal["LOW", "MEDIUM", "HIGH"]

class InvestigationStep(BaseModel):
    step: str
    purpose: str

class IncidentAnalysis(BaseModel):
    incident_type: Literal["API_VALIDATION", "DATABASE", "NETWORK", "APPLICATION", "UNKNOWN"]
    severity: Literal["LOW", "MEDIUM", "HIGH", "CRITICAL"]
    summary: str
    possible_causes: list[PossibleCause]
    investigation_steps: list[InvestigationStep]
    evidence_available: bool
    requires_investigation: bool

System_prompt = """
You are an experienced production incident analyst. Analyze the supplied incident.
Important rules:
1. Do not invent evidence.
2. Distinguish facts from hypothesis.
3. Do not claim a root cause without evidence.
4. Recommend practical debugging steps.
5. If information is insufficient, mention it."""

incident = """Our Django API intermittently returns HTTP 400 for the same request payload. The issue occurs only sometimes. We don't currently have detailed validation logs."""

response = ollama.chat(model="llama3.2:3b",
                       messages=[{
                           "role": "system",
                           "context": System_prompt
                       },
                       {
                           "role":"user",
                           "context": incident
                       }],
                       format=IncidentAnalysis.model_json_schema(),
                       options={
                           "temperature": 0.1
                       })
print(response.message.content)
analysis = IncidentAnalysis.model_validate({
    "incident_type": "UNKNOWN",
    "severity": "URGENT",
    "summary": "No information available",
    "possible_causes": [],
    "investigation_steps": [],
    "evidence_available": False,
    "requires_investigation": True
})
analysis = IncidentAnalysis.model_validate_json(response.message.content)
print("\nIcident Type:", analysis.incident_type)
print(analysis)
print("Token Count:", response.prompt_eval_count, response.eval_count)