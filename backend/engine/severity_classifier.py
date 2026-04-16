"""
Severity Classifier — Classifies incidents as SEV1, SEV2, or SEV3.
"""

SEVERITY_RULES = {
    "SEV1": {
        "description": "Critical outage — service is completely down",
        "indicators": [
            "oom_kill", "crash_restart", "disk_full",
        ],
        "metric_conditions": {
            "error_rate": 10,
            "cpu": 95,
            "memory": 95,
            "disk": 98,
        },
        "log_conditions": {
            "error_count_min": 20,
            "fatal_count_min": 1,
        }
    },
    "SEV2": {
        "description": "Major degradation — service is partially impaired",
        "indicators": [
            "timeout", "connection_refused", "db_connection",
            "cpu_throttle", "dns_failure", "http_5xx", "memory_leak",
        ],
        "metric_conditions": {
            "error_rate": 5,
            "cpu": 85,
            "memory": 85,
            "latency": 2000,
        },
        "log_conditions": {
            "error_count_min": 10,
        }
    },
    "SEV3": {
        "description": "Minor issue — service is mostly functional",
        "indicators": [
            "permission_denied", "deployment", "env_config",
            "rate_limit", "scaling",
        ],
        "metric_conditions": {},
        "log_conditions": {
            "error_count_min": 1,
        }
    }
}


def classify_severity(log_result: dict, metrics_result: dict) -> dict:
    """
    Classify incident severity based on log anomalies and metric breaches.
    Returns: {"severity": "SEV1/SEV2/SEV3", "reason": "...", "description": "..."}
    """
    detected_patterns = [a.get("type", "") for a in log_result.get("anomalies", [])]
    error_count = log_result.get("error_count", 0)
    fatal_count = log_result.get("severity_distribution", {}).get("FATAL", 0)
    metric_anomalies = metrics_result.get("anomalies", [])
    critical_metrics = [a for a in metric_anomalies if a.get("level") == "critical"]

    # Check SEV1
    sev1_indicators = SEVERITY_RULES["SEV1"]["indicators"]
    sev1_matches = [p for p in detected_patterns if p in sev1_indicators]
    if sev1_matches or fatal_count >= 1 or len(critical_metrics) >= 2:
        reason_parts = []
        if sev1_matches:
            reason_parts.append(f"Critical patterns detected: {', '.join(sev1_matches)}")
        if fatal_count >= 1:
            reason_parts.append(f"FATAL log entries: {fatal_count}")
        if len(critical_metrics) >= 2:
            reason_parts.append(f"Multiple critical metric breaches: {len(critical_metrics)}")
        return {
            "severity": "SEV1",
            "reason": "; ".join(reason_parts),
            "description": SEVERITY_RULES["SEV1"]["description"],
            "color": "#ef4444"
        }

    # Check SEV2
    sev2_indicators = SEVERITY_RULES["SEV2"]["indicators"]
    sev2_matches = [p for p in detected_patterns if p in sev2_indicators]
    if sev2_matches or error_count >= 10 or len(critical_metrics) >= 1:
        reason_parts = []
        if sev2_matches:
            reason_parts.append(f"Degradation patterns: {', '.join(sev2_matches)}")
        if error_count >= 10:
            reason_parts.append(f"High error count: {error_count}")
        if len(critical_metrics) >= 1:
            reason_parts.append(f"Critical metrics: {len(critical_metrics)}")
        return {
            "severity": "SEV2",
            "reason": "; ".join(reason_parts),
            "description": SEVERITY_RULES["SEV2"]["description"],
            "color": "#f59e0b"
        }

    # Default: SEV3
    reason = "Minor anomalies detected" if detected_patterns else "Low-impact issue"
    return {
        "severity": "SEV3",
        "reason": reason,
        "description": SEVERITY_RULES["SEV3"]["description"],
        "color": "#22c55e"
    }
