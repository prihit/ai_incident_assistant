
import logging
import time
from uuid import UUID

from psycopg2.extras import Json

from app.database import get_db_connection
from app.services.rag_service import IncidentRAGService
from app.services.llm_service import LLMService
from app.services.vector_search_service import VectorSearchService
from app.prompts.incident import get_incident_prompt, EVIDENCE_GROUNDING_RULES
from app.logging_config import configure_logging

configure_logging()

logger = logging.getLogger(__name__)

MAX_ATTEMPTS = 3


def make_json_serializable(value):
    """
    Recursively convert Pydantic objects and nested
    collections into JSON-serializable Python values.
    """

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
    job_logger = logging.LoggerAdapter(
        logger,
        {
            "request_id": "-",
            "job_id": job_id,
            "correlation_id": job_id,
        }
    )
    try:
        # --------------------------------
        # 1. Atomically claim the job
        # --------------------------------
        logger.info(
                        "Starting incident analysis job: %s",
                        job_id, extra={"job_id": job_id, "correlation_id": job_id}
                    )
        with connection.cursor() as cursor:

            cursor.execute(
                """
                UPDATE incident_analysis_jobs
                SET
                    status = 'PROCESSING',
                    attempts = attempts + 1,
                    started_at = COALESCE(
                        started_at,
                        clock_timestamp()
                    ),
                    processing_started_at = clock_timestamp(),
                    error_message = NULL
                WHERE id = %s
                  AND status IN ('PENDING', 'RETRY_WAIT')
                  AND attempts < %s
                RETURNING incident_description, attempts, request_id
                """,
                (UUID(job_id), MAX_ATTEMPTS)
            )

            row = cursor.fetchone()

        if row is None:
            connection.rollback()

            job_logger.info(
                "Job was not claimed. It may already be processing "
                "or may be in a terminal state."
            )
            return

        incident_description = row[0]
        attempts = row[1]
        request_id = row[2]
        connection.commit()
        job_logger = logging.LoggerAdapter(
            logger,
            {
                "request_id": request_id or "-",
                "job_id": job_id,
                "correlation_id": job_id
            }
        )
        job_logger.info(
            "Job %s started. Attempt %s/%s",
            job_id,
            attempts,
            MAX_ATTEMPTS
        )

        # --------------------------------
        # 2. Execute existing RAG pipeline
        # --------------------------------

        start_time = time.perf_counter()

        vector_search_service = VectorSearchService(
            connection=connection
        )

        llm_service = LLMService()

        rag_service = IncidentRAGService(
            vector_search_service=vector_search_service,
            llm_service=llm_service
        )

        job_logger.info(
            "Starting RAG analysis for job %s",
            job_id
        )

        result = rag_service.analyze_incident(
            incident=incident_description, system_prompt=get_incident_prompt("v2") + EVIDENCE_GROUNDING_RULES
        )

        duration = time.perf_counter() - start_time

        job_logger.info(
            "RAG analysis completed for job %s in %.3f seconds",
            job_id,
            duration
        )
        connection.commit()
        # --------------------------------
        # 3. Convert result for JSONB
        # --------------------------------

        result = make_json_serializable(result)

        # --------------------------------
        # 4. Save result and complete job
        # --------------------------------

        with connection.cursor() as cursor:

            cursor.execute(
                """
                UPDATE incident_analysis_jobs
                SET
                    status = 'COMPLETED',
                    result = %s,
                    completed_at = clock_timestamp(),
                    processing_started_at = NULL,
                    error_message = NULL
                WHERE id = %s
                  AND status = 'PROCESSING'
                """,
                (Json(result), UUID(job_id))
            )

            if cursor.rowcount != 1:
                raise RuntimeError(
                    f"Could not mark job {job_id} as COMPLETED"
                )

        connection.commit()

        job_logger.info(
            "Job %s completed successfully",
            job_id
        )

    except Exception as exc:

        connection.rollback()

        job_logger.exception(
            "Incident analysis job %s failed",
            job_id
        )

        next_status = (
            "RETRY_WAIT"
            if 'attempts' in locals()
            and attempts < MAX_ATTEMPTS
            else "FAILED"
        )

        try:
            with connection.cursor() as cursor:

                cursor.execute(
                    """
                    UPDATE incident_analysis_jobs
                    SET
                        status = %s,
                        error_message = %s,
                        processing_started_at = NULL,
                        completed_at = CASE
                            WHEN %s = 'FAILED'
                            THEN clock_timestamp()
                            ELSE NULL
                        END
                    WHERE id = %s
                      AND status = 'PROCESSING'
                    """,
                    (
                        next_status,
                        str(exc)[:1000],
                        next_status,
                        UUID(job_id)
                    )
                )

            connection.commit()

            job_logger.info(
                "Job %s moved to status %s",
                job_id,
                next_status
            )

        except Exception:
            connection.rollback()

            job_logger.exception(
                "Could not update failure status for job %s",
                job_id
            )

        # RQ needs to receive the exception to retry the job.
        raise

    finally:
        connection.close()
