import hashlib, json, redis

class EmbeddingCache:
    def __init__(self, redis_url = "redis://localhost:6379/0", ttl=86400):
        self.client = redis.Redis.from_url(redis_url, decode_responses = True)
        self.ttl =ttl

    def generate_key(self, text, model):
        normalized_text = text.strip()
        content = f"{model}:{normalized_text}"
        digest = hashlib.sha256(content.encode("utf-8")).hexdigest()
        return f"embedding:{digest}"

    def get(self, text, model):
        key = self.generate_key(text,model)
        cached_value = self.client.get(key)
        if cached_value is None:
            return None
        return json.loads(cached_value)

    def set(self,text, model, embedding):
        key = self.generate_key(text, model)
        self.client.setex(key, self.ttl, json.dumps(embedding))

        