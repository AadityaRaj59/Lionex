import os
import requests
from dotenv import load_dotenv

load_dotenv()


# ============================================================
# Lion v1.1 — Local Qwen Configuration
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
# Lion v1.0 — Groq Configuration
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
# Lion v1.1
# ============================================================

def ask_lion_v1_1(messages, temperature=0.7, max_tokens=500):
    """
    Lion v1.1 inference.
    Uses the local AI engine.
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
                f"Lion v1.1 returned {response.status_code}: "
                f"{response.text}"
            )

        data = response.json()

        return data["choices"][0]["message"]["content"]

    except requests.RequestException as e:
        raise RuntimeError(
            f"Lion v1.1 request failed: {e}"
        )

    except (KeyError, IndexError, TypeError) as e:
        raise RuntimeError(
            f"Unexpected Lion v1.1 response: {e}"
        )


# ============================================================
# Lion Vision — Local Qwen2.5-VL
# ============================================================

def ask_vision(messages, temperature=0.4, max_tokens=700):
    """
    Vision inference for image understanding.

    This deliberately uses Lion v1.1 directly because the
    local Qwen2.5-VL model is the vision-capable engine.

    No automatic Groq fallback is used here because the
    fallback text model cannot receive the image.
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
                f"Lion Vision returned {response.status_code}: "
                f"{response.text}"
            )

        data = response.json()

        return data["choices"][0]["message"]["content"]

    except requests.RequestException as e:
        raise RuntimeError(
            f"Lion Vision request failed: {e}"
        )

    except (KeyError, IndexError, TypeError) as e:
        raise RuntimeError(
            f"Unexpected Lion Vision response: {e}"
        )


# ============================================================
# Lion v1.0
# ============================================================

def ask_lion_v1_0(messages, temperature=0.7, max_tokens=500):
    """
    Lion v1.0 inference.
    Uses the Groq AI engine.
    """

    if not GROQ_API_KEY:
        raise RuntimeError(
            "Lion v1.0 is not configured."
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
                f"Lion v1.0 returned {response.status_code}: "
                f"{response.text}"
            )

        data = response.json()

        return data["choices"][0]["message"]["content"]

    except requests.RequestException as e:
        raise RuntimeError(
            f"Lion v1.0 request failed: {e}"
        )

    except (KeyError, IndexError, TypeError) as e:
        raise RuntimeError(
            f"Unexpected Lion v1.0 response: {e}"
        )


# ============================================================
# Main Lion Inference Gateway
# ============================================================

def ask_ai(
    messages,
    model="lionv1.0",
    temperature=0.7,
    max_tokens=500
):
    """
    Main Lion inference gateway.

    Lion v1.0 → primary
    Lion v1.1 → automatic fallback

    Lion v1.1 → primary
    Lion v1.0 → automatic fallback
    """

    # --------------------------------------------------------
    # Convert simple string into OpenAI-style messages
    # --------------------------------------------------------

    if isinstance(messages, str):
        messages = [
            {
                "role": "user",
                "content": messages
            }
        ]

    # --------------------------------------------------------
    # Normalize model name
    # --------------------------------------------------------

    model = (model or "lionv1.0").lower().strip()

    # --------------------------------------------------------
    # Select primary + fallback
    # --------------------------------------------------------

    if model == "lionv1.0":

        primary = ask_lion_v1_0
        fallback = ask_lion_v1_1
        fallback_name = "lionv1.1"

    elif model == "lionv1.1":

        primary = ask_lion_v1_1
        fallback = ask_lion_v1_0
        fallback_name = "lionv1.0"

    else:

        raise ValueError(
            f"Unknown Lion model: {model}"
        )

    # --------------------------------------------------------
    # Primary inference
    # --------------------------------------------------------

    try:

        return primary(
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens
        )

    # --------------------------------------------------------
    # Automatic fallback
    # --------------------------------------------------------

    except Exception as primary_error:

        print(
            f"{model} unavailable. "
            f"Switching to {fallback_name}."
        )

        print(
            f"Primary inference error: {primary_error}"
        )

        try:

            return fallback(
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens
            )

        except Exception as fallback_error:

            print(
                f"{fallback_name} also unavailable."
            )

            print(
                f"Fallback inference error: {fallback_error}"
            )

            raise RuntimeError(
                "All Lion inference agents are unavailable."
            )
