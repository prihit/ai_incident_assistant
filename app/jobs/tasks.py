import logging

from uuid import UUID

from app.database import get_db_connection
from app.services.llm_service import LLMService
from app.services.rag_service import IncidentRAGService
from app.services.vector_search_service import VectorSearchService
from app.prompts.incident import get_incident_prompt, EVIDENCE_GROUNDING_RULES
from psycopg2.extras import Json
from app.logging_config import configure_logging

configure_logging()
logger = logging.getLogger("incident_analysis")


def make_json_serializable(value):
    if hasattr(value, "model_dump"):
        return value.model_dump(mode="json")

    if isinstance(value, dict):
        return {
            key: make_json_serializable(item)
            for key, item in value.items()
        }

    if isinstance(value, (list, tuple)):
        return [
            make_json_serializable(item)
            for item in value
        ]

    return value


def process_incident_job(job_id: str):
    connection = get_db_connection()

    try:
        logger.info(
                        "Starting incident analysis job: %s",
                        job_id
                    )
        with connection.cursor() as cursor:
            cursor.execute("""UPDATE incident_analysis_jobs
                SET status = 'PROCESSING',
                    attempts = attempts + 1,
                    started_at = CURRENT_TIMESTAMP,
                    error_message = NULL
                WHERE id = %s
                  AND status IN ('PENDING', 'FAILED')
                RETURNING incident_description""",(UUID(job_id),))
            row = cursor.fetchone()
            if row is None:
                connection.rollback()
                return
            incident_description = row[0]
        connection.commit()
        logger.info(
                "Running RAG analysis for job: %s",
                job_id
            )
        vector_search_service = VectorSearchService(connection=connection)
        llm_service = LLMService()
        rag_service = IncidentRAGService(vector_search_service=vector_search_service, llm_service=llm_service)
        result = rag_service.analyze_incident(incident=incident_description, system_prompt=get_incident_prompt("v2") + EVIDENCE_GROUNDING_RULES)
        # if hasattr(result, "model_dump"):
        #     result = result.model_dump(mode = "json")
        # elif isinstance(result, dict):
        #     result = {key: (value.model_dump(mode='json') if hasattr(result, "model_dump") else value) for key,value in result.items()}
        result = make_json_serializable(result)
        with connection.cursor() as cursor:
            cursor.execute("""UPDATE incident_analysis_jobs
                SET status = 'COMPLETED',
                    result = %s,
                    completed_at = CURRENT_TIMESTAMP
                WHERE id = %s""", (Json(result), UUID(job_id)))
        logger.info(
            "Incident analysis completed successfully: %s",
            job_id
        )
        connection.commit()

    except Exception as exc:
        connection.rollback()
        logger.exception("Incident analysis job %s failed", job_id)
        with connection.cursor() as cursor:
            cursor.execute("""UPDATE incident_analysis_jobs
                SET status = 'FAILED',
                    error_message = %s,
                    completed_at = CURRENT_TIMESTAMP
                WHERE id = %s""", (str(exc)[:1000], UUID(job_id)))
        connection.commit()
        raise
    finally:
        connection.close()


