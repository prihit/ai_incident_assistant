
import logging

from rq import Retry

from app.database import get_db_connection
from app.jobs.queue import incident_queue
from app.jobs.tasks import process_incident_job


logger = logging.getLogger(__name__)


def dispatch_outbox_events():

    connection = get_db_connection()

    try:

        with connection.cursor() as cursor:

            cursor.execute(
                """
                SELECT id, job_id
                FROM incident_job_outbox
                WHERE published_at IS NULL
                ORDER BY id
                LIMIT 50
                FOR UPDATE SKIP LOCKED
                """
            )

            events = cursor.fetchall()

            for event_id, job_id in events:

                incident_queue.enqueue(
                    process_incident_job,
                    str(job_id),
                    job_timeout=180,
                    retry=Retry(
                        max=2,
                        interval=[10, 30]
                    )
                )

                cursor.execute(
                    """
                    UPDATE incident_job_outbox
                    SET published_at = CURRENT_TIMESTAMP
                    WHERE id = %s
                    """,
                    (event_id,)
                )

                logger.info(
                    "Outbox event %s dispatched for job %s",
                    event_id,
                    job_id,
                    extra={
                        "job_id": str(job_id),
                        "correlation_id": str(job_id)
                    }
                )

        connection.commit()

        logger.info(
            "Dispatched %s outbox events",
            len(events)
        )

    except Exception:

        connection.rollback()

        logger.exception(
            "Outbox dispatch failed"
        )

        raise

    finally:
        connection.close()
