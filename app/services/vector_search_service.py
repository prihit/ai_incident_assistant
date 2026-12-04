import ollama, logging, redis
from pgvector.psycopg2 import register_vector
from app.monitoring.metrics import Timer, metrics
from app.cache.embedding_cache import EmbeddingCache
logger = logging.getLogger("incident_assistant")


class VectorSearchService:
    def __init__(self, connection, embedding_model = "nomic-embed-text"):
        self.connection = connection
        self.embedding_model = embedding_model
        self.client = ollama.Client()
        register_vector(self.connection)
        self.embedding_cache = EmbeddingCache()

    def get_embedding(self, text):
        try:
            try:
                cached_embedding = self.embedding_cache.get(text,self.embedding_model)
                if cached_embedding is not None:
                    metrics.record("embedding_cache_hits", 1)
                    return cached_embedding
                metrics.record("embedding_cache_miss", 1)
            except redis.RedisError:
                logger.exception("Redis cache lookup failed")
            with Timer("embedding_latency"):
                response = self.client.embed(model=self.embedding_model,input=text)
                embedding = response["embeddings"][0]
                try:
                    self.embedding_cache.set(text, model=self.embedding_model, embedding=embedding)
                except redis.RedisError:
                    logger.exception("Redis cache storage failed")
                return embedding

        except Exception:
            logger.exception("Embedding generation failed")
            metrics.record("embedding_failures", 1)
            raise

    def search_similar_incidents(self, query, limit=3):
        query_embedding = self.get_embedding(query)
        try:
            with Timer("vector_search_latency"):
                with self.connection.cursor() as cursor:
                    cursor.execute(""" Select id, description, resolution, 1 - (embedding <=> %s::vector) as similarity from ai_incidents
                    order by embedding <=> %s::vector limit %s""",(query_embedding,query_embedding,limit))
                    rows = cursor.fetchall()
            results = [{
                "id": row[0],
                "description": row[1],
                "resolution": row[2],
                "similarity": float(row[3])
            } for row in rows]
            metrics.record("retrieved_incident_count", len(results))
            return results
        except Exception:
            logger.exception("Vector Database search failed")
            metrics.record("vector_search_failures", 1)
            raise

