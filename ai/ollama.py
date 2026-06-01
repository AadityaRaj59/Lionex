import requests

def ask_ollama(prompt):
    try:
        res = requests.post(
            "http://localhost:11434/api/generate",
            json={
                "model": "llama3",
                "prompt": prompt,
                "stream": False
            },
            timeout=20
        )

        return res.json().get("response", "No response")

    except Exception as e:
        print("Ollama error:", e)
        return "AI offline"
