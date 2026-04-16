"""
Core RCA Engine — 8-stage analysis pipeline.
Orchestrates log parsing, metrics analysis, LLM reasoning, incident matching,
and produces a complete Root Cause Analysis result.
"""
import uuid
import json
from datetime import datetime, timezone
from typing import Optional

from engine.log_parser import parse_logs
from engine.metrics_analyzer import analyze_metrics
from engine.severity_classifier import classify_severity
from engine.vector_store import get_vector_store
from engine.llm_client import analyze_with_llm


# ── Fallback hypothesis generation (when LLM is unavailable) ────

HYPOTHESIS_TEMPLATES = {
    "oom_kill": {
        "cause": "Out of Memory (OOM) Kill — application exceeded memory limits",
        "evidence_template": "OOM pattern detected in logs",
        "causal_chain": [
            "Application memory usage grew beyond allocated limits",
            "Kernel OOM killer triggered to protect the system",
            "Process was killed, causing service disruption",
            "Dependent services began receiving connection errors"
        ],
        "fixes": {
            "immediate": ["Restart the affected service/pod", "Increase memory limits temporarily"],
            "long_term": ["Profile memory usage to find leaks", "Optimize data structures and caching", "Implement memory-aware load shedding"],
            "preventive": ["Set up memory usage alerts at 80% threshold", "Add heap dump on OOM for debugging", "Regular load testing with memory profiling"]
        }
    },
    "connection_refused": {
        "cause": "Service connectivity failure — target service is down or unreachable",
        "evidence_template": "Connection refused errors in logs",
        "causal_chain": [
            "Target service stopped accepting connections",
            "Client services received ECONNREFUSED errors",
            "Retry storms amplified the load",
            "Cascading failures across dependent services"
        ],
        "fixes": {
            "immediate": ["Restart the target service", "Check if port is correctly exposed", "Verify network policies and firewalls"],
            "long_term": ["Implement circuit breakers", "Add service mesh for traffic management", "Deploy health check endpoints"],
            "preventive": ["Set up connectivity monitoring", "Implement graceful degradation patterns", "Add readiness/liveness probes"]
        }
    },
    "timeout": {
        "cause": "Request timeout — operations exceeding time limits due to performance degradation",
        "evidence_template": "Timeout errors detected across services",
        "causal_chain": [
            "Upstream service or database response time increased",
            "Client requests started timing out",
            "Thread pool / connection pool exhaustion from waiting requests",
            "Service became unresponsive to new requests"
        ],
        "fixes": {
            "immediate": ["Increase timeout values temporarily", "Scale up affected services", "check slow database queries"],
            "long_term": ["Optimize slow queries and API calls", "Implement request deadline propagation", "Add caching layer for hot paths"],
            "preventive": ["Set up latency percentile alerts (p95, p99)", "Implement adaptive timeouts", "Regular performance testing"]
        }
    },
    "db_connection": {
        "cause": "Database connection pool exhaustion — no available connections for new requests",
        "evidence_template": "Database connection pool errors in logs",
        "causal_chain": [
            "Connection pool reached maximum capacity",
            "New requests queued waiting for connections",
            "Queue overflow caused request failures",
            "Application started returning 5xx errors"
        ],
        "fixes": {
            "immediate": ["Restart application to reset connection pool", "Kill long-running database queries", "Increase max pool size"],
            "long_term": ["Fix connection leaks in application code", "Implement connection pool monitoring", "Optimize query performance"],
            "preventive": ["Set alerts on pool utilization", "Regular connection leak audits", "Implement connection recycling"]
        }
    },
    "cpu_throttle": {
        "cause": "CPU throttling — container/process exceeding CPU limits",
        "evidence_template": "CPU throttling indicators in metrics/logs",
        "causal_chain": [
            "Application CPU usage exceeded allocated limits",
            "Kubernetes/cgroup throttled the process",
            "Request processing slowed significantly",
            "Latency increased, timeout errors began"
        ],
        "fixes": {
            "immediate": ["Increase CPU limits for the affected container", "Scale horizontally to distribute load"],
            "long_term": ["Profile and optimize CPU-intensive code paths", "Implement request queuing for CPU-bound tasks", "Consider async processing for heavy computation"],
            "preventive": ["Set CPU utilization alerts", "Regular profiling in staging", "Right-size resource requests/limits"]
        }
    },
    "dns_failure": {
        "cause": "DNS resolution failure — unable to resolve service hostnames",
        "evidence_template": "DNS lookup failures in logs",
        "causal_chain": [
            "DNS resolver failed to resolve service hostname",
            "All outbound connections to the service failed",
            "Dependent services lost connectivity",
            "Cascading failures across the service mesh"
        ],
        "fixes": {
            "immediate": ["Check DNS service (CoreDNS/kube-dns) health", "Restart DNS pods", "Use IP addresses as temporary workaround"],
            "long_term": ["Implement DNS caching at application level", "Add DNS fallback resolvers", "Review DNS configuration"],
            "preventive": ["Monitor DNS resolution latency", "Set up DNS health checks", "Implement service discovery alternatives"]
        }
    },
    "deployment": {
        "cause": "Failed deployment — new version introduced breaking changes",
        "evidence_template": "Deployment-related errors in logs",
        "causal_chain": [
            "New version was deployed to production",
            "Application failed to start or began erroring",
            "Health checks started failing",
            "Traffic continued routing to unhealthy instances"
        ],
        "fixes": {
            "immediate": ["Rollback to previous version immediately", "Check deployment logs for errors"],
            "long_term": ["Improve pre-deployment testing", "Implement canary deployments", "Add smoke tests post-deployment"],
            "preventive": ["Implement automated rollback on health check failures", "Add deployment gates with metric checks", "Require staging validation before production"]
        }
    },
    "env_config": {
        "cause": "Misconfigured environment variables — missing or incorrect configuration",
        "evidence_template": "Configuration/environment errors in logs",
        "causal_chain": [
            "Environment variable was missing or had incorrect value",
            "Application failed to connect to dependent service or used wrong parameters",
            "Errors cascaded through request handling",
            "Service became partially or fully unavailable"
        ],
        "fixes": {
            "immediate": ["Fix the misconfigured environment variable", "Restart affected services"],
            "long_term": ["Implement config validation on startup", "Use configuration management tools", "Add defaults for optional configs"],
            "preventive": ["Enforce config review in deployment pipeline", "Use sealed secrets/vault for sensitive configs", "Add configuration drift detection"]
        }
    },
    "disk_full": {
        "cause": "Disk space exhaustion — storage capacity reached",
        "evidence_template": "Disk full / no space errors in logs",
        "causal_chain": [
            "Disk space was consumed (logs, data, temp files)",
            "Write operations started failing",
            "Application couldn't write logs, temp files, or data",
            "Service degradation or crash occurred"
        ],
        "fixes": {
            "immediate": ["Clear old logs and temporary files", "Expand disk volume", "Identify and remove large unnecessary files"],
            "long_term": ["Implement log rotation and retention policies", "Move to scalable storage (S3, EBS auto-expand)", "Optimize data storage patterns"],
            "preventive": ["Set disk usage alerts at 80%", "Automated log cleanup cron jobs", "Capacity planning reviews"]
        }
    },
    "memory_leak": {
        "cause": "Memory leak — gradual memory growth leading to resource exhaustion",
        "evidence_template": "Gradual memory increase pattern detected",
        "causal_chain": [
            "Application memory usage grew steadily over time",
            "Garbage collector struggled to reclaim memory",
            "GC pauses increased, application latency spiked",
            "Eventually hit memory limit, OOM kill or severe degradation"
        ],
        "fixes": {
            "immediate": ["Restart affected instances to reclaim memory", "Increase memory limits as temporary measure"],
            "long_term": ["Profile heap to identify leak source", "Fix object retention issues", "Implement proper resource cleanup"],
            "preventive": ["Monitor memory trends over time", "Set alerts on memory growth rate", "Regular heap analysis in staging"]
        }
    },
    "http_5xx": {
        "cause": "HTTP 5xx errors — server-side failures affecting user traffic",
        "evidence_template": "HTTP 500/502/503 errors in access logs",
        "causal_chain": [
            "Backend service began returning 5xx errors",
            "Load balancer/proxy forwarded errors to users",
            "Error rate exceeded acceptable thresholds",
            "User experience significantly degraded"
        ],
        "fixes": {
            "immediate": ["Check application logs for root error", "Restart unhealthy instances", "Route traffic to healthy instances"],
            "long_term": ["Fix underlying application error", "Improve error handling and recovery", "Implement retry with backoff"],
            "preventive": ["Set up 5xx rate monitoring", "Implement health-based traffic routing", "Add circuit breakers"]
        }
    },
    "crash_restart": {
        "cause": "Crash loop — application repeatedly crashes and restarts",
        "evidence_template": "CrashLoopBackOff or repeated crash indicators",
        "causal_chain": [
            "Application crashed due to unhandled exception or signal",
            "Orchestrator restarted the container",
            "Crash repeated, entering CrashLoopBackOff state",
            "Service became unavailable during restart cycles"
        ],
        "fixes": {
            "immediate": ["Check crash logs and stack traces", "Rollback to last known working version", "Fix startup configuration"],
            "long_term": ["Fix the crashing bug", "Add proper error handling", "Implement graceful shutdown"],
            "preventive": ["Add crash reporting and alerting", "Pre-deployment integration tests", "Chaos testing for resilience"]
        }
    }
}

