import os
import requests
from dotenv import load_dotenv

load_dotenv()


# ==============================
# Local AI Configuration
# ==============================

LOCAL_AI_URL = os.getenv(
    "LOCAL_AI_URL",
    "http://127.0.0.1:8080/v1/chat/completions"
)

LOCAL_AI_MODEL = os.getenv(
    "LOCAL_AI_MODEL",
    "ggml-org/Qwen2.5-VL-3B-Instruct-GGUF:Q4_K_M"
)


# ==============================
# Local Qwen Provider
# ==============================

def ask_local(messages, temperature=0.7, max_tokens=500):
    """
    Send a chat request to the local Qwen model.

    messages:
        List of OpenAI-style messages:

        [
            {"role": "system", "content": "..."},
            {"role": "user", "content": "..."}
        ]
    """

    payload = {
        "model": LOCAL_AI_MODEL,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens
    }

    try:
        response = requests.post(
            LOCAL_AI_URL,
            json=payload,
            timeout=120
        )

        # Show the actual llama.cpp error if request fails
        if not response.ok:
            raise RuntimeError(
                f"Local AI returned {response.status_code}: "
                f"{response.text}"
            )

        data = response.json()

        return data["choices"][0]["message"]["content"]

    except requests.RequestException as e:
        raise RuntimeError(
            f"Local AI request failed: {e}"
        )

    except (KeyError, IndexError, TypeError) as e:
        raise RuntimeError(
            f"Unexpected Local AI response: {e}"
        )


# ==============================
# Main Inference Entry Point
# ==============================

def ask_ai(messages, temperature=0.7, max_tokens=500):
    """
    Main inference entry point for Lionex.

    Accepts either:

    1. A string:
       "Hello"

    2. A list of OpenAI-style messages:
       [
           {"role": "system", "content": "..."},
           {"role": "user", "content": "..."}
       ]
    """

    # Convert simple string into OpenAI-style message
    if isinstance(messages, str):
        messages = [
            {
                "role": "user",
                "content": messages
            }
        ]

    return ask_local(
        messages=messages,
        temperature=temperature,
        max_tokens=max_tokens
    )
