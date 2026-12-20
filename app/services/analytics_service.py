
from collections import Counter, defaultdict
from datetime import datetime, date

from sqlalchemy.orm import Session

from app.models.bug import Bug
from app.services.bug_clustering_service import get_bug_clusters


def clean_value(value) -> str:
    """Normalize analytics values."""
    if value is None:
        return "Unknown"

    value = str(value).strip()
    return value if value else "Unknown"


def get_distribution(values: list) -> list[dict]:
    """Generate category-wise counts and percentages."""
    counts = Counter(clean_value(value) for value in values)
    total = sum(counts.values())

    return [
        {
            "name": name,
            "count": count,
            "percentage": round((count / total) * 100, 2)
            if total else 0,
        }
        for name, count in counts.most_common()
    ]


def get_month_key(created_at: datetime) -> str:
    """Convert timestamp into YYYY-MM format."""
    return created_at.strftime("%Y-%m")


def classify_root_cause(
    root_cause: dict,
    log_analysis: dict,
) -> str:
    """Classify root-cause hypotheses using existing agent output."""

    root_cause_text = clean_value(
        root_cause.get("root_cause")
    ).lower()

    exception_type = clean_value(
        log_analysis.get("exception_type")
    )

    if "insufficient historical evidence" in root_cause_text:
        return "Insufficient Historical Evidence"

    if exception_type == "NullPointerException":
        return "Null Reference Failure"

    if exception_type == "ConnectionError":
        return "Backend/Service Connectivity Failure"

    if (
        "error message" in root_cause_text
        or "error-message" in root_cause_text
    ):
        return "Error Message Based Failure"

    if (
        "most similar historical defect" in root_cause_text
        or "historical defect" in root_cause_text
    ):
        return "Historical Defect Based Hypothesis"

    return "Other Root Cause"


def classify_remediation(text: str) -> str:
    """Group recommended fixes into recurring remediation themes."""

    text = clean_value(text).lower()

    if text == "unknown":
        return "Unknown"

    patterns = {
        "Database/Connectivity": [
            "database", "connection", "connectivity",
            "network", "timeout", "firewall",
        ],
        "Null Handling": [
            "null", "initializ", "object reference",
        ],
        "Authentication/Security": [
            "authentication", "authorization",
            "login", "credential", "password", "security",
        ],
        "Configuration": [
            "configuration", "config", "setting",
            "environment variable", "connection string",
        ],
        "Error Handling/Logging": [
            "error handling", "exception handling",
            "logging", "log statements", "error message",
        ],
        "Performance/Resources": [
            "performance", "resource", "memory",
            "cpu", "optimization", "pool size",
        ],
        "Validation": [
            "validation", "validate", "input check",
            "sanitiz",
        ],
        "UI/Layout": [
            "css", "alignment", "layout", "styling",
            "interface", "button",
        ],
        "Testing/Debugging": [
            "test", "debug", "reproduce", "unit test",
        ],
    }

    for category, keywords in patterns.items():
        if any(keyword in text for keyword in keywords):
            return category

    return "Other Remediation"


def matches_filter(value, filter_value: str | None) -> bool:
    """Case-insensitive exact match for optional filters."""
    if not filter_value:
        return True

    return clean_value(value).casefold() == filter_value.strip().casefold()


