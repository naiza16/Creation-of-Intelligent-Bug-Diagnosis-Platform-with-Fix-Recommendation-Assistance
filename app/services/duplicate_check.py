import json

from pathlib import Path


DATASET_FILE = Path("data/processed/bugs.json")


def main():
    with DATASET_FILE.open("r", encoding="utf-8") as file:
        bugs = json.load(file)

    bug_ids = [bug["bug_id"] for bug in bugs]

    unique_ids = set(bug_ids)
    duplicate_count = len(bug_ids) - len(unique_ids)

    print(f"Total records: {len(bugs)}")
    print(f"Unique bug IDs: {len(unique_ids)}")
    print(f"Duplicate records: {duplicate_count}")


if __name__ == "__main__":
    main()