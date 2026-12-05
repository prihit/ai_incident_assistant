import logging
import psycopg2

logger = logging.getLogger("incident_assistant")

class IncidentRAGService:
    def __init__(self,llm_service, vector_search_service, similarity_threshold = 0.6):
        self.llm_service = llm_service
        self.vector_search_service = vector_search_service
        self.similarity_threshold = similarity_threshold

    def analyze_incident(self, incident, system_prompt):
        relevant_incidents = []
        retrieval_status = "available"

        if self.vector_search_service is None:
            retrieval_status = "unavailable"
        else:
            try:
                matches = (self.vector_search_service.search_similar_incidents(incident, limit = 3))
                relevant_incidents = [item for item in matches if item["similarity"] >= self.similarity_threshold]
            except psycopg2.Error as exc:
                logger.warning("Historical Retrieval incident Failed %s", exc)
                retrieval_status = "unavailbale"
        if relevant_incidents:
            historical_context = "\n".join(f"""Incident: {item['description']}
                                            Previous resolution: {item['resolution']}
                                            Similarity: {item['similarity']:.3f}""" for item in relevant_incidents)
        else:
            historical_context = "No relevant historical events."
        enriched_incident = f"""New Incident: {incident} Historical Context: {historical_context}
IMPORTANT INSTRUCTIONS:
- Treat historical incidents as reference material, not proof.
- Do not assume their root causes apply to the new incident.
- Separate verified facts from hypotheses.
- Do not claim a root cause without supporting evidence.
- Suggest practical investigation steps."""
        analysis = self.llm_service.analyze_incident(incident=enriched_incident, system_prompt = system_prompt)
        self.validate_historical_references(analysis,relevant_incidents)
        
        return {
            "analysis": analysis,
            "retrieval_status": retrieval_status,
            "historical_context_used": bool(relevant_incidents),
            "matched_incidents": relevant_incidents
        }


    def validate_historical_references(self,analysis,matched_incidents):
        available_ids = {
            incident["id"]
            for incident in matched_incidents
        }

        for cause in analysis.possible_causes:

            referenced_ids = set(
                cause.supporting_incident_ids
            )

            invalid_ids = referenced_ids - available_ids

            if invalid_ids:
                raise ValueError(
                    "LLM referenced unavailable historical "
                    f"incident IDs: {sorted(invalid_ids)}"
                )

            if (
                cause.evidence_basis == "HISTORICAL_REFERENCE"
                and not referenced_ids
            ):
                raise ValueError(
                    "Historical reference requires at least "
                    "one supporting incident ID."
                )

            if (
                cause.evidence_basis != "HISTORICAL_REFERENCE"
                and referenced_ids
            ):
                raise ValueError(
                    "Supporting historical IDs must only be "
                    "provided for HISTORICAL_REFERENCE."
                )
