import feedparser
import requests
from urllib.parse import quote_plus
from datetime import datetime, timedelta, timezone
from calendar import timegm


def fetch_news(topic, limit=10, max_age_days=30):

    query = quote_plus(topic)

    url = (
        f"https://news.google.com/rss/search?q={query}"
        "&hl=en-IN&gl=IN&ceid=IN:en"
    )

    response = requests.get(url, timeout=15)
    response.raise_for_status()

    feed = feedparser.parse(response.content)

    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(days=max_age_days)

    candidates = []

    for entry in feed.entries:

        title = entry.get("title", "").strip()
        link = entry.get("link", "")
        published = entry.get("published", "")
        source = entry.get("source", {}).get(
            "title", "Unknown"
        )

        published_parsed = entry.get("published_parsed")

        if not published_parsed or not title or not link:
            continue

        published_at = datetime.fromtimestamp(
            timegm(published_parsed),
            tz=timezone.utc
        )

        if not cutoff <= published_at <= now:
            continue

        article = {
            "title": title,
            "link": link,
            "published": published,
            "source": source
        }

        candidates.append((published_at, article))

    candidates.sort(
        key=lambda item: item[0],
        reverse=True
    )

    articles = []
    seen_titles = set()
    seen_links = set()

    for published_at, article in candidates:

        title_key = article["title"].casefold().strip()
        link = article["link"]

        if title_key in seen_titles or link in seen_links:
            continue

        seen_titles.add(title_key)
        seen_links.add(link)

        articles.append(article)

    return articles[:limit]