import os
from pathlib import Path
from docx import Document
import re
from docx import Document as load_document
from docx.document import Document as DocumentObject
from docx.text.paragraph import Paragraph


##### Helpers functions #####

def load_text_from_docx_file(file_path: Path) -> str:
    if not file_path.exists() or not file_path.is_file():
        raise FileNotFoundError(f"File not found: {file_path}")

    if file_path.is_file() and file_path.suffix.lower() == ".docx":
        document: Document = Document(file_path)

        paragraphs_text: list[str] = []
        consecutive_empty_count = 0

        for paragraph in document.paragraphs:
            is_empty = paragraph.text.strip() == ""

            if is_empty:
                consecutive_empty_count += 1
            else:
                consecutive_empty_count = 0

            if consecutive_empty_count == 2:
                # Stop reading further, excluding these empty paragraphs
                break

            paragraphs_text.append(paragraph.text)

        content = "\n".join(paragraphs_text)

    return content

def load_text_from_txt_file(file_path: Path) -> str:
    if not file_path.exists() or not file_path.is_file():
        raise FileNotFoundError(f"File not found: {file_path}")
    
    if file_path.suffix.lower() == ".txt":
        with file_path.open("r", encoding="utf-8") as f:
            content: str = f.read()
            content += "\n"
    
    return content


def save_response_to_file(
    response: str,
    source_file_name: str,
    output_file_path: Path,
) -> None:    
    with output_file_path.open("a", encoding="utf-8") as f:
        if source_file_name:
            f.write(f"{source_file_name};{response}\n")
        else:
            f.write(f"{response}\n")

def remove_blank_lines_from_txt_file(file_path: str) -> None:
    with open(file_path, "r", encoding="utf-8") as f:
        lines = f.readlines()

    non_blank_lines: list[str] = [line for line in lines if line.strip()]

    with open(file_path, "w", encoding="utf-8") as f:
        f.writelines(non_blank_lines)

def get_ignored_file_text(file_path_list: list[Path]) -> str:
    ignored_filename = os.getenv("IGNORED_FILE_NAME")
    if not ignored_filename:
        raise ValueError("IGNORED_FILE_NAME não configurado no .env")

    for file_path in file_path_list:
        if file_path.name == ignored_filename:
            if file_path.suffix.lower() == ".docx":
                document = Document(file_path)
                paragraphs = [p.text for p in document.paragraphs]
                return "\n".join(paragraphs)

    raise FileNotFoundError(f"Arquivo ignorado '{ignored_filename}' não encontrado na lista")

def remove_ignored_file_from_path_list(
    file_path_list: list[Path], ignored_filename: str = os.getenv("IGNORED_FILE_NAME")
) -> list[Path]:
    if not ignored_filename:
        raise ValueError("IGNORED_FILE_NAME não configurado no .env")

    return [f for f in file_path_list if f.name != ignored_filename]

