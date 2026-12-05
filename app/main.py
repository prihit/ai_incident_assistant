import uuid, time, logging


from fastapi import FastAPI, Request
from starlette.middleware.base import BaseHTTPMiddleware
from app.monitoring.metrics import metrics
from app.api.routes import router
from app.api.jobs import router as job_router

from app.logging_config import configure_logging

configure_logging()

logger = logging.getLogger(__name__)

class RequestMonitoringMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        request_id = str(uuid.uuid4())
        request.state.request_id = request_id
        start_time = time.perf_counter()
        try:
            response = await call_next(request)
            response.headers["X-Request-ID"] = request_id
            return response
        finally:
            duration = time.perf_counter() - start_time
            metrics.record("request_latency", duration)
            logger.info('Request completed | id=%s | method=%s | path=%s | duration=%.3fs', request_id, request.method, request.url.path, duration)

        return await super().dispatch(request, call_next)

app = FastAPI(title="AI Incident Management Assistant", description="AI-powered production incident analysis", version="1.0.0")
app.include_router(router, prefix="/api")
app.include_router(job_router)
app.add_middleware(RequestMonitoringMiddleware)
@app.get("/health")
def health_check():
    return {"status": "healthy"}

@app.get("/internal/metrics")
def get_metrics():
    return metrics.get_summary()