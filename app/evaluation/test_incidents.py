
TEST_INCIDENTS = [
    {
        "description": "Django API intermittently returns HTTP 400",
        "expected_type": "API_VALIDATION",
        "expected_relevant_ids": [1],
        "expected_evidence": False,
        "expected_allowed_reference_ids": [1]
    },
    {
        "description": (
            "PostgreSQL connections are exhausted "
            "and new queries are failing"
        ),
        "expected_type": "DATABASE",
        "expected_relevant_ids": [3],
        "expected_evidence": False,
        "expected_allowed_reference_ids": [3]
    },
    {
        "description": (
            "The application server cannot reach "
            "the external payment gateway"
        ),
        "expected_type": "NETWORK",
        "expected_relevant_ids": [],
        "expected_evidence": False,
        "expected_allowed_reference_ids": []
    }
]
