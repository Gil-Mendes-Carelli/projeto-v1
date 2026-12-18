import json
from pathlib import Path
from docx import Document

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
    final_grade_dict: dict[str, list[int]] = {}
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


##### End of labels helpers functions #####

##### Grades Helpers functions #####

def get_final_grade_from_result_txt(
    base_dir_path: Path, ignored_file_name: str = "execution_time.txt"
) -> dict[str, list[int]]:
    final_grade_dict: dict[str, list[int]] = {}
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
                final_grade_dict[essay_name] = grades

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


def get_grade_lists_from_result_dir(
    base_dir_path: Path, ignored_file_name: str = "execution_time.txt"
) -> dict[str, list[int]]:
    final_grade_dict: dict[str, list[int]] = {}
    for file_path in base_dir_path.glob("*.txt"):        
        with file_path.open("r", encoding="utf-8-sig") as f:
            for line in f:
                line = line.strip()
                # print(line)
                essay_name, grades = line.rsplit(";", 1)
                if essay_name == ignored_file_name:
                    continue
                # print(grades)
                grades = json.loads(grades)
                final_grade_dict[essay_name] = grades

    return final_grade_dict

#### End of grades helpers functions #####

#### classification Helpers functions #####


def get_classification_results_from_result_txt(
    file_path: Path, ignored_file_name: str = "execution_time"
) -> dict[str, int]:
    classification_results_dict: dict[str, int] = {}
    with file_path.open("r", encoding="utf-8-sig") as f:
        for line in f:
            line = line.strip()
            essay_name, result = line.rsplit(";", 1)
            if essay_name == ignored_file_name:
                continue
            result = json.loads(result)
            classification_results_dict[essay_name] = result

    return classification_results_dict


#### End of classification helpers functions #####


def main() -> None:
    pass


if __name__ == "__main__":
    main()