# this one can't be replaced since it loads integer labels specifically from docx files
def load_label_from_docx_file(file_path: Path) -> list[int]:
    document: DocumentObject = load_document(file_path)

    competency_markers: dict[int, str] = {
        1: "demonstrar domínio da norma culta da língua escrita",
        2: "compreender a proposta da redação",
        3: "selecionar, relacionar, organizar e interpretar informações",
        4: "demonstrar conhecimento dos mecanismos linguísticos",
        5: "elaborar a proposta de solução para o problema abordado",
    }

    competency_score_pattern: re.Pattern[str] = re.compile(
        r"(?:^|\s)(0|40|80|120|160|200)(?:\s*pontos?)?[.!]?\s*$"
    )
    final_score_pattern: re.Pattern[str] = re.compile(
        r"(?:^|\s)(\d{1,4})[.!]?\s*$"
    )

    competency_scores: dict[int, int] = {}
    pending_competency: int | None = None
    final_score: int | None = None
    awaiting_final_score: bool = False

    paragraph: Paragraph
    for paragraph in document.paragraphs:
        paragraph_text: str = paragraph.text.strip()
        normalized_text: str = " ".join(paragraph_text.casefold().split())

        if not normalized_text:
            continue

        if "nota final" in normalized_text:
            pending_competency = None
            final_match: re.Match[str] | None = final_score_pattern.search(
                normalized_text
            )

            if final_match is None:
                awaiting_final_score = True
            else:
                final_score = int(final_match.group(1))
                awaiting_final_score = False

            continue

        if awaiting_final_score:
            final_match = final_score_pattern.search(normalized_text)
            if final_match is not None:
                final_score = int(final_match.group(1))
                awaiting_final_score = False
            continue

        matched_competency: int | None = None
        competency_id: int = 0
        marker: str = ""

        for competency_id, marker in competency_markers.items():
            if marker in normalized_text:
                matched_competency = competency_id
                break

        if matched_competency is not None:
            score_match: re.Match[str] | None = competency_score_pattern.search(
                normalized_text
            )

            if matched_competency in competency_scores:
                raise ValueError(
                    f"Duplicate score for C{matched_competency} in {file_path.name}"
                )

            if score_match is None:
                pending_competency = matched_competency
            else:
                competency_scores[matched_competency] = int(score_match.group(1))
                pending_competency = None

            continue

        if pending_competency is not None:
            score_match = competency_score_pattern.search(normalized_text)

            if score_match is not None:
                if pending_competency in competency_scores:
                    raise ValueError(
                        f"Duplicate score for C{pending_competency} in {file_path.name}"
                    )

                competency_scores[pending_competency] = int(score_match.group(1))
                pending_competency = None

    missing_competencies: list[int] = []
    competency_id: int = 0

    for competency_id in range(1, 6):
        if competency_id not in competency_scores:
            missing_competencies.append(competency_id)

    if missing_competencies:
        missing_labels: str = ", ".join(
            f"C{competency_id}" for competency_id in missing_competencies
        )
        raise ValueError(
            f"Missing score(s) for {missing_labels} in {file_path.name}"
        )

    if final_score is None:
        raise ValueError(f"Final score not found in {file_path.name}")

    ordered_scores: list[int] = []
    competency_id: int = 0

    for competency_id in range(1, 6):
        ordered_scores.append(competency_scores[competency_id])

    calculated_total: int = sum(ordered_scores)

    if final_score != calculated_total:
        raise ValueError(
            f"Score total mismatch in {file_path.name}: "
            f"competency sum is {calculated_total}, final score is {final_score}"
        )

    return [*ordered_scores, final_score]
    # doc: Document = Document(file_path)
    # label_values: list[int] = []

    # for paragraph in doc.paragraphs:
    #     text = paragraph.text.strip()

    #     # check if the text is a digit
    #     if text.isdigit():
    #         label_values.append(int(text))

    # return label_values


def clear_txt_file(file_path: Path) -> None:
    if not file_path.exists() and not file_path.is_file():
        raise FileNotFoundError(f"File not found: {file_path}")
    file_path.open("w", encoding="utf-8").close()
    
# this function needs to be rethought since the new methodology development 
def calculate_averages_per_index(values: list[list[int]]) -> list[float]:
    if not values:
        return []

    list_length: int = len(values)
    index_amount: int = len(values[0])

    sum_per_index: list[int] = [0] * index_amount

    for sublist in values:
        for index, value in enumerate(sublist):
            sum_per_index[index] += value

    averages: list[float] = [
        total / list_length for total in sum_per_index
    ]

    return averages
    
def delete_files_in_directory(directory_path: Path) -> None:
    if not directory_path.exists() or not directory_path.is_dir():
        raise FileNotFoundError(f"Directory not found: {directory_path}")

    for file in directory_path.iterdir():
        if file.is_file():
            file.unlink(missing_ok=True)
            

##### End of helpers functions #####


def main() -> None:
    pass


if __name__ == "__main__":
    main()
