"""Collect tweets mentioning a player (port of the legacy TweetMiner).

Uses the Twitter API v2 recent-search endpoint via tweepy. Note the v2 free
tier only covers the last 7 days; the 2016-2019 corpus under data/raw/tweets/
cannot be re-collected without full-archive (academic/pro) access.
"""

from __future__ import annotations

import json
import os
from pathlib import Path


def collect_mentions(handle: str, year: int, out_dir: Path,
                     max_tweets: int = 1000,
                     bearer_token: str | None = None) -> Path:
    """Write raw tweets for @handle in the legacy {handle: [[text, ts], ...]} shape."""
    try:
        import tweepy
    except ImportError as exc:
        raise ImportError('Install the ingestion extra: pip install ".[ingestion]"') from exc

    token = bearer_token or os.environ.get("TWITTER_BEARER_TOKEN")
    if not token:
        raise RuntimeError("Set TWITTER_BEARER_TOKEN (see .env.example)")

    client = tweepy.Client(bearer_token=token, wait_on_rate_limit=True)
    query = f"@{handle} -is:retweet lang:en"
    tweets: list[list[str]] = []
    for page in tweepy.Paginator(client.search_recent_tweets, query=query,
                                 tweet_fields=["created_at"], max_results=100):
        for tweet in page.data or []:
            tweets.append([tweet.text, tweet.created_at.strftime("%Y-%m-%d %H:%M:%S")])
            if len(tweets) >= max_tweets:
                break
        if len(tweets) >= max_tweets:
            break

    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"{handle}_{year}.json"
    with open(out_path, "w") as f:
        json.dump({handle: tweets}, f, indent=2)
    return out_path
