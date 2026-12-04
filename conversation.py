import ollama

model = "llama3.2:3b"

messages = [
    {
        "role": "system",
        "content": "You are a python backend assistant."
    }
]

def chat(user_input):
    messages.append({
        "role":"user",
        "content": user_input
    })

    response = ollama.chat(model=model, messages=messages)
    assistant_response = response.message.content

    messages.append({
        "role": "assistant",
        "content": assistant_response
    })

    print("\nAssistant:", assistant_response)
    print("Token Count and duration:", response.prompt_eval_count, response.prompt_eval_duration)
    print("Output token", response.eval_count, response.eval_duration)

chat("My application uses Django and PostgreSQL.")
chat("Which database does my application use ?")
chat("Which Python framework am I using?")