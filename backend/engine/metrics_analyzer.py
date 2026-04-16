"""
Metrics Analyzer — Parses metrics text and detects anomalies.
Supports: key=value, JSON, CSV, and plain text metric formats.
"""
import re
import json
from typing import Optional


# Known metric thresholds for DevOps systems
METRIC_THRESHOLDS = {
    "cpu": {"warning": 70, "critical": 90, "unit": "%", "label": "CPU Usage"},
    "cpu_usage": {"warning": 70, "critical": 90, "unit": "%", "label": "CPU Usage"},
    "memory": {"warning": 75, "critical": 90, "unit": "%", "label": "Memory Usage"},
    "memory_usage": {"warning": 75, "critical": 90, "unit": "%", "label": "Memory Usage"},
    "mem_usage": {"warning": 75, "critical": 90, "unit": "%", "label": "Memory Usage"},
    "disk": {"warning": 80, "critical": 95, "unit": "%", "label": "Disk Usage"},
    "disk_usage": {"warning": 80, "critical": 95, "unit": "%", "label": "Disk Usage"},
    "latency": {"warning": 500, "critical": 2000, "unit": "ms", "label": "Latency"},
    "response_time": {"warning": 500, "critical": 2000, "unit": "ms", "label": "Response Time"},
    "p99_latency": {"warning": 1000, "critical": 5000, "unit": "ms", "label": "P99 Latency"},
    "p95_latency": {"warning": 500, "critical": 2000, "unit": "ms", "label": "P95 Latency"},
    "error_rate": {"warning": 1, "critical": 5, "unit": "%", "label": "Error Rate"},
    "5xx_rate": {"warning": 0.5, "critical": 2, "unit": "%", "label": "5xx Error Rate"},
    "connections": {"warning": 80, "critical": 95, "unit": "count", "label": "Active Connections"},
    "db_connections": {"warning": 80, "critical": 95, "unit": "%", "label": "DB Connection Pool"},
    "queue_depth": {"warning": 1000, "critical": 5000, "unit": "count", "label": "Queue Depth"},
    "gc_pause": {"warning": 200, "critical": 1000, "unit": "ms", "label": "GC Pause Time"},
    "heap_usage": {"warning": 75, "critical": 90, "unit": "%", "label": "Heap Usage"},
    "thread_count": {"warning": 500, "critical": 1000, "unit": "count", "label": "Thread Count"},
    "open_files": {"warning": 70, "critical": 90, "unit": "%", "label": "Open File Descriptors"},
    "network_errors": {"warning": 10, "critical": 50, "unit": "count/s", "label": "Network Errors"},
    "packet_loss": {"warning": 1, "critical": 5, "unit": "%", "label": "Packet Loss"},
    "replicas": {"warning": 0, "critical": 0, "unit": "count", "label": "Ready Replicas"},
    "restarts": {"warning": 3, "critical": 10, "unit": "count", "label": "Container Restarts"},
    "iops": {"warning": 5000, "critical": 10000, "unit": "ops/s", "label": "Disk IOPS"},
}


class MetricsResult:
    """Result of metrics analysis."""
    def __init__(self):
        self.parsed_metrics = {}     # name -> value
        self.anomalies = []          # threshold breaches
        self.trends = []             # detected trends
        self.correlations = []       # correlated anomalies

    def to_dict(self):
        return {
            "parsed_metrics": self.parsed_metrics,
            "anomalies": self.anomalies,
            "trends": self.trends,
            "correlations": self.correlations
        }


def analyze_metrics(metrics_text: str) -> MetricsResult:
    """
    Parse and analyze metrics text for anomalies and correlations.
    """
    result = MetricsResult()

    if not metrics_text or not metrics_text.strip():
        return result

    # Try JSON format first
    try:
        data = json.loads(metrics_text)
        if isinstance(data, dict):
            result.parsed_metrics = {k: _to_float(v) for k, v in data.items() if _to_float(v) is not None}
        elif isinstance(data, list):
            for item in data:
                if isinstance(item, dict):
                    for k, v in item.items():
                        val = _to_float(v)
                        if val is not None:
                            result.parsed_metrics[k] = val
    except (json.JSONDecodeError, TypeError):
        # Parse key=value or key: value formats
        result.parsed_metrics = _parse_text_metrics(metrics_text)

    # Check thresholds
    for metric_name, value in result.parsed_metrics.items():
        normalized = _normalize_metric_name(metric_name)
        if normalized in METRIC_THRESHOLDS:
            threshold = METRIC_THRESHOLDS[normalized]
            if value >= threshold["critical"]:
                result.anomalies.append({
                    "metric": metric_name,
                    "value": value,
                    "threshold": threshold["critical"],
                    "level": "critical",
                    "label": threshold["label"],
                    "unit": threshold["unit"],
                    "message": f"{threshold['label']} is critically high at {value}{threshold['unit']} (threshold: {threshold['critical']}{threshold['unit']})"
                })
            elif value >= threshold["warning"]:
                result.anomalies.append({
                    "metric": metric_name,
                    "value": value,
                    "threshold": threshold["warning"],
                    "level": "warning",
                    "label": threshold["label"],
                    "unit": threshold["unit"],
                    "message": f"{threshold['label']} is elevated at {value}{threshold['unit']} (threshold: {threshold['warning']}{threshold['unit']})"
                })

    # Detect correlations
    result.correlations = _detect_correlations(result.anomalies)

    # Detect trends from text
    result.trends = _detect_trends(metrics_text)

    return result


