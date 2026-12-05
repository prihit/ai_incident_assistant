
import json
from datetime import datetime, timezone
from pathlib import Path


RESULTS_FILE = Path("evaluation_results.json")


def save_experiment(result):

    experiment = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "prompt_version": result["prompt_version"],
        "model": "llama3.2:3b",
        "temperature": 0.1,
        "classification_accuracy": (
            result["classification_accuracy"]
        ),
        "evidence_accuracy": (
            result["evidence_accuracy"]
        )
    }

    if RESULTS_FILE.exists():
        with RESULTS_FILE.open("r") as file:
            history = json.load(file)
    else:
        history = []

    history.append(experiment)

    with RESULTS_FILE.open("w") as file:
        json.dump(history, file, indent=4)
