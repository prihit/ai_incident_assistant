import ollama
client = ollama.Client()

incidents = [
    "Django API intermittently returns HTTP 400", "Ticket Creation endpoints randomly rejects requests", "PostgreSQL connection pool exhausted"
]

for incident in incidents:
    response = client.embed(model="nomic-embed-text", input=incident)
    embedding = response["embeddings"][0]

    print("\nIncident", incident)
    print("Vector Dimensions:", len(embedding))
    print("First 5 values:", embedding[:5])