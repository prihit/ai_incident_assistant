
import logging

from app.database import get_db_connection
from app.logging_config import configure_logging

configure_logging()

logger = logging.getLogger(__name__)


def recover_stale_jobs():

    connection = get_db_connection()

    try:

        with connection.cursor() as cursor:

            cursor.execute(
                """
                WITH stale_jobs AS (
                    UPDATE incident_analysis_jobs
                    SET
                        status = CASE
                            WHEN attempts < 3 THEN 'PENDING'
                            ELSE 'FAILED'
                        END,

                        error_message =
                            'Worker stopped before completing the job',

                        processing_started_at = NULL,

                        completed_at = CASE
                            WHEN attempts >= 3
                            THEN CURRENT_TIMESTAMP
                            ELSE NULL
                        END

                    WHERE status = 'PROCESSING'
                      AND processing_started_at <
                          CURRENT_TIMESTAMP - INTERVAL '4 minutes'

                    RETURNING id, status
                )

                INSERT INTO incident_job_outbox (
                    job_id,
                    event_type
                )

                SELECT
                    id,
                    'INCIDENT_ANALYSIS_REQUESTED'

                FROM stale_jobs
                WHERE status = 'PENDING'

                RETURNING job_id
                """
            )

            recovered_jobs = cursor.fetchall()

        connection.commit()

        logger.info(
            "Recovered %s stale jobs",
            len(recovered_jobs)
        )

        return recovered_jobs

    except Exception:

        connection.rollback()

        logger.exception(
            "Stale job recovery failed"
        )

        raise

    finally:
        connection.close()
