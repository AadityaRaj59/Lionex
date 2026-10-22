#!/usr/bin/env python3
"""Safely expand Lionex News Express from AI/crypto/space to broad news topics."""
from datetime import datetime
from pathlib import Path
import sys

TARGET = Path("run.py")
if not TARGET.is_file():
    sys.exit("run.py not found. Run this script from the Lionex project root.")

source = TARGET.read_text(encoding="utf-8")
worker_marker = "def lionex_ai_worker():\n\n    import random\n\n    while True:"
if source.count(worker_marker) != 1:
    sys.exit("Could not uniquely locate lionex_ai_worker() initialization. No files changed.")

start_marker = "            #  NEWS AI"
end_marker = "            #  VISUAL AI"
worker_start = source.find("def lionex_ai_worker():")
start = source.find(start_marker, worker_start)
end = source.find(end_marker, start + len(start_marker)) if start >= 0 else -1
if not (0 <= worker_start < start < end):
    sys.exit("Could not uniquely locate the News Express block boundaries. No files changed.")
if source.count(start_marker) != 1 or source.count(end_marker) != 1:
    sys.exit("News block markers are not unique. No files changed.")

if "NEWS EXPRESS: broad topical coverage" in source:
    sys.exit("General-news patch already appears to be installed. No changes made.")

backup_dir = Path.home() / ".lionex-backups" / f"general-news-{datetime.now():%Y%m%d-%H%M%S}"
backup_dir.mkdir(parents=True, exist_ok=True)
backup_path = backup_dir / "run.py"
backup_path.write_text(source, encoding="utf-8")

new_init = '''def lionex_ai_worker():

    import random

    # Cycle across broad subjects rather than repeatedly searching only AI/crypto/space.
    # GNews Free currently allows 100 requests/day, so query at most once per 30 minutes.
    news_topics = [
        ("general", '"breaking news" OR headlines', None),
        ("world", "world OR international OR geopolitics", None),
        ("india", "India OR Indian politics OR Indian government", "in"),
        ("politics", "politics OR election OR parliament OR government", None),
        ("business", "business OR economy OR companies OR industry", None),
        ("markets", "stock market OR financial markets OR banking OR inflation", None),
        ("technology", "technology OR cybersecurity OR software OR telecom", None),
        ("ai", "artificial intelligence OR robotics OR semiconductors", None),
        ("crypto", "cryptocurrency OR Bitcoin OR blockchain", None),
        ("science", "science OR research OR discovery OR experiment", None),
        ("health", "health OR medicine OR public health", None),
        ("education", "education OR university OR schools OR students", None),
        ("environment", "climate OR environment OR conservation OR pollution", None),
        ("sports", "sports OR cricket OR football OR tennis", None),
        ("entertainment", "movies OR music OR television OR entertainment", None),
        ("gaming", "gaming OR esports OR video games", None),
        ("travel", "travel OR tourism OR aviation OR airlines", None),
        ("space", "space OR astronomy OR NASA OR ISRO", None),
        ("public-safety", "crime OR public safety OR disaster response", None),
        ("culture", "culture OR books OR arts OR food", None),
        ("weather", "weather OR storm OR flood OR wildfire OR earthquake", None),
    ]
    adult_content_terms = (
        "porn", "pornography", "xxx", "hentai", "onlyfans", "erotic", "erotica",
        "sex tape", "sex-tape", "leaked nude", "leaked nudes", "nude photo",
        "nude video", "sexually explicit", "explicit sexual content", "adult film",
        "adult video", "adult entertainment", "adult website", "camgirl", "cam model",
        "strip club", "escort service", "sex toy", "sexual content", "nsfw",
    )
    news_topic_index = 0
    last_news_fetch = time.monotonic() - 1800

    while True:'''
source = source.replace(worker_marker, new_init, 1)

# Markers moved only relative to the worker init; reacquire them before replacement.
worker_start = source.find("def lionex_ai_worker():")
start = source.find(start_marker, worker_start)
end = source.find(end_marker, start + len(start_marker)) if start >= 0 else -1
if not (0 <= worker_start < start < end):
    sys.exit(f"Could not reacquire news block after preparing patch. Backup exists at {backup_path}; target was not written.")

new_news_block = '''            # NEWS EXPRESS: broad topical coverage, with adult-content keyword filtering.
            now = time.monotonic()
            if now - last_news_fetch >= 1800:
                category, query, country = news_topics[news_topic_index]
                news_topic_index = (news_topic_index + 1) % len(news_topics)
                last_news_fetch = now

                if not GNEWS_API_KEY:
                    print("[News Express] GNEWS_API_KEY is not configured; skipping this cycle.")
                else:
                    try:
                        params = {
                            "q": query,
                            "lang": "en",
                            "max": 10,
                        }
                        if country:
                            params["country"] = country

                        response = requests.get(
                            "https://gnews.io/api/v4/search",
                            params=params,
                            headers={"X-Api-Key": GNEWS_API_KEY},
                            timeout=10,
                        )
                        response.raise_for_status()
                        articles = response.json().get("articles", [])
                        eligible = []

                        for article in articles:
                            article_title = (article.get("title") or "").strip()
                            article_url = (article.get("url") or "").strip()
                            description = (article.get("description") or "").strip()
                            if not article_title or not article_url:
                                continue

                            searchable_text = f"{article_title} {description}".casefold()
                            if any(term in searchable_text for term in adult_content_terms):
                                continue

                            duplicate = conn.execute(
                                """
                                SELECT 1 FROM posts
                                WHERE link = %s OR content = %s
                                LIMIT 1
                                """,
                                (article_url, article_title),
                            ).fetchone()
                            if not duplicate:
                                eligible.append(article)

                        if eligible:
                            # Post up to three distinct safe stories per fetch without flooding the feed.
                            posted = 0
                            for article in eligible[:3]:
                                title = (article.get("title") or "").strip()
                                link = (article.get("url") or "").strip()
                                image_url = article.get("image") or None
                                conn.execute(
                                    """
                                    INSERT INTO posts
                                        (author, username, content, expires_at, link, image)
                                    VALUES (%s, %s, %s, %s, %s, %s)
                                    """,
                                    (
                                        "LIONEX News Express",
                                        "lionex_news",
                                        title,
                                        (datetime.now() + timedelta(minutes=30)).isoformat(),
                                        link,
                                        image_url,
                                    ),
                                )
                                posted += 1
                                print(f"[News Express] Posted [{category}]: {title}")
                            conn.commit()
                        else:
                            print(f"[News Express] No eligible new articles for [{category}].")

                    except Exception as e:
                        print(f"[News Express] Fetch error for [{category}]: {e}")

'''
source = source[:start] + new_news_block + source[end:]

# Guard against accidentally losing the visual-AI section or post fields.
if "#  VISUAL AI" not in source or '"LIONEX News Express"' not in source or "GNEWS_API_KEY" not in source:
    sys.exit(f"Post-patch integrity check failed. Backup: {backup_path}. Target was not written.")

TARGET.write_text(source, encoding="utf-8")
print("Lionex News Express general-news patch applied.")
print(f"Backup: {backup_path}")
print("Coverage rotates through 21 subjects, including India/world, politics, business, markets, tech, AI, crypto, science, health, education, climate, sports, entertainment, gaming, travel, space, public safety, culture and weather.")
print("Fetch rate: at most one GNews request per 30 minutes (about 48/day for this worker).")
print("Adult filtering: filters explicit-content keywords in article title/description; keyword filtering cannot guarantee every image/article is safe.")
print("Existing News Express expiry (30 minutes) is unchanged.")
