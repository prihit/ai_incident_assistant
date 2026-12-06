
import logging
import time

from app.logging_config import configure_logging
from app.jobs.outbox_dispatcher import dispatch_outbox_events
from app.jobs.recovery import recover_stale_jobs


OUTBOX_INTERVAL = 5
RECOVERY_INTERVAL = 60

logger = logging.getLogger(__name__)


def run_task(task_name, task_function):
    """Execute a scheduled task without terminating the scheduler."""

    try:
        logger.info("Starting scheduled task: %s", task_name)

        result = task_function()

        logger.info(
            "Scheduled task completed: %s | result=%s",
            task_name,
            result
        )

    except Exception:
        logger.exception(
            "Scheduled task failed: %s",
            task_name
        )


def start_scheduler():

    logger.info("Background scheduler started")

    next_outbox_run = time.monotonic()
    next_recovery_run = time.monotonic()

    try:
        while True:

            current_time = time.monotonic()

            if current_time >= next_outbox_run:

                run_task(
                    "outbox_dispatcher",
                    dispatch_outbox_events
                )

                next_outbox_run = (
                    time.monotonic() + OUTBOX_INTERVAL
                )

            if current_time >= next_recovery_run:

                run_task(
                    "stale_job_recovery",
                    recover_stale_jobs
                )

                next_recovery_run = (
                    time.monotonic() + RECOVERY_INTERVAL
                )

            time.sleep(1)

    except KeyboardInterrupt:
        logger.info("Background scheduler stopped")


if __name__ == "__main__":

    configure_logging()
    start_scheduler()