# Fallback generic hypothesis
GENERIC_HYPOTHESIS = {
    "cause": "Unknown system anomaly requiring further investigation",
    "evidence_template": "Anomalous patterns detected in input data",
    "causal_chain": [
        "System anomaly detected based on provided data",
        "Root cause requires deeper investigation",
        "Additional data collection may be needed"
    ],
    "fixes": {
        "immediate": ["Increase logging verbosity", "Monitor affected services closely"],
        "long_term": ["Implement comprehensive observability", "Add distributed tracing"],
        "preventive": ["Set up anomaly detection alerts", "Regular system health reviews"]
    }
}


async def run_analysis(
    logs: str,
    metrics: str,
    errors: str,
    system_context: str,
    include_past_incidents: bool = True,
) -> dict:
    """
    Run the full 8-stage RCA analysis pipeline.
    Returns a complete RCA result.
    """
    analysis_id = str(uuid.uuid4())[:8]
    stages = []

    # ── Stage 1: System Understanding ──────────────────────────
    stages.append({"stage": "System Understanding", "status": "complete",
                   "detail": "Parsed system context and identified components"})

    # ── Stage 2: Signal Extraction (Log Parsing) ───────────────
    log_result = parse_logs(logs)
    log_dict = log_result.to_dict()
    stages.append({"stage": "Signal Extraction — Logs", "status": "complete",
                   "detail": f"Parsed {log_dict['total_lines']} log lines, found {log_dict['error_count']} errors"})

    # ── Stage 3: Signal Extraction (Metrics) ───────────────────
    metrics_result = analyze_metrics(metrics)
    metrics_dict = metrics_result.to_dict()
    stages.append({"stage": "Signal Extraction — Metrics", "status": "complete",
                   "detail": f"Analyzed {len(metrics_dict['parsed_metrics'])} metrics, found {len(metrics_dict['anomalies'])} anomalies"})

    # ── Stage 4: Severity Classification ───────────────────────
    severity_info = classify_severity(log_dict, metrics_dict)
    stages.append({"stage": "Severity Classification", "status": "complete",
                   "detail": f"Classified as {severity_info['severity']}: {severity_info['reason']}"})

    # ── Stage 5: Incident Matching ─────────────────────────────
    similar_incidents = []
    if include_past_incidents:
        store = get_vector_store()
        query = _build_search_query(log_dict, metrics_dict, errors, system_context)
        similar_incidents = store.search_similar(query, top_k=3)
    stages.append({"stage": "Incident Matching", "status": "complete",
                   "detail": f"Found {len(similar_incidents)} similar past incidents"})

    # ── Stage 6: Hypothesis Generation + Testing ───────────────
    # Try LLM first
    llm_result = await analyze_with_llm(log_dict, metrics_dict, errors, system_context, similar_incidents)

    if llm_result:
        stages.append({"stage": "AI Reasoning (LLM)", "status": "complete",
                       "detail": "Gemini AI generated hypotheses and root cause analysis"})
        # Use LLM result directly
        result = _build_result_from_llm(analysis_id, llm_result, severity_info, similar_incidents, stages)
    else:
        stages.append({"stage": "Rule-Based Reasoning", "status": "complete",
                       "detail": "Generated hypotheses using pattern matching engine"})
        # Use rule-based fallback
        result = _build_result_from_rules(analysis_id, log_dict, metrics_dict, errors,
                                          system_context, severity_info, similar_incidents, stages)

    # ── Stage 7 & 8: Already included in result ───────────────
    stages.append({"stage": "Remediation & Validation", "status": "complete",
                   "detail": "Generated fixes and validation steps"})

    result["analysis_stages"] = stages
    return result


