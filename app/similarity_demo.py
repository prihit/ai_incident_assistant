import ollama
import numpy as np

client = ollama.Client()

incident_1 = "Django API intermittently returns HTTP 400"
incident_2 = "Ticket creation endpoint randomly rejects requests"
incident_3 = "Profile photo not showing properly on application"

def get_embedding(text):
    response = client.embed(model="nomic-embed-text", input=text)
    return np.array(response["embeddings"][0])

def cosine_similarity(vector_a, vector_b):
    return np.dot(vector_a,vector_b)/(np.linalg.norm(vector_a)*np.linalg.norm(vector_b))

embedding_1 = get_embedding(incident_1)
embedding_2 = get_embedding(incident_2)
embedding_3 = get_embedding(incident_3)

print("I1 vs I2:", cosine_similarity(embedding_1,embedding_2))
print("I1 vs I3:", cosine_similarity(embedding_1,embedding_3))
print("I2 vs I3:", cosine_similarity(embedding_2,embedding_3))
