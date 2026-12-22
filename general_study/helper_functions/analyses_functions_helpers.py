from collections.abc import Mapping, Sequence
from pathlib import Path

from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score


def filter_invalid_classification_results(
    human_grade_dict: Mapping[str, int],
    raw_classification_results_dict: Mapping[str, str],
) -> tuple[dict[str, int], dict[str, str], dict[str, str]]:
    """Return human grades and model results after excluding string None values."""
    invalid_classification_results_dict: dict[str, str] = {
        essay_name: result
        for essay_name, result in raw_classification_results_dict.items()
        if result == "None"
    }
    filtered_human_grade_dict: dict[str, int] = {
        essay_name: grade
        for essay_name, grade in human_grade_dict.items()
        if essay_name not in invalid_classification_results_dict
    }
    filtered_classification_results_dict: dict[str, str] = {
        essay_name: result
        for essay_name, result in raw_classification_results_dict.items()
        if essay_name not in invalid_classification_results_dict
    }

    return (
        filtered_human_grade_dict,
        filtered_classification_results_dict,
        invalid_classification_results_dict,
    )


def summarize_invalid_classification_results(
    raw_classification_results_by_model: Mapping[str, Mapping[str, str]],
) -> list[dict[str, str | int | float]]:
    """Summarize response totals and string None rates for each model."""
    invalid_response_summary: list[dict[str, str | int | float]] = []
    for model_name, model_results in raw_classification_results_by_model.items():
        response_count: int = len(model_results)
        invalid_response_count: int = sum(
            result == "None" for result in model_results.values()
        )
        invalid_response_rate: float = (
            invalid_response_count / response_count * 100 if response_count else 0.0
        )
        model_summary: dict[str, str | int | float] = {
            "model": model_name,
            "responses_read": response_count,
            "invalid_responses": invalid_response_count,
            "invalid_response_percentage": invalid_response_rate,
        }
        invalid_response_summary.append(model_summary)

    return invalid_response_summary


def prepare_common_valid_classification_data(
    human_classifications: Mapping[str, int],
    raw_classification_results_by_model: Mapping[str, Mapping[str, str]],
) -> tuple[list[str], list[int], dict[str, list[int]]]:
    """Align human labels and valid 0/1 predictions on one shared essay set."""
    if not raw_classification_results_by_model:
        raise ValueError("At least one model's classification results is required.")

    common_essay_names: set[str] = set(human_classifications)
    for model_results in raw_classification_results_by_model.values():
        valid_essay_names: set[str] = {
            essay_name
            for essay_name, result in model_results.items()
            if result in {"0", "1"}
        }
        common_essay_names.intersection_update(valid_essay_names)

    ordered_common_essay_names: list[str] = sorted(common_essay_names)
    if not ordered_common_essay_names:
        raise ValueError(
            "No essays have valid classifications from every model and human labels."
        )

    y_true: list[int] = [
        human_classifications[essay_name] for essay_name in ordered_common_essay_names
    ]
    predictions_by_model: dict[str, list[int]] = {
        model_name: [
            int(model_results[essay_name]) for essay_name in ordered_common_essay_names
        ]
        for model_name, model_results in raw_classification_results_by_model.items()
    }

    return ordered_common_essay_names, y_true, predictions_by_model


def calculate_classification_metrics(
    y_true: Sequence[int],
    y_pred: Sequence[int],
) -> dict[str, float]:
    """Calculate accuracy and class-specific metrics for labels 0 and 1."""
    if len(y_true) != len(y_pred):
        raise ValueError("Human labels and model predictions must have equal lengths.")

    classification_metrics: dict[str, float] = {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "precision_annulled": float(
            precision_score(y_true, y_pred, pos_label=0, zero_division=0)
        ),
        "recall_annulled": float(
            recall_score(y_true, y_pred, pos_label=0, zero_division=0)
        ),
        "f1_annulled": float(
            f1_score(y_true, y_pred, pos_label=0, zero_division=0)
        ),
        "precision_valid": float(
            precision_score(y_true, y_pred, pos_label=1, zero_division=0)
        ),
        "recall_valid": float(
            recall_score(y_true, y_pred, pos_label=1, zero_division=0)
        ),
        "f1_valid": float(f1_score(y_true, y_pred, pos_label=1, zero_division=0)),
    }

    return classification_metrics


def get_classification_disagreements(
    essay_names: Sequence[str],
    human_classifications: Sequence[int],
    model_classifications: Sequence[int],
) -> list[dict[str, str | int]]:
    """Return essay labels and false-positive/false-negative disagreement types."""
    if not (
        len(essay_names) == len(human_classifications) == len(model_classifications)
    ):
        raise ValueError(
            "Essay names and classification sequences must have equal lengths."
        )

    class_names: dict[int, str] = {0: "Annulled", 1: "Valid"}
    disagreement_rows: list[dict[str, str | int]] = []
    for essay_name, human_classification, model_classification in zip(
        essay_names, human_classifications, model_classifications, strict=True
    ):
        if human_classification == model_classification:
            continue

        error_type: str = (
            "False positive"
            if human_classification == 0 and model_classification == 1
            else "False negative"
        )
        disagreement_row: dict[str, str | int] = {
            "essay_name": essay_name,
            "human_classification": class_names[human_classification],
            "model_classification": class_names[model_classification],
            "error_type": error_type,
        }
        disagreement_rows.append(disagreement_row)

    return disagreement_rows


def extract_classification_execution_time(result_file_path: Path) -> float:
    """Read and return the execution_time value from a classification result file."""
    execution_time: float | None = None
    with result_file_path.open("r", encoding="utf-8-sig") as result_file:
        for line in result_file:
            line: str = line.strip()
            if not line:
                continue

            essay_name: str
            result: str
            essay_name, result = line.rsplit(";", 1)
            if essay_name == "execution_time":
                execution_time = float(result)

    if execution_time is None:
        raise ValueError(f"Execution time not found in result file: {result_file_path}")

    return execution_time


def calculate_slowdown_percentages(
    execution_time_by_model: Mapping[str, float],
) -> dict[str, float]:
    """Calculate each model's extra execution time relative to the fastest one."""
    if not execution_time_by_model:
        raise ValueError("At least one model execution time is required.")

    fastest_execution_time: float = min(execution_time_by_model.values())
    if fastest_execution_time <= 0:
        raise ValueError("The fastest execution time must be greater than zero.")

    slowdown_percentage_by_model: dict[str, float] = {
        model_name: (elapsed_time / fastest_execution_time - 1) * 100
        for model_name, elapsed_time in execution_time_by_model.items()
    }

    return slowdown_percentage_by_model
