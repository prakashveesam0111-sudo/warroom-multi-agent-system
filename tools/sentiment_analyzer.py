import re
from collections import Counter, defaultdict
from typing import Any

POSITIVE_WORDS = {
    "love", "great", "amazing", "awesome", "fast", "smooth", "nice", "perfect",
    "convenient", "excellent", "fantastic", "wonderful", "good", "better",
    "clean", "upgrade", "top notch", "saved", "impressed"
}

NEGATIVE_WORDS = {
    "crash", "crashes", "crashed", "broken", "fail", "failed", "failing",
    "slow", "slower", "frustrating", "bug", "buggy", "error", "worse",
    "uninstalling", "worried", "can't", "cannot", "giving up", "competitor",
    "broke", "confusing", "blank screen", "spinning", "horrible", "terrible",
    "awful", "disappointed"
}

NEUTRAL_WORDS = {"meh", "okay", "fine", "different", "seems", "not sure"}


def _classify_text(text: str) -> str:
    """Classify a single feedback text as positive, negative, or neutral."""
    text_lower = text.lower()
    pos_count = sum(1 for w in POSITIVE_WORDS if w in text_lower)
    neg_count = sum(1 for w in NEGATIVE_WORDS if w in text_lower)

    if neg_count > pos_count:
        return "negative"
    elif pos_count > neg_count:
        return "positive"
    else:
        return "neutral"


def _classify_by_rating(rating: int) -> str:
    """Backup classification using numeric rating."""
    if rating >= 4:
        return "positive"
    elif rating <= 2:
        return "negative"
    return "neutral"

def analyze_sentiment(feedback_data: dict) -> dict:
    """
    Classify each feedback entry and return overall sentiment distribution.
    Uses both text analysis and rating for robust classification.
    """
    entries = feedback_data.get("feedback", [])
    results = []
    sentiment_counts = Counter()

    for entry in entries:
        text_sentiment = _classify_text(entry["text"])
        rating_sentiment = _classify_by_rating(entry.get("rating", 3))

        if text_sentiment == rating_sentiment:
            final = text_sentiment
        elif text_sentiment == "neutral":
            final = rating_sentiment
        else:
            final = text_sentiment

        sentiment_counts[final] += 1
        results.append({
            "id": entry["id"],
            "date": entry["date"],
            "text": entry["text"],
            "rating": entry.get("rating"),
            "sentiment": final,
        })

    total = len(entries)
    distribution = {
        "positive": sentiment_counts.get("positive", 0),
        "negative": sentiment_counts.get("negative", 0),
        "neutral": sentiment_counts.get("neutral", 0),
        "total": total,
        "positive_pct": round(sentiment_counts.get("positive", 0) / total * 100, 1) if total else 0,
        "negative_pct": round(sentiment_counts.get("negative", 0) / total * 100, 1) if total else 0,
        "neutral_pct": round(sentiment_counts.get("neutral", 0) / total * 100, 1) if total else 0,
    }

    ratings = [e.get("rating", 3) for e in entries]
    avg_rating = round(sum(ratings) / len(ratings), 2) if ratings else 0

    return {
        "distribution": distribution,
        "average_rating": avg_rating,
        "entries": results,
    }


def extract_themes(feedback_data: dict, top_n: int = 5) -> dict:
    """
    Extract recurring themes/issues from feedback text.
    Returns top themes with frequency counts and sample quotes.
    """
    entries = feedback_data.get("feedback", [])

    theme_patterns = {
        "mobile_crash": r"(crash|crashes|crashed).*(mobile|phone|ios|android|iphone)|mobile.*(crash|broken)",
        "payment_failure": r"(payment|pay|charged).*(fail|failed|broken|error|twice|didn't)",
        "slow_performance": r"(slow|slower|forever|takes long|latency|loading)",
        "positive_desktop": r"(desktop|laptop|web).*(good|great|perfect|smooth|fine|works)",
        "checkout_confusion": r"(confusing|confused|where|can't find|don't understand|relocated)",
        "positive_features": r"(love|great|amazing|convenient).*(auto|saved|one-tap|reorder|fill)",
        "blank_screen": r"(blank|white|empty).*(screen|page)",
        "app_store_negative": r"(uninstall|broken|fix|please)",
        "competitor_churn": r"(competitor|giving up|switched|alternative)",
        "stabilization": r"(better|stable|improved|fixed|seems.*today)",
    }

    theme_results = {}
    for theme_name, pattern in theme_patterns.items():
        matches = []
        for entry in entries:
            if re.search(pattern, entry["text"], re.IGNORECASE):
                matches.append({
                    "id": entry["id"],
                    "text": entry["text"],
                    "date": entry["date"],
                    "rating": entry.get("rating"),
                })
        if matches:
            theme_results[theme_name] = {
                "count": len(matches),
                "samples": matches[:3],
            }

    sorted_themes = dict(
        sorted(theme_results.items(), key=lambda x: x[1]["count"], reverse=True)[:top_n]
    )

    return {
        "top_themes": sorted_themes,
        "theme_count": len(theme_results),
    }


def sentiment_over_time(feedback_data: dict) -> dict:
    """
    Track sentiment distribution per day to see if things are improving or worsening.
    """
    entries = feedback_data.get("feedback", [])
    daily = defaultdict(lambda: {"positive": 0, "negative": 0, "neutral": 0, "total": 0})

    for entry in entries:
        sentiment = _classify_text(entry["text"])
        rating_sent = _classify_by_rating(entry.get("rating", 3))
        final = sentiment if sentiment != "neutral" else rating_sent

        day = entry["date"]
        daily[day][final] += 1
        daily[day]["total"] += 1

    timeline = []
    for date in sorted(daily.keys()):
        d = daily[date]
        total = d["total"]
        timeline.append({
            "date": date,
            "positive": d["positive"],
            "negative": d["negative"],
            "neutral": d["neutral"],
            "total": total,
            "negative_pct": round(d["negative"] / total * 100, 1) if total else 0,
        })

    if len(timeline) >= 3:
        early_neg = sum(t["negative_pct"] for t in timeline[:3]) / 3
        late_neg = sum(t["negative_pct"] for t in timeline[-3:]) / 3
        trend = "improving" if late_neg < early_neg - 5 else ("worsening" if late_neg > early_neg + 5 else "stable")
    else:
        trend = "insufficient_data"

    return {
        "daily_sentiment": timeline,
        "sentiment_trend": trend,
    }


def generate_feedback_summary(feedback_data: dict) -> dict:
    """
    Convenience function: run all feedback analyses and return a combined summary.
    """
    sentiment = analyze_sentiment(feedback_data)
    themes = extract_themes(feedback_data)
    timeline = sentiment_over_time(feedback_data)

    entries = feedback_data.get("feedback", [])
    channel_counts = Counter(e.get("channel", "unknown") for e in entries)

    return {
        "sentiment": sentiment["distribution"],
        "average_rating": sentiment["average_rating"],
        "top_themes": themes["top_themes"],
        "sentiment_timeline": timeline["daily_sentiment"],
        "sentiment_trend": timeline["sentiment_trend"],
        "channel_breakdown": dict(channel_counts),
    }