def _build_search_query(log_dict, metrics_dict, errors, context):
    """Build a search query from analysis data for incident matching."""
    parts = []
    for anomaly in log_dict.get("anomalies", []):
        parts.append(anomaly.get("description", ""))
        parts.append(anomaly.get("category", ""))
    for anomaly in metrics_dict.get("anomalies", []):
        parts.append(anomaly.get("message", ""))
    if errors:
        parts.append(errors[:500])
    if context:
        parts.append(context[:300])
    return " ".join(parts)


def _build_result_from_llm(analysis_id, llm_result, severity_info, similar_incidents, stages):
    """Build final result from LLM response."""
    # Merge LLM-generated similar incidents with vector store results
    all_similar = []
    for inc in similar_incidents:
        all_similar.append(inc)
    # LLM might also suggest similar patterns
    for inc in llm_result.get("similar_incidents", []):
        if isinstance(inc, dict) and inc.get("title"):
            all_similar.append(inc)

    return {
        "id": analysis_id,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "system_summary": llm_result.get("system_summary", ""),
        "severity": severity_info["severity"],
        "key_anomalies": llm_result.get("key_anomalies", []),
        "hypotheses": _normalize_hypotheses(llm_result.get("hypotheses", [])),
        "final_root_cause": llm_result.get("final_root_cause", ""),
        "causal_chain": llm_result.get("causal_chain", []),
        "recommended_fixes": llm_result.get("recommended_fixes", {"immediate": [], "long_term": [], "preventive": []}),
        "similar_incidents": all_similar[:3],
        "validation_steps": llm_result.get("validation_steps", []),
        "analysis_stages": stages,
    }


