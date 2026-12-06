from uuid import uuid4
import logging
from fastapi import APIRouter, HTTPException, status, Header, Request
from psycopg2.extras import Json

from app.database import get_db_connection
from app.jobs.queue import incident_queue
from app.jobs.tasks import process_incident_job
from app.schemas.incident import IncidentRequest
from app.schemas.jobs import JobStatusResponse, JobAccepted
from rq import Retry

router = APIRouter(prefix="/api", tags=["Incident Jobs"])
logger = logging.getLogger(__name__)


@router.post(
    "/incidents",
    response_model=JobAccepted,
    status_code=status.HTTP_202_ACCEPTED
)
def submit_incident(request: IncidentRequest, http_request: Request, idempotency_key: str | None = Header(default=None, alias="Idempotency-Key")):
    if idempotency_key is not None:
        idempotency_key = idempotency_key.strip()

        if not idempotency_key or len(idempotency_key) > 100:
            raise HTTPException(status_code=400, detail="Invalid Idempotency-Key")

    connection = get_db_connection()

    try:
        job_id = None
        existing_job = False

        with connection.cursor() as cursor:
            request_id = http_request.state.request_id
            # Step 1: Insert the job.
            cursor.execute(
                """
                INSERT INTO incident_analysis_jobs (
                    id,
                    incident_description,
                    status,
                    idempotency_key,
                    request_id
                )
                VALUES (%s, %s, 'PENDING', %s, %s)

                ON CONFLICT (idempotency_key)
                WHERE idempotency_key IS NOT NULL
                DO NOTHING

                RETURNING id
                """,
                (
                    uuid4(),
                    request.description,
                    idempotency_key, request_id
                )
            )

            row = cursor.fetchone()

            if row:
                job_id = row[0]

                # Step 2: Insert the outbox event.
                cursor.execute(
                    """
                    INSERT INTO incident_job_outbox (
                        job_id,
                        event_type
                    )
                    VALUES (%s, 'INCIDENT_ANALYSIS_REQUESTED')
                    """,
                    (job_id,)
                )
                message = "Incident accepted for analysis"
            else:
                # The same idempotency key already exists.
                cursor.execute(
                    """
                    SELECT id
                    FROM incident_analysis_jobs
                    WHERE idempotency_key = %s
                    """,
                    (idempotency_key,)
                )

                existing_row = cursor.fetchone()

                if existing_row is None:
                    raise RuntimeError(
                        "Could not retrieve existing idempotent job"
                    )

                job_id = existing_row[0]
                existing_job = True
                message = "Incident already exists"

        connection.commit()
        logger.info(
            "Incident job accepted",
            extra={
                "request_id": request_id,
                "job_id": str(job_id),
                "correlation_id": str(job_id)
            }
        )
        return JobAccepted(
            job_id=job_id,
            status="EXISTING" if existing_job else "PENDING",
            message=message if message else "Error"
        )

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()



@router.get(
    "/jobs/{job_id}",
    response_model=JobStatusResponse
)
def get_job_status(job_id: str):

    connection = get_db_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT
                    id,
                    status,
                    result,
                    error_message,
                    created_at,
                    started_at,
                    completed_at
                FROM incident_analysis_jobs
                WHERE id = %s
                """,
                (job_id,)
            )

            row = cursor.fetchone()

        if row is None:
            raise HTTPException(
                status_code=404,
                detail="Job not found"
            )

        return JobStatusResponse(
            job_id=row[0],
            status=row[1],
            result=row[2],
            error_message=row[3],
            created_at=row[4],
            started_at=row[5],
            completed_at=row[6]
        )

    finally:
        connection.close()