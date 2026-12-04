import ollama
import time
import logging
from ollama import ResponseError
from pydantic import ValidationError
from app.monitoring.metrics import Timer, metrics
from app.schemas.incident import IncidentAnalysis
from threading import BoundedSemaphore

logger = logging.getLogger("incident_assistant")
class LLMService:
    def __init__(self, model: str = "llama3.2:3b", max_retries: int = 3, max_concurrent = 2):
        self.model = model
        self.max_retries = max_retries
        self.client = ollama.Client(timeout = 60)
        self.inference_semaphore = BoundedSemaphore(max_concurrent)

    def analyze_incident(self, incident: str, system_prompt: str) -> IncidentAnalysis:
        for attempt in range(self.max_retries):
            try:
                with Timer("llm_generation_latency"):
                    with self.inference_semaphore:
                        response = self.client.chat(model=self.model, messages=[{"role":"system", "content": system_prompt},{"role":"user", "content":incident}],
                                                    format=IncidentAnalysis.model_json_schema(), options={"temperature": 0.1})
                metrics.record("llm_prompt_tokens", response.prompt_eval_count or 0)
                metrics.record("llm_output_tokens", response.eval_count or 0)
                with Timer("llm_validation_latency"):
                    analysis = IncidentAnalysis.model_validate_json(response.message.content)
                return analysis
            except ResponseError:
                logger.exception("Response Error exception")
                metrics.record("llm response error failed", 1)
                raise
            except ValidationError:
                logger.exception("Validation Error exception")
                metrics.record("llm validation error failed", 1)
                raise
            except Exception:
                logger.exception("llm generation failed exception")
                metrics.record("llm_failures", 1)
                if attempt == self.max_retries-1:
                    raise
                wait_time = 2**attempt
                time.sleep(wait_time)