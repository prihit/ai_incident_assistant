import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

client = OpenAI(
    base_url="http://localhost:11434/v1",
    api_key=os.getenv("OPENAI_API_KEY")
)

# MODEL = os.getenv("OPENAI_MODEL")
MODEL = "llama3.2:3b"
user_prompt = """ write a superhero story
"""
try:
    response = client.chat.completions.create(
    model=MODEL,
    messages=[
        {
            "role": "system",
            "content": "You are a movie writer." 
        },
        {
            "role": "user",
            "content": user_prompt
        }
    ]
    )

    print("\nAssistant:")
    print(response.choices[0].message.content)
except Exception as e:
    print("EXCEPTION", e)