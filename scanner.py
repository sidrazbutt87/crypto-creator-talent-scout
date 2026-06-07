"""
X/Twitter scanner — finds emerging crypto creators using the Twitter API v2.
"""

import os
import time
import sqlite3
import tweepy
from datetime import datetime, timezone
from dotenv import load_dotenv
from scorer import score_creator, classify_tier, HASHTAGS

load_dotenv()

DB_PATH = "creators.db"

SEARCH_QUERIES = [
    "#crypto #defi -is:retweet lang:en",
    "#web3 #blockchain -is:retweet lang:en",
    "#bitcoin #ethereum -is:retweet lang:en",
    "crypto alpha -is:retweet lang:en min_faves:10",
    "defi thread -is:retweet lang:en min_faves:5",
]

USER_FIELDS = [
    "name", "username", "description", "public_metrics",
    "created_at", "profile_image_url", "verified",
]

TWEET_FIELDS = ["public_metrics", "created_at", "text"]


def get_client() -> tweepy.Client:
    token = os.getenv("TWITTER_BEARER_TOKEN")
    if not token or token == "your_bearer_token_here":
        raise ValueError(
            "Missing TWITTER_BEARER_TOKEN. "
            "Copy .env.example to .env and add your token from "
            "https://developer.twitter.com/en/portal/dashboard"
        )
    return tweepy.Client(bearer_token=token, wait_on_rate_limit=True)


def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS creators (
            username TEXT PRIMARY KEY,
            name TEXT,
            bio TEXT,
            followers INTEGER,
            following INTEGER,
            tweet_count INTEGER,
            profile_image TEXT,
            total_score REAL,
            engagement_rate REAL,
            avg_impressions INTEGER,
            tier TEXT,
            last_scanned TEXT
        )
    """)
    conn.commit()
    conn.close()


def upsert_creator(data: dict):
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        INSERT INTO creators
            (username, name, bio, followers, following, tweet_count,
             profile_image, total_score, engagement_rate, avg_impressions, tier, last_scanned)
        VALUES
            (:username, :name, :bio, :followers, :following, :tweet_count,
             :profile_image, :total_score, :engagement_rate, :avg_impressions, :tier, :last_scanned)
        ON CONFLICT(username) DO UPDATE SET
            name=excluded.name,
            bio=excluded.bio,
            followers=excluded.followers,
            following=excluded.following,
            tweet_count=excluded.tweet_count,
            profile_image=excluded.profile_image,
            total_score=excluded.total_score,
            engagement_rate=excluded.engagement_rate,
            avg_impressions=excluded.avg_impressions,
            tier=excluded.tier,
            last_scanned=excluded.last_scanned
    """, data)
    conn.commit()
    conn.close()


def fetch_recent_tweets(client: tweepy.Client, user_id: str) -> list[dict]:
    try:
        resp = client.get_users_tweets(
            id=user_id,
            max_results=10,
            tweet_fields=TWEET_FIELDS,
            exclude=["retweets", "replies"],
        )
        if resp.data:
            return [t.data for t in resp.data]
    except Exception:
        pass
    return []


def scan(max_users: int = 50, progress_callback=None) -> int:
    """Run a scan and return number of creators saved."""
    init_db()
    client = get_client()
    seen_users = set()
    saved = 0

    for query in SEARCH_QUERIES:
        if saved >= max_users:
            break
        try:
            resp = client.search_recent_tweets(
                query=query,
                max_results=10,
                expansions=["author_id"],
                user_fields=USER_FIELDS,
                tweet_fields=TWEET_FIELDS,
            )
        except tweepy.TooManyRequests:
            time.sleep(15 * 60)
            continue
        except Exception as e:
            if progress_callback:
                progress_callback(f"Search error: {e}")
            continue

        if not resp.includes or "users" not in resp.includes:
            continue

        for user in resp.includes["users"]:
            if user.id in seen_users:
                continue
            seen_users.add(user.id)

            # Skip accounts that are too big (already famous)
            metrics = user.public_metrics or {}
            followers = metrics.get("followers_count", 0)
            if followers > 500_000:
                continue

            tweets = fetch_recent_tweets(client, user.id)
            time.sleep(1)  # gentle rate limit

            user_dict = {
                "followers_count": followers,
                "following_count": metrics.get("following_count", 0),
                "tweet_count": metrics.get("tweet_count", 0),
                "description": user.description or "",
            }

            scores = score_creator(user_dict, tweets)
            tier = classify_tier(scores["total_score"])
            avg_impressions = scores.get("avg_impressions", 0)

            upsert_creator({
                "username": user.username,
                "name": user.name,
                "bio": user.description or "",
                "followers": followers,
                "following": user_dict["following_count"],
                "tweet_count": user_dict["tweet_count"],
                "profile_image": user.profile_image_url or "",
                "total_score": scores["total_score"],
                "engagement_rate": scores["engagement_rate"],
                "avg_impressions": avg_impressions,
                "tier": tier,
                "last_scanned": datetime.now(timezone.utc).isoformat(),
            })
            saved += 1

            if progress_callback:
                progress_callback(f"Saved @{user.username} — score {scores['total_score']} {tier}")

    return saved


def load_creators() -> list[dict]:
    init_db()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        "SELECT * FROM creators ORDER BY total_score DESC"
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]
