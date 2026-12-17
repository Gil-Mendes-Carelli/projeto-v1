import ast
import os
from pathlib import Path
import re
from docx import Document

##### Labels Helpers functions #####


def get_zero_grade_percentage_from_label_txt(file_path: Path) -> float:
    grades_lists = []
    with file_path.open("r", encoding="utf-8-sig") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            _, grades = line.rsplit(";[", 1)
            grades_lists.append(ast.literal_eval("[" + grades))

    counter = sum(list[-1] == 0 for list in grades_lists)
    return counter / len(grades_lists) * 100


def get_final_grades_from_label_txt(file_path: Path) -> list[int]:
    final_grade_list = []
    with file_path.open("r", encoding="utf-8-sig") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            _, grades = line.rsplit(";[", 1)
            print(*(line[-1] for line in grades))
    #         final_grade_list.append(grades[-1])

    # return final_grade_list

##### End of labels helpers functions #####

##### Grades Helpers functions #####


def get_zero_grade_percentage_from_result_txt(file_path: Path) -> float:
    grade_list = []
    with file_path.open("r", encoding="utf-8-sig") as f:
        for line in f:
            name, _, value = line.rpartition(";")
            if name.strip().lower().endswith(".docx") and value.strip():
                grade_list.append(int(value))
    counter = sum(grade == 0 for grade in grade_list)
    return counter / len(grade_list) * 100


#### End of grades helpers functions #####


def main() -> None:
    pass


if __name__ == "__main__":
    main()
