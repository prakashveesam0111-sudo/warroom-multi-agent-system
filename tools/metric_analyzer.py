import json
import statistics
from typing import Any

def _load_metric(metrics_data: dict, metric_name: str) -> list[dict]:
    """Return the values list for a given metric name."""
    metric = metrics_data.get("metrics", {}).get(metric_name)
    if not metric:
        raise ValueError(f"Metric '{metric_name}' not found. Available: {list(metrics_data.get('metrics', {}).keys())}")
    return metric["values"]


def aggregate_metric(metrics_data: dict, metric_name: str) -> dict:
    """
    Compute summary statistics for a single metric.
    Returns: mean, median, min, max, std, latest, unit, count
    """
    values_list = _load_metric(metrics_data, metric_name)
    values = [v["value"] for v in values_list]
    unit = metrics_data["metrics"][metric_name].get("unit", "unknown")

    result = {
        "metric": metric_name,
        "unit": unit,
        "count": len(values),
        "mean": round(statistics.mean(values), 2),
        "median": round(statistics.median(values), 2),
        "min": round(min(values), 2),
        "max": round(max(values), 2),
        "std": round(statistics.stdev(values), 2) if len(values) > 1 else 0,
        "latest_value": values[-1],
        "latest_date": values_list[-1]["date"],
    }
    return result


def detect_trend(metrics_data: dict, metric_name: str, window: int = 3) -> dict:
    """
    Detect overall trend and recent trend (last `window` days).
    Uses simple linear slope approximation.
    Returns: overall_trend, recent_trend, direction, change_pct
    """
    values_list = _load_metric(metrics_data, metric_name)
    values = [v["value"] for v in values_list]

    def slope_direction(vals: list[float]) -> tuple[str, float]:
        if len(vals) < 2:
            return "stable", 0.0
        mid = len(vals) // 2
        first_half = statistics.mean(vals[:mid])
        second_half = statistics.mean(vals[mid:])
        if first_half == 0:
            change_pct = 0.0
        else:
            change_pct = round(((second_half - first_half) / abs(first_half)) * 100, 2)

        if change_pct > 5:
            return "increasing", change_pct
        elif change_pct < -5:
            return "decreasing", change_pct
        else:
            return "stable", change_pct

    overall_dir, overall_pct = slope_direction(values)
    recent_dir, recent_pct = slope_direction(values[-window:])

    total_change_pct = round(((values[-1] - values[0]) / abs(values[0])) * 100, 2) if values[0] != 0 else 0

    return {
        "metric": metric_name,
        "overall_trend": overall_dir,
        "overall_change_pct": overall_pct,
        "recent_trend": recent_dir,
        "recent_change_pct": recent_pct,
        "first_value": values[0],
        "last_value": values[-1],
        "total_change_pct": total_change_pct,
    }


def detect_anomalies(metrics_data: dict, metric_name: str, z_threshold: float = 1.5) -> dict:
    """
    Detect anomalous data points using z-score method.
    Points with |z-score| > z_threshold are flagged.
    Returns: list of anomalies with date, value, z_score, and severity.
    """
    values_list = _load_metric(metrics_data, metric_name)
    values = [v["value"] for v in values_list]

    mean = statistics.mean(values)
    std = statistics.stdev(values) if len(values) > 1 else 0.001

    anomalies = []
    for entry in values_list:
        z = (entry["value"] - mean) / std if std > 0 else 0
        if abs(z) > z_threshold:
            severity = "critical" if abs(z) > 2.5 else "warning"
            anomalies.append({
                "date": entry["date"],
                "day": entry["day"],
                "value": entry["value"],
                "z_score": round(z, 2),
                "severity": severity,
            })

    return {
        "metric": metric_name,
        "mean": round(mean, 2),
        "std": round(std, 2),
        "z_threshold": z_threshold,
        "anomaly_count": len(anomalies),
        "anomalies": anomalies,
    }


def compare_periods(metrics_data: dict, metric_name: str, launch_day: int = 4) -> dict:
    """
    Compare pre-launch vs post-launch averages for a metric.
    launch_day: the day number when the feature was launched.
    Returns: pre_avg, post_avg, change_pct, assessment
    """
    values_list = _load_metric(metrics_data, metric_name)

    pre = [v["value"] for v in values_list if v["day"] < launch_day]
    post = [v["value"] for v in values_list if v["day"] >= launch_day]

    if not pre:
        return {
            "metric": metric_name,
            "note": "No pre-launch data available (metric started at launch)",
            "post_avg": round(statistics.mean(post), 2) if post else None,
        }

    pre_avg = statistics.mean(pre)
    post_avg = statistics.mean(post)
    change_pct = round(((post_avg - pre_avg) / abs(pre_avg)) * 100, 2) if pre_avg != 0 else 0

    negative_is_bad = metric_name in [
        "crash_rate", "support_ticket_volume", "api_latency_p95"
    ]
    positive_is_bad = metric_name in [
        "d1_retention", "payment_success_rate", "signup_conversion_rate",
        "feature_adoption_funnel", "daily_active_users"
    ]

    if negative_is_bad:
        assessment = "degraded" if change_pct > 10 else ("improved" if change_pct < -10 else "stable")
    elif positive_is_bad:
        assessment = "degraded" if change_pct < -5 else ("improved" if change_pct > 5 else "stable")
    else:
        assessment = "changed" if abs(change_pct) > 10 else "stable"

    return {
        "metric": metric_name,
        "pre_launch_avg": round(pre_avg, 2),
        "post_launch_avg": round(post_avg, 2),
        "change_pct": change_pct,
        "assessment": assessment,
    }


def full_metric_report(metrics_data: dict) -> dict:
    """
    Run all analyses on all metrics and return a comprehensive report.
    This is a convenience function that agents can call for a complete picture.
    """
    report = {}
    for metric_name in metrics_data.get("metrics", {}):
        report[metric_name] = {
            "summary": aggregate_metric(metrics_data, metric_name),
            "trend": detect_trend(metrics_data, metric_name),
            "anomalies": detect_anomalies(metrics_data, metric_name),
            "pre_vs_post": compare_periods(metrics_data, metric_name),
        }
    return report
