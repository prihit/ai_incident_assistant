import ollama
import psycopg2
from pgvector.psycopg2 import register_vector

client = ollama.Client()

conn = psycopg2.connect(host="localhost",database="postgres", user="postgres", port=5432)
register_vector(conn)

incidents = [
    {
        "description": "Django API intermittently returns HTTP 400",
        "resolution": "Investigate serializer validation errors and request payload differences."
    },
    {
        "description": "Ticket creation endpoint randomly rejects requests",
        "resolution": "Compare successful and failed payloads and inspect business validation."
    },
    {
        "description": "PostgreSQL connection pool exhausted",
        "resolution": "Inspect connection usage and identify long-running transactions."
    }
]

def get_embedding(text):
    response = client.embed(model="nomic-embed-text", input=text)
    return response["embeddings"][0]

try:
    with conn.cursor() as cursor:
        for incident in incidents:
            embedding = get_embedding(incident["description"])
            cursor.execute(""" Insert into ai_incidents(description, resolution, embedding, embedding_model) values (%s, %s, %s, %s)""", (incident["description"], incident["resolution"], embedding, "nomic-embed-text"))
    conn.commit()
    print("incidents added succesfully")
except Exception:
    conn.rollback()
    raise

finally:
    conn.close()
