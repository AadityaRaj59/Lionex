import requests
import random
import sqlite3
import threading
import time

API_KEY = "e8415b74552778526212dccda69e1a7d"
DB = "users.db"


# ---------------- DB ---------------- #
def get_conn():
    conn = sqlite3.connect(DB, check_same_thread=False)
    return conn


def init_bot_db():
    conn = get_conn()
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS ai_posts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        author TEXT,
        content TEXT,
        source_url TEXT UNIQUE,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS posted_news (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        news_url TEXT UNIQUE
    )
    """)

    conn.commit()
    conn.close()


# ---------------- FETCH ---------------- #
def fetch_news():
    url = f"https://gnews.io/api/v4/search?q=artificial intelligence OR machine learning OR deep learning OR GPU OR NVIDIA OR Neuralink OR SpaceX OR NASA OR ISRO OR space technology OR quantum computing OR robotics&lang=en&max=10&apikey={API_KEY}"

    try:
        res = requests.get(url).json()

        if "articles" not in res:
            return []

        articles = res["articles"]

        # ✅ EXTRA FILTER (clean garbage news)
        filtered = []
        for article in articles:
            title = article.get("title", "").lower()

            if any(keyword in title for keyword in [
                "ai", "artificial intelligence", "machine learning",
                "deep learning", "gpu", "nvidia",
                "neuralink", "brain chip",
                "spacex", "rocket", "mars",
                "nasa", "isro", "esa", "space",
                "quantum", "robotics"
            ]):
                filtered.append(article)

        return filtered

    except Exception as e:
        print("Fetch Error:", e)
        return []
# ---------------- GENERATE ---------------- #
bots = ["NeuroPulse", "AI_Core", "DeepMindX", "GPU_Nexus"]

def generate_post(article):
    title = article["title"]

    styles = [
        f"🚀 {title}\n\nThis could reshape AI.",
        f"⚡ AI Update:\n{title}\n\nThings are accelerating fast.",
        f"👀 {title}\n\nThoughts?",
        f"{title}\n\nBig implications for GPUs.",
    ]

    return random.choice(styles)


# ---------------- DUPLICATE ---------------- #
def is_duplicate(conn, url):
    cur = conn.cursor()
    cur.execute("SELECT 1 FROM posted_news WHERE news_url=?", (url,))
    return cur.fetchone() is not None


# ---------------- SAVE ---------------- #
def save_post(conn, article):
    cur = conn.cursor()

    content = generate_post(article)
    author = random.choice(bots)

    cur.execute("""
    INSERT INTO ai_posts (author, content, source_url)
    VALUES (?, ?, ?)
    """, (author, content, article["url"]))

    cur.execute("""
    INSERT INTO posted_news (news_url)
    VALUES (?)
    """, (article["url"],))

    conn.commit()


# ---------------- LOOP ---------------- #
def bot_loop(app):
    with app.app_context():
        conn = get_conn()

        while True:
            try:
                articles = fetch_news()
                random.shuffle(articles)

                for article in articles:

                    title = article.get("title", "").lower()

                    # ✅ STRICT FILTER (AI + SCIENCE + SPACE)
                    if not any(keyword in title for keyword in [
                        "ai", "artificial intelligence", "machine learning",
                        "gpu", "nvidia", "deep learning",
                        "neuralink", "brain chip",
                        "spacex", "rocket", "mars",
                        "nasa", "isro", "esa", "space",
                        "satellite", "quantum", "robotics"
                    ]):
                        continue

                    # ✅ DUPLICATE CHECK
                    if not is_duplicate(conn, article["url"]):
                        save_post(conn, article)
                        print("[AI BOT] Posted:", article["title"])
                        break

                # ⏱️ RANDOM INTERVAL (10–30 min)
                sleep_time = random.randint(600, 1800)
                print(f"[AI BOT] Sleeping {sleep_time//60} min")
                time.sleep(sleep_time)

            except Exception as e:
                print("BOT ERROR:", e)
                time.sleep(60)

# ---------------- START ---------------- #
def start_bot(app):
    init_bot_db()
    t = threading.Thread(target=bot_loop, args=(app,), daemon=True)
    t.start()
