from fastapi import APIRouter, HTTPException

from app.schemas.incident import IncidentAnalysis, IncidentRequest
import psycopg2
from app.services.llm_service import LLMService
from app.services.rag_service import IncidentRAGService
from app.services.vector_search_service import VectorSearchService
from app.prompts.incident import get_incident_prompt, EVIDENCE_GROUNDING_RULES

INCIDENT_SYSTEM_PROMPT = get_incident_prompt("v2") + EVIDENCE_GROUNDING_RULES

router = APIRouter()
conn = psycopg2.connect(
        host="localhost",
        database="postgres",
        user="postgres",
        port=5432
    )

vector_search_service = VectorSearchService(conn)
llm_service = LLMService()
# vector_service = VectorSearchService()
rag_service = IncidentRAGService(llm_service=llm_service, vector_search_service=vector_search_service, similarity_threshold=0.60)
@router.post("/incidents/analyze") ## response_model=IncidentAnalysis
def analyze_incident(request: IncidentRequest):
    try:
        result = rag_service.analyze_incident(incident=request.description, system_prompt=INCIDENT_SYSTEM_PROMPT)
        return result
    except Exception as exc:
        print(f"Incident analysis failed: {exc}")
        raise HTTPException(status_code=503, detail="Incident analysis service is currently")