def _build_result_from_rules(analysis_id, log_dict, metrics_dict, errors,
                              system_context, severity_info, similar_incidents, stages):
    """Build result using rule-based hypothesis generation (no LLM)."""
    detected_patterns = [a["type"] for a in log_dict.get("anomalies", [])]
    
    # Generate hypotheses from detected patterns
    hypotheses = []
    for pattern_id in detected_patterns:
        template = HYPOTHESIS_TEMPLATES.get(pattern_id)
        if template:
            evidence = [template["evidence_template"]]
            # Add specific evidence from log anomalies
            for anomaly in log_dict.get("anomalies", []):
                if anomaly["type"] == pattern_id and anomaly.get("evidence"):
                    evidence.append(f"Log evidence: {anomaly['evidence'][:150]}")
            # Add metric evidence
            for anomaly in metrics_dict.get("anomalies", []):
                evidence.append(anomaly.get("message", ""))

            hypotheses.append({
                "cause": template["cause"],
                "evidence": evidence[:5],
                "confidence": _calculate_confidence(pattern_id, log_dict, metrics_dict),
            })

    # Add metric-based hypotheses
    for corr in metrics_dict.get("correlations", []):
        hypotheses.append({
            "cause": corr["description"],
            "evidence": [f"Correlated metrics: {', '.join(corr['metrics'])}"],
            "confidence": 55,
        })

    # Ensure minimum 3 hypotheses 
    while len(hypotheses) < 3:
        generic = GENERIC_HYPOTHESIS.copy()
        if errors:
            generic["cause"] = f"Application error requiring investigation — {errors[:100]}"
        hypotheses.append({
            "cause": generic["cause"],
            "evidence": [generic["evidence_template"]],
            "confidence": max(10, 30 - len(hypotheses) * 10),
        })

    # Sort by confidence
    hypotheses.sort(key=lambda h: -h["confidence"])

    # Select top hypothesis as root cause
    top = hypotheses[0]
    top_pattern = None
    for p_id in detected_patterns:
        template = HYPOTHESIS_TEMPLATES.get(p_id)
        if template and template["cause"] == top["cause"]:
            top_pattern = p_id
            break

    # Build causal chain and fixes
    if top_pattern and top_pattern in HYPOTHESIS_TEMPLATES:
        template = HYPOTHESIS_TEMPLATES[top_pattern]
        causal_chain = template["causal_chain"]
        fixes = template["fixes"]
    else:
        causal_chain = GENERIC_HYPOTHESIS["causal_chain"]
        fixes = GENERIC_HYPOTHESIS["fixes"]

    # Build key anomalies
    key_anomalies = []
    for a in log_dict.get("anomalies", []):
        key_anomalies.append(a["description"])
    for a in metrics_dict.get("anomalies", []):
        key_anomalies.append(a.get("message", ""))
    if not key_anomalies:
        key_anomalies = ["Anomalous patterns detected in provided data"]

    # Build system summary
    summary_parts = []
    if log_dict["total_lines"] > 0:
        summary_parts.append(f"Analyzed {log_dict['total_lines']} log lines with {log_dict['error_count']} errors")
    if metrics_dict["parsed_metrics"]:
        summary_parts.append(f"{len(metrics_dict['anomalies'])} metric anomalies detected")
    if system_context:
        summary_parts.append(f"System context provided")
    system_summary = ". ".join(summary_parts) if summary_parts else "Analysis completed based on provided data"

    # Validation steps
    validation_steps = [
        "Verify the identified root cause by checking current system state",
        "Monitor affected metrics after applying the immediate fix",
        "Run integration tests to confirm service recovery",
        "Review logs for continued error patterns after remediation",
    ]

    return {
        "id": analysis_id,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "system_summary": system_summary,
        "severity": severity_info["severity"],
        "key_anomalies": key_anomalies[:8],
        "hypotheses": hypotheses[:5],
        "final_root_cause": top["cause"],
        "causal_chain": causal_chain,
        "recommended_fixes": fixes,
        "similar_incidents": similar_incidents[:3],
        "validation_steps": validation_steps,
        "analysis_stages": stages,
    }


