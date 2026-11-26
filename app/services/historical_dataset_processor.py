import json
from pathlib import Path


RAW_DIR = Path("data/raw")
PROCESSED_DIR = Path("data/processed")
OUTPUT_FILE = PROCESSED_DIR / "bugs.json"


def load_json(filename: str) -> dict:
    """Load a JSON file from the raw dataset directory."""
    file_path = RAW_DIR / filename

    with file_path.open("r", encoding="utf-8") as file:
        return json.load(file)


def get_latest_value(history: list) -> str | None:
    """
    Extract the latest non-empty 'what' value from a bug history.

    History entries are expected to look like:
    {
        "when": timestamp,
        "what": value,
        "who": user_id
    }
    """

    if not isinstance(history, list):
        return None

    for entry in reversed(history):
        value = entry.get("what")

        if value is not None and str(value).strip():
            return str(value).strip()

    return None


def get_latest_description(history: list) -> str | None:
    """
    Extract the latest non-empty bug description/title
    from short_desc history.
    """

    return get_latest_value(history)


def build_bug_dataset() -> list[dict]:
    """Join all historical bug data using bug ID."""

    reports = load_json("reports.json")["reports"]
    short_desc = load_json("short_desc.json")["short_desc"]
    severity = load_json("severity.json")["severity"]
    priority = load_json("priority.json")["priority"]
    component = load_json("component.json")["component"]
    resolution = load_json("resolution.json")["resolution"]

    bug_ids = reports.keys()

    processed_bugs = []

    for bug_id in bug_ids:
        report = reports[bug_id]

        bug = {
            "bug_id": str(bug_id),
            "title": get_latest_description(short_desc.get(bug_id, [])),
            "severity": get_latest_value(severity.get(bug_id, [])),
            "priority": get_latest_value(priority.get(bug_id, [])),
            "component": get_latest_value(component.get(bug_id, [])),
            "resolution": get_latest_value(resolution.get(bug_id, [])),
            "status": report.get("current_status"),
        }

        processed_bugs.append(bug)

    return processed_bugs


def save_dataset(dataset: list[dict]) -> None:
    """Save the processed dataset as JSON."""

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    with OUTPUT_FILE.open("w", encoding="utf-8") as file:
        json.dump(
            dataset,
            file,
            indent=2,
            ensure_ascii=False,
        )


def main() -> None:
    print("Loading historical bug dataset...")

    dataset = build_bug_dataset()

    save_dataset(dataset)

    print(f"Processed bugs: {len(dataset)}")
    print(f"Saved to: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()