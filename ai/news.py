import requests

GNEWS_API_KEY = "e8415b74552778526212dccda69e1a7d"

def get_news(query):
    try:
        url = f"https://gnews.io/api/v4/search?q={query}&lang=en&max=1&token={GNEWS_API_KEY}"
        data = requests.get(url, timeout=5).json()

        if data.get("articles"):
            art = data["articles"][0]
            return f"📰 {art['title']}\n🔗 {art['url']}"

        return "No news found"

    except Exception as e:
        print("News error:", e)
        return "News error"
