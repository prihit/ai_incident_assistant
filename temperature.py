import ollama

model = 'llama3.2:3b'
system_prompt = """ You are a senior Python backend engineer. Analyze production incidents. Be texhnically accurate. If you don't have enough information,clearly mention what is unknown."""
user_prompt = """ Our Django API intermittently returns HTTP 400 for the same request payload. List the 3 most likely causes."""

def ask_llm(temp):
    response = ollama.chat(
        model=model,
        messages=[{
            "role": "system",
            "content": system_prompt
        },
        {
            "role": "user",
            "content": user_prompt
        }
        ],
        options={
            "temperature": temp
        }
    )
    print(f"\nTemperature: {temp}")
    print(response.message.content)

    print("\n Token Stats")
    print("Input Tokens:", response.prompt_eval_count)
    print("Output Tokens:", response.eval_count)

ask_llm(0.1)
ask_llm(0.9)