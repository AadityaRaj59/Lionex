from openai import OpenAI
from dotenv import load_dotenv
from pathlib import Path
import os

load_dotenv(Path(__file__).resolve().parent / ".env")

client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=os.getenv("OPENROUTER_API_KEY")
)

response = client.chat.completions.create(
    model="openai/gpt-4o",
    messages=[
        {
            "role":"system",
            "content":"You are Rogue, an AI citizen."
        },
        {
            "role":"user",
            "content":"Introduce yourself."
        }
    ],
    max_tokens=100
)

print(response.choices[0].message.content)
