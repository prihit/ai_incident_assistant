
import logging
import os
import time

from redis import Redis

from app.database import get_db_connection

logger = logging.getLogger(__name__)


def check_database():
    connection = None

    try:
        start = time.perf_counter()

        connection = get_db_connection()

        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()

        duration = time.perf_counter() - start

        return {
            "status": "healthy",
            "latency_ms": round(duration * 1000, 2)
        }

    except Exception:
        logger.exception("Database health check failed")

        return {
            "status": "unhealthy"
        }

    finally:
        if connection:
            connection.close()


def check_redis():
    redis_client = None

    try:
        start = time.perf_counter()

        redis_client = Redis.from_url(
            os.getenv(
                "REDIS_URL",
                "redis://localhost:6379/0"
            ),
            socket_connect_timeout=2,
            socket_timeout=2
        )

        redis_client.ping()

        duration = time.perf_counter() - start

        return {
            "status": "healthy",
            "latency_ms": round(duration * 1000, 2)
        }

    except Exception:
        logger.exception("Redis health check failed")

        return {
            "status": "unhealthy"
        }

    finally:
        if redis_client:
            redis_client.close()


def check_scheduler():
    redis_client = None

    try:
        redis_client = Redis.from_url(
            os.getenv(
                "REDIS_URL",
                "redis://localhost:6379/0"
            ),
            socket_connect_timeout=2,
            socket_timeout=2
        )

        heartbeat = redis_client.get(
            "incident_assistant:scheduler:heartbeat"
        )

        if heartbeat is None:
            return {"status": "unhealthy"}

        last_seen = float(heartbeat)
        age = time.time() - last_seen

        return {
            "status": (
                "healthy" if age <= 45 else "unhealthy"
            ),
            "last_heartbeat_age_seconds": round(age, 2)
        }

    except Exception:
        logger.exception("Scheduler health check failed")
        return {"status": "unhealthy"}

    finally:
        if redis_client:
            redis_client.close()