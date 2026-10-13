import os
import requests

GNEWS_API_KEY = os.getenv("GNEWS_API_KEY")

def get_news(query):
    try:
        url = f"https://gnews.io/api/v4/search?q={query}&lang=en&max=1&token={GNEWS_API_KEY}"
        data = requests.get(url, timeout=5).json()

        if data.get("articles"):
            art = data["articles"][0]
            return f" {art['title']}\n {art['url']}"

        return "No news found"

    except Exception as e:
        print("News error:", e)
        return "News error"
