
import json
import math
from pathlib import Path

from app.services.historical_bug_retriever import HistoricalBugRetriever


PROJECT_ROOT = Path(__file__).resolve().parents[2]
CASES_PATH = PROJECT_ROOT / "data" / "validation" / "retrieval_cases.json"
RESULTS_PATH = (
    PROJECT_ROOT
    / "data"
    / "validation"
    / "retrieval_evaluation_results.json"
)


def precision_at_k(results, judgments, k):
    relevant = sum(
        judgments[bug["bug_id"]] > 0
        for bug in results[:k]
    )
    return relevant / k if k > 0 else 0.0


def recall_at_k(results, judgments, k, total_relevant):
    if total_relevant is None:
        return None

    if total_relevant == 0:
        return None

    relevant_retrieved = sum(
        judgments[bug["bug_id"]] > 0
        for bug in results[:k]
    )

    return relevant_retrieved / total_relevant


def mean_reciprocal_rank(results, judgments):
    for rank, bug in enumerate(results, start=1):
        if judgments[bug["bug_id"]] > 0:
            return 1.0 / rank

    return None


def dcg_at_k(results, judgments, k):
    score = 0.0

    for rank, bug in enumerate(results[:k], start=1):
        relevance = judgments[bug["bug_id"]]
        gain = (2 ** relevance) - 1
        score += gain / math.log2(rank + 1)

    return score


def ndcg_at_k(results, judgments, k):
    actual_dcg = dcg_at_k(results, judgments, k)

    ideal_grades = sorted(
        judgments.values(),
        reverse=True
    )[:k]

    ideal_dcg = sum(
        ((2 ** grade) - 1) / math.log2(rank + 1)
        for rank, grade in enumerate(ideal_grades, start=1)
    )

    if ideal_dcg == 0:
        return None

    return actual_dcg / ideal_dcg


def evaluate_retrieval():
    with open(CASES_PATH, "r", encoding="utf-8") as file:
        evaluation_data = json.load(file)

    retriever = HistoricalBugRetriever()
    k = evaluation_data.get("top_k", 5)

    case_results = []

    for case in evaluation_data["cases"]:
        query = case["query"]

        excluded_ids = set(case.get("excluded_ids", []))

        judgments = {
            bug_id: evaluation_data["relevance_levels"][label]
            for bug_id, label in case["relevance_judgments"].items()
        }

        retrieved = retriever.search(
            query=query,
               top_k=k + len(excluded_ids)
               )

        # Exclude test records that would cause data leakage.
        retrieved = [
            bug for bug in retrieved
            if bug["bug_id"] not in excluded_ids
        ]

        # Do not treat unjudged bugs as irrelevant.
        unjudged_ids = [
            bug["bug_id"]
            for bug in retrieved
            if bug["bug_id"] not in judgments
        ]

        if unjudged_ids:
            print(
                f"WARNING: {case['case_id']} has unjudged results: "
                f"{unjudged_ids}"
            )
            print("Complete relevance labelling before evaluating this case.")
            continue

        total_relevant = case.get("total_relevant")

        metrics = {
            "precision_at_k": precision_at_k(
                retrieved, judgments, k
            ),
            "recall_at_k": recall_at_k(
                retrieved, judgments, k, total_relevant
            ),
            "mrr": mean_reciprocal_rank(
                retrieved, judgments
            ),
            "ndcg_at_k": ndcg_at_k(
                retrieved, judgments, k
            ),
        }

        result = {
            "case_id": case["case_id"],
            "category": case["category"],
            "query": query,
            "retrieved_bug_ids": [
                bug["bug_id"] for bug in retrieved
            ],
            "metrics": metrics,
        }

        case_results.append(result)

        print(f"\n{'=' * 60}")
        print(f"CASE: {case['case_id']}")
        print(f"Category: {case['category']}")
        print(f"Retrieved bugs: {result['retrieved_bug_ids']}")

        for metric, value in metrics.items():
            if value is None:
                print(f"{metric}: Not available")
            else:
                print(f"{metric}: {value:.4f}")

    report = {
        "evaluation_name": evaluation_data["evaluation_name"],
        "top_k": k,
        "total_cases": len(evaluation_data["cases"]),
        "evaluated_cases": len(case_results),
        "results": case_results,
    }

    with open(RESULTS_PATH, "w", encoding="utf-8") as file:
        json.dump(report, file, indent=4)

    print(f"\nEvaluation report saved to: {RESULTS_PATH}")


if __name__ == "__main__":
    evaluate_retrieval()
