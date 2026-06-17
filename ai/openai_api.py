from openai import OpenAI
from dotenv import load_dotenv
import os

load_dotenv()

client = OpenAI(
    base_url="https://models.github.ai/inference",
    api_key=os.getenv("GITHUB_TOKEN")
)

def ask_model(prompt, model_name):

    response = client.chat.completions.create(

        model=model_name,

        messages=[
            {
                "role": "system",
                "content": "You are Lionex AI."
            },
            {
                "role": "user",
                "content": prompt
            }
        ],

        temperature=1,
        max_tokens=1000
    )

    return response.choices[0].message.content