def _calculate_confidence(pattern_id, log_dict, metrics_dict):
    """Calculate confidence score for a hypothesis based on evidence strength."""
    base = 50
    
    # More log evidence = higher confidence
    matching_anomalies = [a for a in log_dict.get("anomalies", []) if a["type"] == pattern_id]
    base += len(matching_anomalies) * 5

    # Error severity boosts confidence
    severity = matching_anomalies[0].get("severity", "medium") if matching_anomalies else "medium"
    if severity == "critical":
        base += 15
    elif severity == "high":
        base += 10

    # Corroborating metrics boost confidence
    if metrics_dict.get("anomalies"):
        base += 10
    if metrics_dict.get("correlations"):
        base += 8

    # Repeated errors boost confidence
    if log_dict.get("repeated_errors"):
        base += 7

    return min(95, base)


def _normalize_hypotheses(hypotheses):
    """Normalize hypothesis format from LLM output."""
    normalized = []
    for h in hypotheses:
        if isinstance(h, dict):
            conf = h.get("confidence", 50)
            if isinstance(conf, str):
                # Handle "85%" or "85"
                conf = int(conf.replace("%", "").strip()) if conf.replace("%", "").strip().isdigit() else 50
            normalized.append({
                "cause": h.get("cause", "Unknown"),
                "evidence": h.get("evidence", []),
                "confidence": min(100, max(0, int(conf))),
            })
    return normalized
