import logging
import time
from collections import defaultdict
from threading import Lock

logger = logging.getLogger("incident_assistant")

class MetricsCollector:
    def __init__(self):
        self.metrics = defaultdict(list)
        self.lock = Lock()

    def record(self, name, value):
        with self.lock:
            self.metrics[name].append(value)

    def get_summary(self):
        summary = {}
        with self.lock:
            for name,values in self.metrics.items():
                if not values:
                    continue
                summary[name] = {
                    "count": len(values),
                    "average": sum(values)/ len(values),
                    "minimum": min(values),
                    "maximum": max(values)
                }
        return summary

metrics = MetricsCollector()

class Timer:
    def __init__(self, metric_name):
        self.metric_name = metric_name

    def __enter__(self):
        self.start = time.perf_counter()
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.duration = time.perf_counter() - self.start
        metrics.record(self.metric_name, self.duration)
        logger.info("%s completed in %.3f seconds", self.metric_name, self.duration)