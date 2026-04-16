"""
Log Parser Module — Parses multiple log formats and extracts anomalies.
Supports: syslog, JSON logs, plain text, stack traces.
"""
import re
from datetime import datetime
from typing import Optional


# Common error patterns in DevOps systems
ERROR_PATTERNS = {
    "oom_kill": {
        "patterns": [r"OOM|Out[_ ]of[_ ]Memory|oom-killer|Cannot allocate memory|MemoryError"],
        "category": "Memory",
        "severity": "critical",
        "description": "Out of Memory condition detected"
    },
    "connection_refused": {
        "patterns": [r"Connection refused|ECONNREFUSED|connection reset|ECONNRESET"],
        "category": "Network",
        "severity": "high",
        "description": "Connection refused or reset"
    },
    "timeout": {
        "patterns": [r"[Tt]imeout|ETIMEDOUT|timed? ?out|deadline exceeded|context deadline"],
        "category": "Latency",
        "severity": "high",
        "description": "Operation timeout detected"
    },
    "disk_full": {
        "patterns": [r"No space left|disk full|ENOSPC|filesystem full"],
        "category": "Storage",
        "severity": "critical",
        "description": "Disk space exhaustion"
    },
    "permission_denied": {
        "patterns": [r"[Pp]ermission denied|EACCES|403 [Ff]orbidden|[Aa]ccess denied|[Uu]nauthorized"],
        "category": "Auth",
        "severity": "medium",
        "description": "Permission or access denied"
    },
    "db_connection": {
        "patterns": [r"too many connections|connection pool|max_connections|pool exhausted|SQLSTATE|deadlock"],
        "category": "Database",
        "severity": "critical",
        "description": "Database connection issue"
    },
    "cpu_throttle": {
        "patterns": [r"CPU throttl|cpu\.cfs_quota|nr_throttled|CPU limit|cpu pressure"],
        "category": "CPU",
        "severity": "high",
        "description": "CPU throttling detected"
    },
    "crash_restart": {
        "patterns": [r"CrashLoopBackOff|Segmentation fault|SIGSEGV|SIGKILL|core dumped|crash|panic"],
        "category": "Crash",
        "severity": "critical",
        "description": "Process crash or restart loop"
    },
    "dns_failure": {
        "patterns": [r"DNS|NXDOMAIN|name resolution|resolve host|getaddrinfo|lookup.*failed"],
        "category": "DNS",
        "severity": "high",
        "description": "DNS resolution failure"
    },
    "deployment": {
        "patterns": [r"[Dd]eploy|rollback|rolling update|image pull|ImagePullBackOff|ErrImagePull"],
        "category": "Deployment",
        "severity": "medium",
        "description": "Deployment-related issue"
    },
    "env_config": {
        "patterns": [r"env(ironment)? var|config(uration)?.*missing|undefined.*variable|KeyError|not set|missing key"],
        "category": "Configuration",
        "severity": "medium",
        "description": "Environment/configuration issue"
    },
    "scaling": {
        "patterns": [r"[Ss]caling|HPA|autoscal|replica|pod.*pending|Insufficient|resource quota"],
        "category": "Scaling",
        "severity": "high",
        "description": "Scaling or resource issue"
    },
    "http_5xx": {
        "patterns": [r"HTTP[/ ]5\d\d|status[=: ]5\d\d|Internal Server Error|502 Bad Gateway|503 Service Unavailable|504 Gateway"],
        "category": "HTTP",
        "severity": "high",
        "description": "HTTP 5xx server error"
    },
    "memory_leak": {
        "patterns": [r"[Mm]emory leak|heap.*grow|GC overhead|garbage collect.*pressure|RSS.*increasing"],
        "category": "Memory",
        "severity": "high",
        "description": "Potential memory leak"
    },
    "rate_limit": {
        "patterns": [r"[Rr]ate limit|429|throttl|too many requests|quota exceeded"],
        "category": "RateLimit",
        "severity": "medium",
        "description": "Rate limiting triggered"
    }
}

# Log severity levels
LOG_LEVELS = {
    "FATAL": 5, "CRITICAL": 5, "EMERG": 5, "ALERT": 5,
    "ERROR": 4, "ERR": 4,
    "WARN": 3, "WARNING": 3,
    "INFO": 2, "NOTICE": 2,
    "DEBUG": 1, "TRACE": 1
}


class LogParseResult:
    """Result of log parsing."""
    def __init__(self):
        self.total_lines = 0
        self.error_count = 0
        self.warning_count = 0
        self.anomalies = []          # list of detected anomaly dicts
        self.error_patterns = []     # matched error pattern categories
        self.timestamps = []         # extracted timestamps
        self.repeated_errors = []    # frequently repeated error messages
        self.severity_distribution = {"FATAL": 0, "ERROR": 0, "WARN": 0, "INFO": 0, "DEBUG": 0}
        self.raw_errors = []         # raw error lines
        self.stack_traces = []       # detected stack traces

    def to_dict(self):
        return {
            "total_lines": self.total_lines,
            "error_count": self.error_count,
            "warning_count": self.warning_count,
            "anomalies": self.anomalies,
            "error_patterns": self.error_patterns,
            "repeated_errors": self.repeated_errors[:5],
            "severity_distribution": self.severity_distribution,
            "stack_trace_count": len(self.stack_traces),
            "raw_errors": self.raw_errors[:10]
        }


