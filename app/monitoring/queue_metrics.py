
from rq.registry import (
    StartedJobRegistry,
    FinishedJobRegistry,
    FailedJobRegistry
)

from app.jobs.queue import incident_queue


def get_queue_metrics():

    return {
        "queue_name": incident_queue.name,
        "queued_jobs": incident_queue.count,
        "started_jobs": StartedJobRegistry(
            queue=incident_queue
        ).count,
        "finished_jobs": FinishedJobRegistry(
            queue=incident_queue
        ).count,
        "failed_jobs": FailedJobRegistry(
            queue=incident_queue
        ).count
    }
