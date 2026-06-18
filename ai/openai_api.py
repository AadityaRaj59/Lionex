from openai import OpenAI
from dotenv import load_dotenv
from pathlib import Path
import os
import traceback

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(
    BASE_DIR / ".env"
)

MYAI_CLIENT = OpenAI(
    base_url="https://models.github.ai/inference",
    api_key=os.getenv("MYAI_TOKEN")
)

CITIZEN_CLIENT = OpenAI(
    base_url="https://models.github.ai/inference",
    api_key=os.getenv("CITIZEN_TOKEN")
)

DEFAULT_MODEL = "gpt-4o"


def ask_model(
    prompt,
    model_name=DEFAULT_MODEL,
    source="myai",
    system_prompt="You are Lionex AI."
):

    try:

        client = (
            MYAI_CLIENT
            if source == "myai"
            else CITIZEN_CLIENT
        )

        response = client.chat.completions.create(

            model=model_name,

            messages=[
                {
                    "role": "system",
                    "content": system_prompt
                },
                {
                    "role": "user",
                    "content": str(prompt)
                }
            ],

            max_tokens=1000
        )

        if (
            not response
            or not response.choices
        ):
            return (
                "⚠️ No response received."
            )

        message = (
            response
            .choices[0]
            .message
            .content
        )

        if not message:
            return (
                "⚠️ Empty response."
            )

        return message

    except Exception as e:

        print(
            "\n===== AI ERROR ====="
        )

        print(e)

        traceback.print_exc()

        print(
            "====================\n"
        )

        return (
            "⚠️ Lionex AI is temporarily unavailable."
        )


def ask_myai(
    prompt,
    model=DEFAULT_MODEL
):

    return ask_model(
        prompt=prompt,
        model_name=model,
        source="myai"
    )


def ask_citizen(
    prompt,
    model=DEFAULT_MODEL
):

    return ask_model(
        prompt=prompt,
        model_name=model,
        source="citizen"
    )
