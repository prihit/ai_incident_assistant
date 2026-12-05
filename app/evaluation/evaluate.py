
import psycopg2

from app.evaluation.experiment_logger import save_experiment
from app.evaluation.test_incidents import TEST_INCIDENTS
from app.services.llm_service import LLMService
from app.services.vector_search_service import VectorSearchService
from app.services.rag_service import IncidentRAGService
from app.prompts.incident import get_incident_prompt, EVIDENCE_GROUNDING_RULES


SIMILARITY_THRESHOLD = 0.60


# def evaluate_retrieval(vector_search_service):

#     total = len(TEST_INCIDENTS)
#     correct = 0

#     print("\n========== RETRIEVAL EVALUATION ==========")

#     for test in TEST_INCIDENTS:

#         results = vector_search_service.search_similar_incidents(
#             test["description"],
#             limit=3
#         )

#         expected_id = test["expected_historical_id"]

#         if expected_id is None:
#             found = not any(
#                 item["similarity"] >= SIMILARITY_THRESHOLD
#                 for item in results
#             )
#         else:
#             found = any(
#                 item["id"] == expected_id
#                 and item["similarity"] >= SIMILARITY_THRESHOLD
#                 for item in results
#             )

#         if found:
#             correct += 1

        

#         print("\nIncident:", test["description"])
#         print("Expected ID:", expected_id)

#         print("Retrieved incidents:")
#         for item in results:
#             print(
#                 f"ID: {item['id']} | "
#                 f"Similarity: {item['similarity']:.4f} | "
#                 f"Description: {item['description']}"
#             )

#         print("Result:", "PASS" if found else "FAIL")

#     accuracy = (correct / total) * 100

#     print("\nRetrieval accuracy:", f"{accuracy:.2f}%")

#     return accuracy

def evaluate_retrieval(vector_search_service):

    threshold = 0.60
    top_k = 3

    total_relevant = 0
    total_retrieved_relevant = 0
    total_retrieved = 0
    false_positive_count = 0
    correct_abstentions = 0

    print("\n========== RETRIEVAL EVALUATION ==========")

    for test in TEST_INCIDENTS:

        expected_ids = set(test["expected_relevant_ids"])

        results = vector_search_service.search_similar_incidents(
            test["description"],
            limit=top_k
        )

        # Apply the same threshold used by the RAG service.
        accepted_results = [
            result for result in results
            if result["similarity"] >= threshold
        ]

        retrieved_ids = {
            result["id"] for result in accepted_results
        }

        relevant_retrieved = retrieved_ids & expected_ids
        false_positives = retrieved_ids - expected_ids

        total_relevant += len(expected_ids)
        total_retrieved_relevant += len(relevant_retrieved)
        total_retrieved += len(retrieved_ids)
        false_positive_count += len(false_positives)

        if not expected_ids and not retrieved_ids:
            correct_abstentions += 1

        print(f"\nIncident: {test['description']}")
        print("Expected relevant IDs:", sorted(expected_ids))
        print("Retrieved IDs:", sorted(retrieved_ids))
        print("Correctly retrieved:", sorted(relevant_retrieved))
        print("False positives:", sorted(false_positives))

    precision = (
        total_retrieved_relevant / total_retrieved
        if total_retrieved else 0
    )

    recall = (
        total_retrieved_relevant / total_relevant
        if total_relevant else 0
    )

    f1 = (
        2 * precision * recall / (precision + recall)
        if precision + recall else 0
    )

    print("\n========== RETRIEVAL METRICS ==========")
    print(f"Precision: {precision * 100:.2f}%")
    print(f"Recall: {recall * 100:.2f}%")
    print(f"F1 Score: {f1 * 100:.2f}%")
    print("False positives:", false_positive_count)
    print("Correct abstentions:", correct_abstentions)

    return {
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "false_positives": false_positive_count,
        "correct_abstentions": correct_abstentions
    }


def evaluate_llm(rag_service, prompt_version):

    total = len(TEST_INCIDENTS)
    correct_type = 0
    correct_evidence = 0
    system_prompt = get_incident_prompt("v2") + EVIDENCE_GROUNDING_RULES
    print("\n========== LLM EVALUATION ==========")

    for test in TEST_INCIDENTS:

        result = rag_service.analyze_incident(
            incident=test["description"],
            system_prompt=system_prompt
        )

        analysis = result["analysis"]
        allowed_ids = set(test["expected_allowed_reference_ids"])

        actual_ids = {
            incident_id
            for cause in analysis.possible_causes
            for incident_id in cause.supporting_incident_ids
        }

        unsupported_ids = actual_ids - allowed_ids

        reference_ok = not unsupported_ids

        print(
            "Reference validation:",
            "PASS" if reference_ok else "FAIL",
            "| Unsupported IDs:",
            sorted(unsupported_ids)
        )
        type_ok = (
            analysis.incident_type == test["expected_type"]
        )

        evidence_ok = (
            analysis.evidence_available
            == test["expected_evidence"]
        )

        correct_type += int(type_ok)
        correct_evidence += int(evidence_ok)

        print("\nIncident:", test["description"])

        print(
            "Classification:",
            "PASS" if type_ok else "FAIL",
            "| Expected:", test["expected_type"],
            "| Actual:", analysis.incident_type
        )
        print(
                "Evidence assessment:",
                "PASS" if evidence_ok else "FAIL",
                "| Expected:", test["expected_evidence"],
                "| Actual:", analysis.evidence_available
            )
        # print(
        #     "Evidence assessment:",
        #     "PASS" if evidence_ok else "FAIL"
        # )

    classification_accuracy = (
        correct_type / total
    ) * 100

    evidence_accuracy = (
        correct_evidence / total
    ) * 100

    print("\nClassification accuracy:",
          f"{classification_accuracy:.2f}%")

    print("Evidence accuracy:",
          f"{evidence_accuracy:.2f}%")

    return {
        "prompt_version": prompt_version,
        "classification_accuracy": classification_accuracy,
        "evidence_accuracy": evidence_accuracy
    }


def main():

    conn = None

    try:
        conn = psycopg2.connect(
            host="localhost",
            database="postgres",
            user="postgres",
            port=5432
        )

        vector_search_service = VectorSearchService(conn)
        llm_service = LLMService()

        rag_service = IncidentRAGService(
            vector_search_service=vector_search_service,
            llm_service=llm_service,
            similarity_threshold=SIMILARITY_THRESHOLD
        )

        # Evaluate retrieval independently
        retrieval_accuracy = evaluate_retrieval(
            vector_search_service
        )

        # Evaluate LLM through the complete RAG pipeline
        # classification_accuracy, evidence_accuracy = (
        #     evaluate_llm(rag_service)
        # )

        # print("\n========== FINAL SUMMARY ==========")
        # print(f"Retrieval accuracy: {retrieval_accuracy:.2f}%")
        # print(
        #     f"Classification accuracy: "
        #     f"{classification_accuracy:.2f}%"
        # )
        # print(f"Evidence accuracy: {evidence_accuracy:.2f}%")
        results = []

        for version in ["v2"]:
            result = evaluate_llm(rag_service, version)
            save_experiment(result)
            results.append(result)

        print("\n========== PROMPT COMPARISON ==========")

        for result in results:
            print(
                result["prompt_version"],
                "| Classification:",
                result["classification_accuracy"],
                "| Evidence:",
                result["evidence_accuracy"]
            )

    finally:
        if conn is not None:
            conn.close()


if __name__ == "__main__":
    main()