def get_defect_analytics(
    db: Session,
    months: int = 12,
    component: str | None = None,
    severity: str | None = None,
    priority: str | None = None,
    exception_type: str | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
) -> dict:
    """Generate defect pattern analytics with optional filters."""

    bugs = (
        db.query(Bug)
        .order_by(Bug.created_at.asc())
        .all()
    )

    # Apply component, severity, priority and date filters.
    filtered_bugs = []

    for bug in bugs:

        if not matches_filter(bug.component, component):
            continue

        if not matches_filter(bug.severity, severity):
            continue

        if not matches_filter(bug.priority, priority):
            continue

        if start_date or end_date:

            if not bug.created_at:
                continue

            bug_date = bug.created_at.date()

            if start_date and bug_date < start_date:
                continue

            if end_date and bug_date > end_date:
                continue

        filtered_bugs.append(bug)

    # Apply exception type filter using log analysis output.
    if exception_type:

        exception_filtered_bugs = []

        for bug in filtered_bugs:

            analysis = bug.analysis_result or {}

            if not isinstance(analysis, dict):
                continue

            log_analysis = analysis.get("log_analysis") or {}

            if not isinstance(log_analysis, dict):
                continue

            if matches_filter(
                log_analysis.get("exception_type"),
                exception_type,
            ):
                exception_filtered_bugs.append(bug)

        filtered_bugs = exception_filtered_bugs

    total_bugs = len(filtered_bugs)

    severity_values = []
    priority_values = []
    component_values = []
    language_values = []

    exception_counter = Counter()
    root_cause_counter = Counter()
    monthly_counter = defaultdict(int)

    # Component-wise monthly trends.
    component_monthly_counter = defaultdict(Counter)

    # Duplicate analytics.
    duplicate_counter = Counter()

    duplicate_checked = 0
    duplicate_bugs = 0
    non_duplicate_bugs = 0

    # Remediation analytics.
    remediation_counter = Counter()
    recommended_fix_counter = Counter()
    alternative_fix_counter = Counter()
    investigation_step_counter = Counter()

    remediation_analyzed = 0
    remediation_confidence_values = []

    # Historical resolution analytics.
    resolution_counter = Counter()

    analyzed_bugs = 0

    for bug in filtered_bugs:

        severity_values.append(bug.severity)
        priority_values.append(bug.priority)
        component_values.append(bug.component)
        language_values.append(bug.detected_language)

        component_name = clean_value(bug.component)

        if bug.created_at:
            month = get_month_key(bug.created_at)

            monthly_counter[month] += 1
            component_monthly_counter[component_name][month] += 1

        analysis = bug.analysis_result or {}

        if not isinstance(analysis, dict):
            continue

        if analysis:
            analyzed_bugs += 1

        # Log Analysis Agent patterns.
        log_analysis = analysis.get("log_analysis") or {}

        if not isinstance(log_analysis, dict):
            log_analysis = {}

        exception = log_analysis.get("exception_type")

        if exception:
            exception_counter[clean_value(exception)] += 1

        # Root Cause Agent patterns.
        root_cause = analysis.get("root_cause") or {}

        if isinstance(root_cause, dict) and root_cause.get("root_cause"):

            category = classify_root_cause(
                root_cause,
                log_analysis,
            )

            root_cause_counter[category] += 1

        # Duplicate Detection Agent patterns.
        duplicate_result = analysis.get("duplicate_detection")

        if isinstance(duplicate_result, dict):

            is_duplicate = duplicate_result.get("is_duplicate")

            if isinstance(is_duplicate, bool):

                duplicate_checked += 1

                if is_duplicate:
                    duplicate_bugs += 1

                    similar_bug_id = duplicate_result.get(
                        "similar_bug_id"
                    )

                    if similar_bug_id is not None:
                        duplicate_counter[str(similar_bug_id)] += 1

                else:
                    non_duplicate_bugs += 1

        # Remediation Agent patterns.
        remediation = analysis.get("remediation") or {}

        if isinstance(remediation, dict):

            recommended_fix = clean_value(
                remediation.get("recommended_fix")
            )

            if recommended_fix != "Unknown":

                remediation_analyzed += 1

                remediation_counter[
                    classify_remediation(recommended_fix)
                ] += 1

                recommended_fix_counter[
                    recommended_fix
                ] += 1

            confidence = remediation.get("confidence")

            if isinstance(confidence, (int, float)):
                remediation_confidence_values.append(confidence)

            alternative_fixes = remediation.get("alternative_fixes") or []

            if isinstance(alternative_fixes, list):
                for fix in alternative_fixes:
                    if isinstance(fix, str) and fix.strip():
                        alternative_fix_counter[
                            classify_remediation(fix)
                        ] += 1

            investigation_steps = (
                remediation.get("investigation_steps") or []
            )

            if isinstance(investigation_steps, list):
                for step in investigation_steps:
                    if isinstance(step, str) and step.strip():
                        investigation_step_counter[
                            classify_remediation(step)
                        ] += 1

        # Historical resolution patterns.
        # These are retrieved historical bug resolutions,
        # not confirmed resolutions of the current bug.
        historical_bugs = analysis.get("historical_bugs") or []

        if isinstance(historical_bugs, list):

            for historical_bug in historical_bugs:

                if not isinstance(historical_bug, dict):
                    continue

                metadata = historical_bug.get("metadata") or {}

                if not isinstance(metadata, dict):
                    continue

                resolution = metadata.get("resolution")

                if resolution:
                    resolution_counter[
                        clean_value(resolution)
                    ] += 1

    # Monthly trends.
    monthly_trends = [
        {
            "month": month,
            "count": count,
        }
        for month, count in sorted(
            monthly_counter.items()
        )[-months:]
    ]

    # Component-wise monthly trends.
    component_monthly_trends = []

    for component_name, month_counts in sorted(
        component_monthly_counter.items()
    ):

        trends = [
            {
                "month": month,
                "count": count,
            }
            for month, count in sorted(
                month_counts.items()
            )[-months:]
        ]

        component_monthly_trends.append({
            "component": component_name,
            "monthly_trends": trends,
        })

    # Exception patterns.
    exception_patterns = [
        {
            "name": name,
            "count": count,
        }
        for name, count in exception_counter.most_common(10)
    ]

    # Root cause patterns.
    root_cause_patterns = [
        {
            "name": name,
            "count": count,
        }
        for name, count in root_cause_counter.most_common()
    ]

    # Remediation patterns.
    remediation_patterns = [
        {
            "name": name,
            "count": count,
        }
        for name, count in remediation_counter.most_common()
    ]

    # Most frequently recommended remediation themes.
    alternative_fix_patterns = [
        {
            "name": name,
            "count": count,
        }
        for name, count in alternative_fix_counter.most_common()
    ]

    investigation_patterns = [
        {
            "name": name,
            "count": count,
        }
        for name, count in investigation_step_counter.most_common()
    ]

    top_recommended_fixes = [
        {
            "recommended_fix": fix,
            "count": count,
        }
        for fix, count in recommended_fix_counter.most_common(10)
    ]

    resolution_patterns = [
        {
            "name": name,
            "count": count,
        }
        for name, count in resolution_counter.most_common()
    ]

    average_remediation_confidence = (
        round(
            sum(remediation_confidence_values)
            / len(remediation_confidence_values),
            2,
        )
        if remediation_confidence_values else 0
    )

    # Most frequently matched historical bug IDs.
    matched_historical_bugs = [
        {
            "bug_id": bug_id,
            "match_count": count,
        }
        for bug_id, count in duplicate_counter.most_common(10)
    ]

    duplicate_detection_rate = (
        round((duplicate_bugs / duplicate_checked) * 100, 2)
        if duplicate_checked else 0
    )

    # Existing embedding-based clustering.
    # Clustering remains global and is not affected by filters.
    try:
        clustering_analytics = get_bug_clusters(
            n_clusters=5,
            sample_size=5000,
        )

    except Exception as error:
        clustering_analytics = {
            "status": "error",
            "message": str(error),
            "clusters": [],
        }

    return {
        "status": "success",

        "summary": {
            "total_bugs": total_bugs,
            "analyzed_bugs": analyzed_bugs,
        },

        "severity_distribution": get_distribution(
            severity_values
        ),

        "priority_distribution": get_distribution(
            priority_values
        ),

        "component_distribution": get_distribution(
            component_values
        ),

        "language_distribution": get_distribution(
            language_values
        ),

        "monthly_trends": monthly_trends,

        "component_monthly_trends": component_monthly_trends,

        "exception_patterns": exception_patterns,

        "root_cause_patterns": root_cause_patterns,

        "remediation_analytics": {
            "remediation_analyzed": remediation_analyzed,
            "average_confidence": average_remediation_confidence,
            "remediation_patterns": remediation_patterns,
            "top_recommended_fixes": top_recommended_fixes,
            "alternative_fix_patterns": alternative_fix_patterns,
            "investigation_patterns": investigation_patterns,
        },

        "historical_resolution_patterns": resolution_patterns,

        "duplicate_analytics": {
            "duplicate_checked": duplicate_checked,
            "duplicate_bugs": duplicate_bugs,
            "non_duplicate_bugs": non_duplicate_bugs,
            "duplicate_detection_rate": duplicate_detection_rate,
            "matched_historical_bugs": matched_historical_bugs,
        },

        "clustering_analytics": clustering_analytics,
    }
