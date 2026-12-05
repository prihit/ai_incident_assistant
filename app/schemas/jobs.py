from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel

JobStatus = Literal["PENDING", "PROCESSING", "EXISTING", "COMPLETED", "FAILED"]

class JobAccepted(BaseModel):
    job_id: UUID
    status: JobStatus
    message: str

class JobStatusResponse(BaseModel):
    job_id: UUID
    status: JobStatus
    result: dict[str, Any] | None = None
    error_message: str | None = None
    created_at: datetime
    started_at: datetime | None = None
    completed_at: datetime | None = None