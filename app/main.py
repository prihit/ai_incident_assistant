import uuid, time, logging

from fastapi.responses import JSONResponse, Response
from fastapi import FastAPI, Request
from starlette.middleware.base import BaseHTTPMiddleware
from app.monitoring.metrics import metrics
from app.monitoring.health import check_database, check_redis, check_scheduler
from app.monitoring.queue_metrics import get_queue_metrics
from app.api.routes import router
from app.api.jobs import router as job_router
from app.monitoring.prometheus_metrics import (
    HTTP_REQUESTS,
    HTTP_REQUEST_DURATION
)
from prometheus_client import generate_latest, CONTENT_TYPE_LATEST
from app.logging_config import configure_logging

configure_logging()

logger = logging.getLogger(__name__)

class RequestMonitoringMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        request_id = str(uuid.uuid4())
        request.state.request_id = request_id
        start_time = time.perf_counter()
        status_code = 500
        try:
            response = await call_next(request)
            status_code = response.status_code
            response.headers["X-Request-ID"] = request_id
            return response
        finally:
            duration = time.perf_counter() - start_time
            route = request.scope.get("route")
            endpoint = getattr(route, "path", "unmatched")
            HTTP_REQUESTS.labels(method=request.method, endpoint=endpoint, status_code=str(status_code)).inc()
            HTTP_REQUEST_DURATION.labels(method=request.method, endpoint=endpoint).observe(duration)
            metrics.record("request_latency", duration)
            logger.info("HTTP request completed", extra={"request_id": request_id,"method": request.method,
                "endpoint": endpoint,"status_code": status_code,"duration_seconds": round(duration, 4)})


app = FastAPI(title="AI Incident Management Assistant", description="AI-powered production incident analysis", version="1.0.0")
app.include_router(router, prefix="/api")
app.include_router(job_router)
app.add_middleware(RequestMonitoringMiddleware)
@app.get("/health")
def liveness_check():
    return {"status": "alive"}

@app.get("/ready")
def readiness_check():
    database = check_database()
    redis = check_redis()
    ready = (database["status"] == "healthy" and redis["status"]== "healthy")
    response = {"status": "ready" if ready else "not_ready",
                "dependencies": {
                    "postgresql": database,
                    "redis": redis
                }}
    return JSONResponse(status_code=200 if ready else 503, content=response)

@app.get("/metrics", include_in_schema=False)
def prometheus_metrics():
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.get("/internal/queue")
def queue_health():
    return get_queue_metrics()

@app.get("/internal/scheduler")
def scheduler_health():
    return check_scheduler()

@app.get("/internal/metrics")
def get_metrics():
    return metrics.get_summary()