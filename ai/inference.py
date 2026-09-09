import os
import requests
from dotenv import load_dotenv

load_dotenv()


# ============================================================
# Local Qwen Configuration
# ============================================================

LOCAL_AI_URL = os.getenv(
    "LOCAL_AI_URL",
    "http://127.0.0.1:8080/v1/chat/completions"
)

LOCAL_AI_MODEL = os.getenv(
    "LOCAL_AI_MODEL",
    "ggml-org/Qwen2.5-VL-3B-Instruct-GGUF:Q4_K_M"
)


# ============================================================
# Groq Configuration
# ============================================================

GROQ_API_KEY = os.getenv("GROQ_API_KEY")

GROQ_AI_URL = os.getenv(
    "GROQ_AI_URL",
    "https://api.groq.com/openai/v1/chat/completions"
)

GROQ_AI_MODEL = os.getenv(
    "GROQ_AI_MODEL",
    "llama-3.1-8b-instant"
)


# ============================================================
# Local Qwen Provider
# ============================================================

def ask_local(messages, temperature=0.7, max_tokens=500):
    """
    Send a chat request to the local Qwen model.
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


# ============================================================
# Groq Provider
# ============================================================

def ask_groq(messages, temperature=0.7, max_tokens=500):
    """
    Send a chat request to Groq.
    """

    if not GROQ_API_KEY:

        raise RuntimeError(
            "GROQ_API_KEY is not configured."
        )

    payload = {
        "model": GROQ_AI_MODEL,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens
    }

    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json"
    }

    try:

        response = requests.post(
            GROQ_AI_URL,
            headers=headers,
            json=payload,
            timeout=60
        )

        if not response.ok:

            raise RuntimeError(
                f"Groq AI returned {response.status_code}: "
                f"{response.text}"
            )

        data = response.json()

        return data["choices"][0]["message"]["content"]

    except requests.RequestException as e:

        raise RuntimeError(
            f"Groq AI request failed: {e}"
        )

    except (KeyError, IndexError, TypeError) as e:

        raise RuntimeError(
            f"Unexpected Groq AI response: {e}"
        )


# ============================================================
# Main Lionex Inference Gateway
# ============================================================

def ask_ai(
    messages,
    provider="local",
    temperature=0.7,
    max_tokens=500
):
    """
    Main inference entry point for Lionex.

    provider:

        local
            → Local Qwen model

        groq
            → Groq API

    Local Qwen is the default provider.
    """

    # --------------------------------------------------------
    # Convert a simple string into OpenAI-style messages
    # --------------------------------------------------------

    if isinstance(messages, str):

        messages = [
            {
                "role": "user",
                "content": messages
            }
        ]

    # --------------------------------------------------------
    # Select provider
    # --------------------------------------------------------

    provider = (provider or "local").lower().strip()

    if provider == "local":

        return ask_local(
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens
        )

    elif provider == "groq":

        return ask_groq(
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens
        )

    else:

        raise ValueError(
            f"Unknown AI provider: {provider}"
        )
