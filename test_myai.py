from openai import OpenAI
from dotenv import load_dotenv
from pathlib import Path
import os
import traceback

BASE_DIR = Path(__file__).resolve().parent

load_dotenv(BASE_DIR / ".env")

TOKEN = os.getenv("CHATANYWHERE_TOKEN")

print("\n============================")
print("CHATANYWHERE TEST")
print("============================")

if not TOKEN:
    print("❌ CHATANYWHERE_TOKEN not found")
    exit()

print("✅ Token Found")

try:

    client = OpenAI(
        base_url="https://api.chatanywhere.tech/v1",
        api_key=TOKEN
    )

    response = client.chat.completions.create(

        model="gpt-4o",

        messages=[
            {
                "role": "user",
                "content": "Reply ONLY with: CHATANYWHERE WORKING"
            }
        ],

        max_tokens=20
    )

    print("\n✅ SUCCESS\n")

    print(
        response
        .choices[0]
        .message
        .content
    )

except Exception as e:

    print("\n❌ FAILED\n")

    print(type(e).__name__)

    print(e)

    traceback.print_exc()
