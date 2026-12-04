
import ollama
import psycopg2

from pgvector.psycopg2 import register_vector
from app.services.vector_search_service import VectorSearchService

client = ollama.Client()

conn = psycopg2.connect(
    host="localhost",
    database="postgres",
    user="postgres",
    port=5432
)



# register_vector(conn)


# def get_embedding(text):

#     response = client.embed(
#         model="nomic-embed-text",
#         input=text
#     )

#     return response["embeddings"][0]


# def search_similar_incidents(query, limit=3):

#     query_embedding = get_embedding(query)

#     with conn.cursor() as cursor:

#         cursor.execute(
#             """
#             SELECT
#                 id,
#                 description,
#                 resolution,
#                 1 - (embedding <=> %s::vector) AS similarity

#             FROM ai_incidents

#             ORDER BY embedding <=> %s::vector

#             LIMIT %s
#             """,
#             (
#                 query_embedding,
#                 query_embedding,
#                 limit
#             )
#         )

#         return cursor.fetchall()


if __name__ == "__main__":

    query = ("Sheldon is an idiot")
    vector_search = VectorSearchService(conn)
    results = vector_search.search_similar_incidents(query=query)

    print(results)
 

conn.close()
