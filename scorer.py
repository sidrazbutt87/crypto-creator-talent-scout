"""
Scoring logic for ranking emerging crypto creators.
Score (0–100) weighs impression count, engagement rate, follower sweet spot, and ratio.
"""

import math


HASHTAGS = [
    "#crypto", "#bitcoin", "#ethereum", "#defi", "#web3", "#nft",
    "#blockchain", "#altcoins", "#solana", "#buidl", "#cryptotwitter",
]


def score_creator(user: dict, tweets: list[dict]) -> dict:
    """
    Score a creator 0–100 based on multiple signals.

    user keys expected: followers_count, following_count, tweet_count,
                        name, username, description, created_at
    tweets: list of recent tweet dicts with public_metrics (must include impression_count)
    """
    score = 0
    breakdown = {}

    if tweets:
        total_likes = sum(t.get("public_metrics", {}).get("like_count", 0) for t in tweets)
        total_replies = sum(t.get("public_metrics", {}).get("reply_count", 0) for t in tweets)
        total_retweets = sum(t.get("public_metrics", {}).get("retweet_count", 0) for t in tweets)
        total_impressions = sum(t.get("public_metrics", {}).get("impression_count", 0) for t in tweets)
        followers = max(user.get("followers_count", 1), 1)

        # --- Impression count (40 pts) ---
        # Avg impressions per tweet. 10x follower count = full score (wide reach beyond followers).
        avg_impressions = total_impressions / len(tweets)
        impression_ratio = avg_impressions / followers
        impression_score = min(impression_ratio / 10 * 40, 40)
        score += impression_score
        breakdown["avg_impressions"] = round(avg_impressions)
        breakdown["impression_score"] = round(impression_score, 1)

        # --- Engagement rate (20 pts) ---
        interactions = total_likes + total_replies * 2 + total_retweets * 1.5
        eng_rate = (interactions / len(tweets)) / followers * 100
        # 5%+ engagement = full 20 pts
        eng_score = min(eng_rate / 5 * 20, 20)
        score += eng_score
        breakdown["engagement_rate"] = round(eng_rate, 2)
        breakdown["engagement_score"] = round(eng_score, 1)
    else:
        breakdown["avg_impressions"] = 0
        breakdown["impression_score"] = 0
        breakdown["engagement_rate"] = 0
        breakdown["engagement_score"] = 0

    # --- Follower count sweet spot (25 pts) ---
    # Emerging = 500 to 50k followers. Peak score at 5k–15k.
    followers = user.get("followers_count", 0)
    if 500 <= followers <= 50_000:
        follower_score = 25 * math.exp(-((math.log10(max(followers, 1)) - 4) ** 2) / 0.5)
        follower_score = min(follower_score, 25)
    elif followers < 500:
        follower_score = followers / 500 * 10
    else:
        follower_score = max(25 - (followers - 50_000) / 10_000, 5)
    score += follower_score
    breakdown["follower_score"] = round(follower_score, 1)

    # --- Follower/following ratio (15 pts) ---
    following = max(user.get("following_count", 1), 1)
    ratio = followers / following
    ratio_score = min(ratio / 3 * 15, 15)
    score += ratio_score
    breakdown["ratio_score"] = round(ratio_score, 1)

    return {
        "total_score": round(min(score, 100), 1),
        **breakdown,
    }


def classify_tier(score: float) -> str:
    if score >= 75:
        return "🔥 Hot"
    elif score >= 55:
        return "📈 Rising"
    elif score >= 35:
        return "👀 Watch"
    else:
        return "🌱 Early"
