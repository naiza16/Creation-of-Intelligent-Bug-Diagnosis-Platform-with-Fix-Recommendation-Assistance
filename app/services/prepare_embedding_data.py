import json
from pathlib import Path


INPUT_FILE = Path("data/processed/bugs.json")
OUTPUT_FILE = Path("data/processed/bugs_for_embedding.json")


def create_bug_text(bug: dict) -> str:
    """
    Convert structured bug information into searchable text.
    """

    priority = bug["priority"] if bug["priority"] else "Unknown"
    resolution = bug["resolution"] if bug["resolution"] else "Unknown"

    return (
        f"Bug ID: {bug['bug_id']}\n"
        f"Title: {bug['title']}\n"
        f"Severity: {bug['severity']}\n"
        f"Priority: {priority}\n"
        f"Component: {bug['component']}\n"
        f"Resolution: {resolution}\n"
        f"Status: {bug['status']}"
    )


def main():
    print("Loading processed bug dataset...")

    with INPUT_FILE.open("r", encoding="utf-8") as file:
        bugs = json.load(file)

    embedding_data = []

    for bug in bugs:
        embedding_data.append(
            {
                "bug_id": bug["bug_id"],
                "text": create_bug_text(bug),
                "metadata": {
                    "severity": bug["severity"],
                    "priority": bug["priority"],
                    "component": bug["component"],
                    "resolution": bug["resolution"],
                    "status": bug["status"],
                },
            }
        )

    with OUTPUT_FILE.open("w", encoding="utf-8") as file:
        json.dump(
            embedding_data,
            file,
            indent=2,
            ensure_ascii=False,
        )

    print(f"Total bugs prepared: {len(embedding_data)}")
    print(f"Saved to: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()