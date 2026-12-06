
import logging
import sys
import json

class JsonFormatter(logging.Formatter):
    def format(self, record):
        log_data = {"timestamp": self.formatTime(record, "%Y-%m-%dT%H:%M:%S"), "level": record.levelname,
                    "logger": record.name, "message": record.getMessage(), "request_id": getattr(record, "request_id", None),
                    "job_id": getattr(record, "job_id", None), "correlation_id": getattr(record, "correlation_id", None)}
        if record.exc_info:
            log_data["exception"] = self.formatException(record.exc_info)
        return json.dumps(log_data)


def configure_logging():
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())
    logging.basicConfig(
        level=logging.INFO,
        handlers=[
            handler
        ],
        force=True
    )
