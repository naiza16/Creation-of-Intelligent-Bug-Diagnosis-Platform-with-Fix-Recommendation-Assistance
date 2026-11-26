import json

from pathlib import Path


DATASET_FILE = Path("data/processed/bugs.json")


def main():
    with DATASET_FILE.open("r", encoding="utf-8") as file:
        bugs = json.load(file)

    fields = [
        "title",
        "severity",
        "priority",
        "component",
        "resolution",
        "status",
    ]

    print(f"Total records: {len(bugs)}")
    print()

    for field in fields:
        missing = sum(
            1
            for bug in bugs
            if bug.get(field) is None or bug.get(field) == ""
        )

        print(f"{field}: {missing} missing")


if __name__ == "__main__":
    main()