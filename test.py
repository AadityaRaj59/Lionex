from openai import OpenAI
from dotenv import load_dotenv
from pathlib import Path
import os

BASE_DIR = Path(__file__).resolve().parent

load_dotenv(BASE_DIR / ".env")

api_key = os.getenv("OPENROUTER_API_KEY")

print(
    "KEY FOUND:",
    bool(api_key)
)

client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=api_key
)

response = client.chat.completions.create(

    model="openai/gpt-4o",

    messages=[
        {
            "role": "user",
            "content": "Reply only with: OpenRouter GPT-4o working"
        }
    ]

)

print("\nRESPONSE:\n")
print(
    response.choices[0].message.content
)
