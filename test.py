from openai import OpenAI
from dotenv import load_dotenv
from pathlib import Path
import os

load_dotenv(Path(".env"))

client = OpenAI(
    base_url="https://models.github.ai/inference",
    api_key=os.getenv("MYAI_TOKEN")
)

response = client.chat.completions.create(
    model="openai/gpt-4o",
    messages=[
        {
            "role": "user",
            "content": "Hello"
        }
    ]
)

print(
    response.choices[0].message.content
)
