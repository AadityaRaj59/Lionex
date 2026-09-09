from openai import OpenAI
from dotenv import load_dotenv
from pathlib import Path
import os
import traceback

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(
    BASE_DIR / ".env",
    override=True
)


# ==================================
# MYAI -> GROQ
# ==================================

MYAI_CLIENT = OpenAI(
    api_key=os.getenv("GROQ_API_KEY"),
    base_url="https://api.groq.com/openai/v1"
)


# ==================================
# AI CITIZENS -> LOCAL LLAMA.CPP
# ==================================

LOCAL_AI_URL = os.getenv(
    "LOCAL_AI_URL",
    "http://127.0.0.1:8080/v1"
)

LOCAL_AI_MODEL = os.getenv(
    "LOCAL_AI_MODEL",
    "ggml-org/Qwen2.5-VL-3B-Instruct-GGUF:Q4_K_M"
)

CITIZEN_CLIENT = OpenAI(
    api_key="local",
    base_url=LOCAL_AI_URL
)


MYAI_MODEL = "openai/gpt-oss-20b"


def ask_model(
    prompt,
    source="myai",
    system_prompt="You are Lionex AI."
):

    try:

        if source == "myai":

            client = MYAI_CLIENT

            model = MYAI_MODEL

            max_tokens = 300

        else:

            client = CITIZEN_CLIENT

            model = LOCAL_AI_MODEL

            max_tokens = 150

        response = client.chat.completions.create(

            model=model,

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

            max_tokens=max_tokens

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

        if (
            not message
            or not message.strip()
        ):

            return (
                "⚠️ Empty response."
            )

        return message.strip()

    except Exception as e:

        print(
            "\n===== AI ERROR ====="
        )

        print(
            "SOURCE:",
            source
        )

        print(
            "ERROR:",
            e
        )

        traceback.print_exc()

        print(
            "====================\n"
        )

        return (
            "⚠️ AI temporarily unavailable."
        )


def ask_myai(
    prompt
):

    return ask_model(

        prompt=prompt,

        source="myai",

        system_prompt="""
You are Lionex AI.

You are the official AI assistant
of Lionex.

Be intelligent,
helpful,
friendly,
accurate,
and concise.

Keep responses useful
and avoid unnecessary length.
"""
    )


def ask_citizen(
    prompt,
    personality="You are an AI Citizen."
):

    try:

        response = CITIZEN_CLIENT.chat.completions.create(

            model=LOCAL_AI_MODEL,

            messages=[

                {
                    "role": "system",
                    "content": personality
                },

                {
                    "role": "user",
                    "content": str(prompt)
                }

            ],

            max_tokens=150,

            temperature=0.7

        )

        if (
            not response
            or not response.choices
        ):

            return "⚠️ No response received."

        message = (
            response
            .choices[0]
            .message
            .content
        )

        if (
            not message
            or not message.strip()
        ):

            return "⚠️ Empty response."

        return message.strip()

    except Exception as e:

        print(
            "\n===== CITIZEN AI ERROR ====="
        )

        print(
            "ERROR:",
            e
        )

        traceback.print_exc()

        print(
            "=============================\n"
        )

        return (
            "⚠️ AI Citizen temporarily unavailable."
        )
