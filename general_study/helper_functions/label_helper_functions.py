import json
import warnings
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import cast
from docx import Document
from pyparsing import line
from validation_functions import chat_validator as cv

##### Labels Helpers functions #####


def get_zero_grade_percentage_from_label_txt(file_path: Path) -> float:
    grades_lists = []
    with file_path.open("r", encoding="utf-8-sig") as f:
        for line in f:
            line = line.strip()
            _, grades = line.rsplit(";", 1)
            grades_lists.append(json.loads(grades))
    counter = sum(list[-1] == 0 for list in grades_lists)
    return counter / len(grades_lists) * 100


def get_final_grade_from_label_txt(
    file_path: Path, ignored_file_name: str = "execution_time.txt"
) -> dict[str, int]:
    final_grade_dict: dict[str, int] = {}
    with file_path.open("r", encoding="utf-8-sig") as f:
        for line in f:
            line = line.strip()
            # print(line)
            essay_name, grades = line.rsplit(";", 1)
            if essay_name == ignored_file_name:
                continue
            # print(grades)
            grades = json.loads(grades)
            final_grade_dict[essay_name] = grades[-1]

    return final_grade_dict

def get_grade_lists_from_label_txt(
    file_path: Path, ignored_file_name: str = "execution_time.txt"
) -> dict[str, list[int]]:
    all_grades_dict: dict[str, list[int]] = {}
    with file_path.open("r", encoding="utf-8-sig") as f:
        for line in f:
            line = line.strip()
            # print(line)
            essay_name, grades = line.rsplit(";", 1)
            if essay_name == ignored_file_name:
                continue
            # print(grades)
            grades = json.loads(grades)
            all_grades_dict[essay_name] = grades

    return all_grades_dict


##### End of labels helpers functions #####

##### Grades Helpers functions #####

def get_final_grade_from_result_txt(
    base_dir_path: Path, ignored_file_name: str = "execution_time.txt"
) -> dict[str, int]:
    final_grade_dict: dict[str, int] = {}
    for file_path in base_dir_path.glob("*.txt"):
        if file_path.name == ignored_file_name:
            continue
        with file_path.open("r", encoding="utf-8-sig") as f:
            for line in f:
                line = line.strip()
                # print(line)
                essay_name, grades = line.rsplit(";", 1)
                if essay_name == ignored_file_name:
                    continue
                # print(grades)
                grades = json.loads(grades)
                final_grade_dict[essay_name] = grades[-1]

    return final_grade_dict

def get_zero_grade_percentage_from_result_txt(file_path: Path) -> float:
    grade_list = []
    with file_path.open("r", encoding="utf-8-sig") as f:
        for line in f:
            name, _, value = line.rpartition(";")
            if name.strip().lower().endswith(".docx") and value.strip():
                grade_list.append(int(value))
    counter = sum(grade == 0 for grade in grade_list)
    return counter / len(grade_list) * 100


GRADE_DESCRIPTOR_TO_SCORE: dict[str, int] = {
    "A": 200,
    "B": 160,
    "C": 120,
    "D": 80,
    "E": 40,
    "F": 0,
}


def get_grade_lists_from_result_dir(
    base_dir_path: Path, ignored_file_name: str = "execution_time.txt"
) -> dict[str, list[cv.Descriptor | None]]:
    grade_descriptor_dict: dict[str, list[cv.Descriptor | None]] = {}
    for file_path in sorted(base_dir_path.glob("*.txt")):
        if file_path.name == ignored_file_name:
            continue

        essay_name: str = f"{file_path.stem}.docx"
        descriptors: list[cv.Descriptor | None] = []
        with file_path.open("r", encoding="utf-8-sig") as result_file:
            line_number: int
            line: str
            for line_number, line in enumerate(result_file, start=1):
                answer: str = line.strip()
                descriptor: cv.Descriptor | None = (
                    cast(cv.Descriptor, answer)
                    if answer in GRADE_DESCRIPTOR_TO_SCORE
                    else None
                )
                if descriptor is None:
                    warnings.warn(
                        f"No descriptor extracted from {file_path.name!r}, "
                        f"line {line_number}; storing None.",
                        RuntimeWarning,
                        stacklevel=2,
                    )
                descriptors.append(descriptor)

        grade_descriptor_dict[essay_name] = descriptors

    return grade_descriptor_dict


def convert_grade_descriptors_to_scores(
    grade_descriptor_dict: Mapping[str, Sequence[str | None]],
) -> dict[str, list[int | None]]:
    grade_score_dict: dict[str, list[int | None]] = {}
    for essay_name, descriptors in grade_descriptor_dict.items():
        scores: list[int | None] = []
        for descriptor in descriptors:
            if descriptor is None:
                scores.append(None)
                continue

            score: int | None = GRADE_DESCRIPTOR_TO_SCORE.get(descriptor.upper())
            if score is None:
                warnings.warn(
                    f"Unknown descriptor {descriptor!r} for {essay_name!r}; "
                    "storing None.",
                    RuntimeWarning,
                    stacklevel=2,
                )
                scores.append(None)
                continue

            scores.append(score)

        grade_score_dict[essay_name] = scores

    return grade_score_dict


#### End of grades helpers functions #####

#### classification Helpers functions #####


def get_classification_results_from_result_txt(
    file_path: Path, ignored_file_name: str = "execution_time"
) -> dict[str, str]:
    classification_results_dict: dict[str, str] = {}
    with file_path.open("r", encoding="utf-8-sig") as f:
        for line in f:
            line: str = line.strip()
            if not line:
                continue
            essay_name: str
            result: str
            essay_name, result = line.rsplit(";", 1)
            if essay_name == ignored_file_name:
                continue
            classification_results_dict[essay_name] = result

    return classification_results_dict


def filter_invalid_classification_results(
    human_grade_dict: Mapping[str, int],
    raw_classification_results_dict: Mapping[str, str],
) -> tuple[dict[str, int], dict[str, str], dict[str, str]]:
    """Return filtered human grades, valid model results, and invalid results."""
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


#### End of classification helpers functions #####


def main() -> None:
    pass


if __name__ == "__main__":
    main()
