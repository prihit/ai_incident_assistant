
import psycopg2

from app.services.llm_service import LLMService
from app.services.vector_search_service import VectorSearchService
from app.services.rag_service import IncidentRAGService
from app.prompts.incident import get_incident_prompt, EVIDENCE_GROUNDING_RULES


# Initialize LLM
llm_service = LLMService()

# Initialize database and vector search
try:
    conn = psycopg2.connect(
        host="localhost",
        database="postgres",
        user="postgres",
        port=5432
    )

    vector_search_service = VectorSearchService(conn)

except psycopg2.Error as exc:
    print("Database unavailable:", exc)
    conn = None
    vector_search_service = None


# Initialize RAG service
rag_service = IncidentRAGService(
    vector_search_service=vector_search_service,
    llm_service=llm_service,
    similarity_threshold=0.60
)

incident = "The application is slow."
# incident = (
#   """ PostgreSQL connections are exhausted.

# Application logs show:
# FATAL: remaining connection slots are reserved
# for roles with the SUPERUSER attribute.

# The application has 200 active users.
# The payment and reporting APIs are both unavailable.""")

try:
    result = rag_service.analyze_incident(
        incident=incident,
        system_prompt=get_incident_prompt("v2") + EVIDENCE_GROUNDING_RULES
    )

    print("\nRetrieval status:", result["retrieval_status"])
    print("Historical context used:", result["historical_context_used"])

    print("\nMatched incidents:")
    for item in result["matched_incidents"]:
        print(item)

    print("\nLLM Analysis:")
    print(result["analysis"].model_dump_json(indent=2))

finally:
    if conn is not None:
        conn.close()