def _parse_text_metrics(text: str) -> dict:
    """Parse metrics from text formats (key=value, key: value, CSV-like)."""
    metrics = {}
    lines = text.strip().split("\n")
    for line in lines:
        line = line.strip()
        if not line or line.startswith("#"):
            continue

        # key=value or key: value
        match = re.match(r"([a-zA-Z_][\w./-]*)\s*[:=]\s*([\d.]+)\s*(%|ms|s|MB|GB|KB|ops/s|count|req/s)?", line)
        if match:
            name = match.group(1).strip()
            val = _to_float(match.group(2))
            if val is not None:
                metrics[name] = val
            continue

        # "CPU Usage: 95%" style
        match = re.match(r"(.+?):\s*([\d.]+)\s*(%|ms|s|MB|GB|KB)?", line)
        if match:
            name = match.group(1).strip().lower().replace(" ", "_")
            val = _to_float(match.group(2))
            if val is not None:
                metrics[name] = val

    return metrics


def _normalize_metric_name(name: str) -> str:
    """Normalize metric name for threshold lookup."""
    name = name.lower().strip()
    name = re.sub(r"[.\-/]", "_", name)
    name = re.sub(r"_+", "_", name)
    # Remove common prefixes
    for prefix in ["node_", "container_", "process_", "system_", "app_", "service_"]:
        if name.startswith(prefix):
            stripped = name[len(prefix):]
            if stripped in METRIC_THRESHOLDS:
                return stripped
    return name


def _detect_correlations(anomalies: list) -> list:
    """Detect correlated anomalies."""
    correlations = []
    categories = [a.get("label", "") for a in anomalies]

    if "CPU Usage" in categories and "Latency" in categories:
        correlations.append({
            "type": "cpu_latency",
            "description": "High CPU usage correlates with increased latency — likely CPU-bound bottleneck",
            "metrics": ["CPU Usage", "Latency"]
        })

    if "Memory Usage" in categories and "GC Pause Time" in categories:
        correlations.append({
            "type": "memory_gc",
            "description": "High memory with GC pressure — potential memory leak causing GC overhead",
            "metrics": ["Memory Usage", "GC Pause Time"]
        })

    if "DB Connection Pool" in categories and "Latency" in categories:
        correlations.append({
            "type": "db_latency",
            "description": "DB connection pool exhaustion causing increased latency",
            "metrics": ["DB Connection Pool", "Latency"]
        })

    if "Error Rate" in categories and "Latency" in categories:
        correlations.append({
            "type": "error_latency",
            "description": "Rising error rates with latency spikes — cascading failure pattern",
            "metrics": ["Error Rate", "Latency"]
        })

    if "Disk Usage" in categories:
        correlations.append({
            "type": "disk_pressure",
            "description": "High disk usage may cause I/O bottlenecks and service degradation",
            "metrics": ["Disk Usage"]
        })

    return correlations


def _detect_trends(text: str) -> list:
    """Detect trend descriptions in metrics text."""
    trends = []
    trend_keywords = [
        (r"increas(ing|ed|e)", "increasing"),
        (r"decreas(ing|ed|e)", "decreasing"),
        (r"spike|spik(ed|ing)", "spike"),
        (r"grow(ing|th|n)", "growing"),
        (r"drop(ped|ping)?", "dropping"),
        (r"gradual(ly)?", "gradual"),
        (r"sudden(ly)?", "sudden"),
        (r"steady|stable|flat", "stable"),
    ]
    for pattern, trend_type in trend_keywords:
        if re.search(pattern, text, re.IGNORECASE):
            # Try to extract context around the keyword
            for match in re.finditer(pattern, text, re.IGNORECASE):
                start = max(0, match.start() - 50)
                end = min(len(text), match.end() + 50)
                context = text[start:end].strip()
                trends.append({"type": trend_type, "context": context})
                break
    return trends


def _to_float(val) -> Optional[float]:
    """Safely convert to float."""
    try:
        return float(val)
    except (ValueError, TypeError):
        return None