def parse_logs(log_text: str) -> LogParseResult:
    """
    Parse log text and extract anomalies, patterns, and severity distribution.
    """
    result = LogParseResult()

    if not log_text or not log_text.strip():
        return result

    lines = log_text.strip().split("\n")
    result.total_lines = len(lines)

    error_counter = {}
    current_stack_trace = []
    in_stack_trace = False

    for line in lines:
        line_stripped = line.strip()
        if not line_stripped:
            continue

        # Detect log level
        level = _extract_log_level(line_stripped)
        if level:
            norm = _normalize_level(level)
            result.severity_distribution[norm] = result.severity_distribution.get(norm, 0) + 1
            if norm == "ERROR" or norm == "FATAL":
                result.error_count += 1
                result.raw_errors.append(line_stripped[:200])
            elif norm == "WARN":
                result.warning_count += 1

        # Detect timestamps
        ts = _extract_timestamp(line_stripped)
        if ts:
            result.timestamps.append(ts)

        # Stack trace detection
        if re.search(r"(Traceback|Exception|^\s+at\s|Caused by:|^\s+File \")", line_stripped):
            in_stack_trace = True
            current_stack_trace.append(line_stripped)
        elif in_stack_trace:
            if re.match(r"^\s", line_stripped) or re.search(r"(^\s+at\s|^\s+\.\.\.)", line_stripped):
                current_stack_trace.append(line_stripped)
            else:
                if current_stack_trace:
                    result.stack_traces.append("\n".join(current_stack_trace))
                current_stack_trace = []
                in_stack_trace = False

        # Count repeated errors
        if level and _normalize_level(level) in ("ERROR", "FATAL"):
            # Normalize the error message for dedup
            msg = re.sub(r"\d{4}[-/]\d{2}[-/]\d{2}[T ]\d{2}:\d{2}:\d{2}", "", line_stripped)
            msg = re.sub(r"\b\d+\b", "N", msg)[:120]
            error_counter[msg] = error_counter.get(msg, 0) + 1

        # Match against known error patterns
        for pattern_id, pattern_info in ERROR_PATTERNS.items():
            for p in pattern_info["patterns"]:
                if re.search(p, line_stripped, re.IGNORECASE):
                    anomaly = {
                        "type": pattern_id,
                        "category": pattern_info["category"],
                        "severity": pattern_info["severity"],
                        "description": pattern_info["description"],
                        "evidence": line_stripped[:200]
                    }
                    # Avoid duplicate pattern types
                    if not any(a["type"] == pattern_id for a in result.anomalies):
                        result.anomalies.append(anomaly)
                    if pattern_id not in result.error_patterns:
                        result.error_patterns.append(pattern_id)
                    break

    # Finish any remaining stack trace
    if current_stack_trace:
        result.stack_traces.append("\n".join(current_stack_trace))

    # Find repeated errors (appearing 2+ times)
    for msg, count in sorted(error_counter.items(), key=lambda x: -x[1]):
        if count >= 2:
            result.repeated_errors.append({"message": msg, "count": count})

    return result


def _extract_log_level(line: str) -> Optional[str]:
    """Extract log level from a log line."""
    # Format: [ERROR], level=ERROR, ERROR:, etc.
    match = re.search(
        r"\b(FATAL|CRITICAL|EMERG|ALERT|ERROR|ERR|WARN(?:ING)?|INFO|NOTICE|DEBUG|TRACE)\b",
        line, re.IGNORECASE
    )
    return match.group(1).upper() if match else None


def _normalize_level(level: str) -> str:
    """Normalize log level to one of: FATAL, ERROR, WARN, INFO, DEBUG."""
    level = level.upper()
    if level in ("FATAL", "CRITICAL", "EMERG", "ALERT"):
        return "FATAL"
    if level in ("ERROR", "ERR"):
        return "ERROR"
    if level in ("WARN", "WARNING"):
        return "WARN"
    if level in ("INFO", "NOTICE"):
        return "INFO"
    return "DEBUG"


def _extract_timestamp(line: str) -> Optional[str]:
    """Try to extract a timestamp from a log line."""
    patterns = [
        r"\d{4}[-/]\d{2}[-/]\d{2}[T ]\d{2}:\d{2}:\d{2}",
        r"\w{3}\s+\d{1,2}\s+\d{2}:\d{2}:\d{2}",
        r"\d{10,13}",  # epoch
    ]
    for p in patterns:
        m = re.search(p, line)
        if m:
            return m.group(0)
    return None
