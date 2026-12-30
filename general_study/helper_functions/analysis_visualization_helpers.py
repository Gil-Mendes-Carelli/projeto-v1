from collections.abc import Mapping, Sequence
from typing import Any, TypeAlias

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.axes import Axes
from matplotlib.colorbar import Colorbar
from matplotlib.container import BarContainer
from matplotlib.figure import Figure
from matplotlib.ticker import FormatStrFormatter, PercentFormatter
from numpy.typing import NDArray
from sklearn.metrics import (
    ConfusionMatrixDisplay,
    accuracy_score,
    confusion_matrix,
    recall_score,
)

from .analyses_functions_helpers import get_classification_disagreements

TableValue: TypeAlias = str | int | float


def _prepare_binary_classifications(
    human_final_grade_dict: Mapping[str, int],
    model_classification_dict: Mapping[str, int],
) -> tuple[list[str], list[int], list[int]]:
    """Align filtered labels and predictions, mapping positive grades to class 1."""
    human_essay_names: set[str] = set(human_final_grade_dict)
    model_essay_names: set[str] = set(model_classification_dict)
    if human_essay_names != model_essay_names:
        missing_model_essay_names: set[str] = human_essay_names - model_essay_names
        missing_human_essay_names: set[str] = model_essay_names - human_essay_names
        raise ValueError(
            "Filtered human and model dictionaries must contain the same essays. "
            f"Missing model results: {sorted(missing_model_essay_names)}. "
            f"Missing human labels: {sorted(missing_human_essay_names)}."
        )
    if not human_essay_names:
        raise ValueError("At least one filtered classification is required.")

    essay_names: list[str] = sorted(human_essay_names)
    y_true: list[int] = [
        int(human_final_grade_dict[essay_name] > 0) for essay_name in essay_names
    ]
    y_pred: list[int] = [
        model_classification_dict[essay_name] for essay_name in essay_names
    ]

    return essay_names, y_true, y_pred


def _draw_confusion_matrix(
    matrix_values: NDArray[Any],
    count_values: NDArray[Any],
    normalized: bool,
) -> Figure:
    """Draw a binary confusion matrix with error-type labels and counts."""
    figure: Figure
    axis: Axes
    figure, axis = plt.subplots(figsize=(9, 6))
    matrix_display: ConfusionMatrixDisplay = ConfusionMatrixDisplay(
        confusion_matrix=matrix_values,
        display_labels=["Anulada (0)", "Válida (1)"],
    )
    matrix_display.plot(cmap="Blues", include_values=False, ax=axis)
    if normalized and matrix_display.im_ is not None:
        normalized_colorbar: Colorbar | None = matrix_display.im_.colorbar
        if normalized_colorbar is not None:
            normalized_colorbar.set_label(
                "Percentual dentro da classe humana por linha"
            )
            normalized_colorbar.ax.yaxis.set_major_formatter(
                PercentFormatter(xmax=1.0)
            )

    confusion_cell_labels: list[list[str]] = [
        ["VN\nVerdadeiro negativo", "FP\nFalso positivo"],
        ["FN\nFalso negativo", "VP\nVerdadeiro positivo"],
    ]
    color_threshold: float = 0.5 if normalized else float(matrix_values.max()) / 2
    for row_index in range(matrix_values.shape[0]):
        for column_index in range(matrix_values.shape[1]):
            matrix_value: float = float(matrix_values[row_index, column_index])
            count_value: int = int(count_values[row_index, column_index])
            cell_label: str = confusion_cell_labels[row_index][column_index]
            text_color: str = (
                "white" if matrix_value > color_threshold else "black"
            )
            cell_value_label: str = (
                f"{cell_label}\n{matrix_value:.1%}\n(n={count_value})"
                if normalized
                else f"{cell_label}\n{count_value}"
            )
            axis.text(
                column_index,
                row_index,
                cell_value_label,
                ha="center",
                va="center",
                color=text_color,
                fontsize=9,
                fontweight="bold",
            )

    axis.set_title(
        "Matriz de confusão normalizada por classe humana"
        if normalized
        else "Matriz de confusão: classificação humana x modelo"
    )
    axis.set_xlabel("Classificação prevista pelo modelo")
    axis.set_ylabel("Classificação humana (real)")
    if normalized:
        figure.text(
            0.5,
            0.01,
            "Cada linha representa 100% da classe humana; "
            "n indica a contagem absoluta.",
            ha="center",
            va="bottom",
            fontsize=9,
        )
        figure.tight_layout(rect=(0, 0.06, 1, 1))
    else:
        figure.text(
            0.5,
            0.01,
            "VN: humano anulada e modelo anulada | FP: humano anulada, modelo válida\n"
            "FN: humano válida, modelo anulada | VP: humano válida e modelo válida",
            ha="center",
            va="bottom",
            fontsize=9,
        )
        figure.tight_layout(rect=(0, 0.1, 1, 1))

    return figure


def create_classification_confusion_matrix_figures(
    human_final_grade_dict: Mapping[str, int],
    model_classification_dict: Mapping[str, int],
) -> tuple[Figure, Figure]:
    """Create count and row-normalized confusion matrices from filtered results."""
    essay_names: list[str]
    y_true: list[int]
    y_pred: list[int]
    essay_names, y_true, y_pred = _prepare_binary_classifications(
        human_final_grade_dict, model_classification_dict
    )
    count_matrix: NDArray[Any] = confusion_matrix(y_true, y_pred, labels=[0, 1])
    normalized_matrix: NDArray[Any] = confusion_matrix(
        y_true,
        y_pred,
        labels=[0, 1],
        normalize="true",
    )
    count_figure: Figure = _draw_confusion_matrix(
        count_matrix, count_matrix, normalized=False
    )
    normalized_figure: Figure = _draw_confusion_matrix(
        normalized_matrix, count_matrix, normalized=True
    )

    return count_figure, normalized_figure


def create_classification_disagreement_table(
    human_final_grade_dict: Mapping[str, int],
    model_classification_dict: Mapping[str, int],
) -> pd.DataFrame:
    """Build a table of filtered essay-level false-positive and false-negative cases."""
    essay_names: list[str]
    y_true: list[int]
    y_pred: list[int]
    essay_names, y_true, y_pred = _prepare_binary_classifications(
        human_final_grade_dict, model_classification_dict
    )
    disagreement_records: list[dict[str, str | int]] = (
        get_classification_disagreements(essay_names, y_true, y_pred)
    )
    class_label_translation: dict[str, str] = {
        "Annulled": "Anulada",
        "Valid": "Válida",
    }
    error_label_translation: dict[str, str] = {
        "False positive": "Falso positivo",
        "False negative": "Falso negativo",
    }
    disagreement_rows: list[dict[str, str]] = [
        {
            "Redação": str(record["essay_name"]),
            "Rótulo humano": class_label_translation[
                str(record["human_classification"])
            ],
            "Rótulo do modelo": class_label_translation[
                str(record["model_classification"])
            ],
            "Tipo de erro": error_label_translation[str(record["error_type"])],
        }
        for record in disagreement_records
    ]

    return pd.DataFrame(
        disagreement_rows,
        columns=["Redação", "Rótulo humano", "Rótulo do modelo", "Tipo de erro"],
    )


def create_classification_summary_table(
    human_final_grade_dict: Mapping[str, int],
    model_classification_dict: Mapping[str, int],
) -> pd.DataFrame:
    """Build the accuracy and always-valid baseline summary for filtered results."""
    essay_names: list[str]
    y_true: list[int]
    y_pred: list[int]
    essay_names, y_true, y_pred = _prepare_binary_classifications(
        human_final_grade_dict, model_classification_dict
    )
    always_valid_predictions: list[int] = [1] * len(essay_names)
    model_accuracy: float = float(accuracy_score(y_true, y_pred))
    always_valid_accuracy: float = float(
        accuracy_score(y_true, always_valid_predictions)
    )
    always_valid_annulled_recall: float = float(
        recall_score(
            y_true,
            always_valid_predictions,
            pos_label=0,
            zero_division=0,
        )
    )
    correct_count: int = sum(
        human_label == model_label for human_label, model_label in zip(
            y_true, y_pred, strict=True
        )
    )
    summary_rows: list[dict[str, TableValue]] = [
        {"Métrica": "Total de classificações", "Valor": len(essay_names)},
        {"Métrica": "Classificações corretas", "Valor": correct_count},
        {
            "Métrica": "Classificações incorretas",
            "Valor": len(essay_names) - correct_count,
        },
        {"Métrica": "Acurácia do modelo", "Valor": model_accuracy},
        {
            "Métrica": "Acurácia do baseline sempre válida",
            "Valor": always_valid_accuracy,
        },
        {
            "Métrica": "Recall de anuladas no baseline sempre válida",
            "Valor": always_valid_annulled_recall,
        },
    ]

    return pd.DataFrame(summary_rows)


def create_classification_accuracy_figures(
    human_final_grade_dict: Mapping[str, int],
    model_classification_dict: Mapping[str, int],
) -> tuple[Figure, Figure]:
    """Create correctness-count and model-versus-baseline accuracy figures."""
    essay_names: list[str]
    y_true: list[int]
    y_pred: list[int]
    essay_names, y_true, y_pred = _prepare_binary_classifications(
        human_final_grade_dict, model_classification_dict
    )
    correct_count: int = sum(
        human_label == model_label for human_label, model_label in zip(
            y_true, y_pred, strict=True
        )
    )
    incorrect_count: int = len(essay_names) - correct_count
    model_accuracy: float = correct_count / len(essay_names)
    always_valid_accuracy: float = sum(label == 1 for label in y_true) / len(y_true)

    outcome_figure: Figure
    outcome_axis: Axes
    outcome_figure, outcome_axis = plt.subplots(figsize=(8, 5))
    outcome_bars: BarContainer = outcome_axis.bar(
        ["Correct", "Incorrect"], [correct_count, incorrect_count]
    )
    outcome_axis.set_title(f"Classification Accuracy: {model_accuracy:.2%}")
    outcome_axis.set_ylabel("Number of Essays")
    outcome_axis.set_xlabel("Classification Result")
    outcome_axis.bar_label(outcome_bars, padding=3)
    outcome_figure.tight_layout()

    baseline_figure: Figure
    baseline_axis: Axes
    baseline_figure, baseline_axis = plt.subplots(figsize=(8, 5))
    baseline_bars: BarContainer = baseline_axis.bar(
        ["Modelo", "Sempre válida (baseline)"],
        [model_accuracy, always_valid_accuracy],
        color=["#4472C4", "#A5A5A5"],
    )
    baseline_axis.set_title("Acurácia do modelo e do baseline")
    baseline_axis.set_ylabel("Acurácia")
    baseline_axis.set_ylim(0, 1)
    baseline_axis.yaxis.set_major_formatter(PercentFormatter(xmax=1))
    baseline_axis.bar_label(
        baseline_bars,
        labels=[f"{model_accuracy:.2%}", f"{always_valid_accuracy:.2%}"],
        padding=3,
    )
    baseline_figure.tight_layout()

    return outcome_figure, baseline_figure


def create_invalid_response_summary_table(
    invalid_response_summary: Sequence[Mapping[str, TableValue]],
) -> pd.DataFrame:
    """Build a display-ready invalid-response summary from analysis helper records."""
    if not invalid_response_summary:
        raise ValueError("At least one model summary is required.")

    response_table: pd.DataFrame = pd.DataFrame(invalid_response_summary)
    column_translation: dict[str, str] = {
        "model": "Modelo",
        "responses_read": "Respostas lidas",
        "invalid_responses": "Respostas None",
        "invalid_response_percentage": "Taxa de respostas None",
    }
    response_table = response_table.rename(columns=column_translation)
    required_columns: set[str] = set(column_translation.values())
    if not required_columns.issubset(response_table.columns):
        raise ValueError("Invalid-response summary is missing required columns.")

    return response_table[
        [
            "Modelo",
            "Respostas lidas",
            "Respostas None",
            "Taxa de respostas None",
        ]
    ]


def create_model_metrics_table(
    model_metrics: Sequence[Mapping[str, TableValue]],
) -> pd.DataFrame:
    """Build a model-indexed table from per-model classification metric records."""
    if not model_metrics:
        raise ValueError("At least one model metrics record is required.")

    metrics_table: pd.DataFrame = pd.DataFrame(model_metrics)
    if "Modelo" not in metrics_table.columns:
        raise ValueError("Model metrics records must include a 'Modelo' field.")

    return metrics_table.set_index("Modelo")


def create_model_metrics_comparison_figure(
    metrics_table: pd.DataFrame,
    common_essay_count: int,
) -> Figure:
    """Plot accuracy and class-specific F1 scores for models on a shared essay set."""
    comparison_metrics: list[str] = ["Acurácia", "F1 — anulada", "F1 — válida"]
    missing_metrics: set[str] = set(comparison_metrics) - set(metrics_table.columns)
    if missing_metrics:
        raise ValueError(f"Metrics table is missing columns: {sorted(missing_metrics)}")

    figure: Figure
    axis: Axes
    figure, axis = plt.subplots(figsize=(11, 6))
    metrics_table[comparison_metrics].plot(
        kind="bar",
        ax=axis,
        color=["#4472C4", "#ED7D31", "#70AD47"],
    )
    axis.set_title(
        f"Comparação dos modelos no conjunto comum (n={common_essay_count})"
    )
    axis.set_ylabel("Métrica")
    axis.set_xlabel("Modelo")
    axis.set_ylim(0, 1)
    axis.yaxis.set_major_formatter(PercentFormatter(xmax=1))
    axis.tick_params(axis="x", labelrotation=0)
    axis.legend(title="Métrica", loc="upper left", bbox_to_anchor=(1.02, 1))
    axis.grid(axis="y", alpha=0.25)
    figure.tight_layout(rect=(0, 0, 0.78, 1))

    return figure


def create_execution_time_table(
    execution_time_by_model: Mapping[str, float],
) -> pd.DataFrame:
    """Build a model-indexed execution-time table from filtered measurements."""
    if not execution_time_by_model:
        raise ValueError("At least one model execution time is required.")

    execution_time_table: pd.DataFrame = pd.DataFrame.from_dict(
        execution_time_by_model,
        orient="index",
        columns=["Tempo (s)"],
    )
    execution_time_table.index.name = "Modelo"

    return execution_time_table


def create_execution_time_figure(execution_time_table: pd.DataFrame) -> Figure:
    """Plot total classification execution time by model."""
    if "Tempo (s)" not in execution_time_table.columns:
        raise ValueError("Execution-time table must contain a 'Tempo (s)' column.")

    sorted_execution_times: pd.DataFrame = execution_time_table.sort_values("Tempo (s)")
    figure: Figure
    axis: Axes
    figure, axis = plt.subplots(figsize=(9, 5))
    sorted_execution_times.plot(
        kind="barh",
        y="Tempo (s)",
        ax=axis,
        color="#4472C4",
    )
    axis.set_title("Tempo total de classificação por modelo")
    axis.set_xlabel("Tempo (segundos)")
    axis.set_ylabel("Modelo")
    axis.xaxis.set_major_formatter(FormatStrFormatter("%.2f"))
    axis.grid(axis="x", alpha=0.25)
    figure.tight_layout()

    return figure


def create_slowdown_table(
    slowdown_percentage_by_model: Mapping[str, float],
) -> pd.DataFrame:
    """Build a sorted table of each model's extra time versus the fastest model."""
    if not slowdown_percentage_by_model:
        raise ValueError("At least one model slowdown percentage is required.")

    slowdown_table: pd.DataFrame = pd.DataFrame.from_dict(
        slowdown_percentage_by_model,
        orient="index",
        columns=["Tempo adicional (%)"],
    )
    slowdown_table.index.name = "Modelo"

    return slowdown_table.sort_values("Tempo adicional (%)")


def create_slowdown_figure(slowdown_table: pd.DataFrame) -> Figure:
    """Plot each model's percentage slowdown relative to the fastest model."""
    if "Tempo adicional (%)" not in slowdown_table.columns:
        raise ValueError(
            "Slowdown table must contain a 'Tempo adicional (%)' column."
        )

    sorted_slowdown_table: pd.DataFrame = slowdown_table.sort_values(
        "Tempo adicional (%)"
    )
    figure: Figure
    axis: Axes
    figure, axis = plt.subplots(figsize=(9, 5))
    sorted_slowdown_table.plot(
        kind="barh",
        y="Tempo adicional (%)",
        ax=axis,
        color="#ED7D31",
        legend=False,
    )
    axis.set_title("Tempo adicional em relação ao modelo mais rápido")
    axis.set_xlabel("Tempo adicional (%)")
    axis.set_ylabel("Modelo")
    axis.xaxis.set_major_formatter(FormatStrFormatter("%.2f%%"))
    axis.grid(axis="x", alpha=0.25)
    figure.tight_layout()

    return figure


def create_runtime_performance_tables(
    metrics_table: pd.DataFrame,
    execution_time_by_model: Mapping[str, float],
    metric_names: Sequence[str] = (
        "Acurácia",
        "F1 — anulada",
        "F1 — válida",
    ),
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Build per-model runtime/performance and Spearman correlation tables."""
    missing_metrics: set[str] = set(metric_names) - set(metrics_table.columns)
    if missing_metrics:
        raise ValueError(f"Metrics table is missing columns: {sorted(missing_metrics)}")

    runtime_performance_table: pd.DataFrame = metrics_table[list(metric_names)].copy()
    runtime_performance_table["Tempo (s)"] = pd.Series(execution_time_by_model)
    if runtime_performance_table["Tempo (s)"].isna().any():
        raise ValueError(
            "Every model in the metrics table must have an execution time."
        )
    runtime_performance_table = runtime_performance_table[
        ["Tempo (s)", *metric_names]
    ]
    correlation_values: pd.Series = runtime_performance_table[
        ["Tempo (s)", *metric_names]
    ].corr(method="spearman").loc["Tempo (s)", list(metric_names)]
    correlation_table: pd.DataFrame = (
        correlation_values.rename("Correlação de Spearman (ρ)").to_frame()
    )

    return runtime_performance_table, correlation_table


def create_runtime_performance_figure(
    runtime_performance_table: pd.DataFrame,
    metric_names: Sequence[str] = (
        "Acurácia",
        "F1 — anulada",
        "F1 — válida",
    ),
) -> Figure:
    """Plot runtime against selected classification performance metrics."""
    required_columns: set[str] = {"Tempo (s)", *metric_names}
    missing_columns: set[str] = required_columns - set(
        runtime_performance_table.columns
    )
    if missing_columns:
        raise ValueError(
            f"Runtime-performance table is missing columns: {sorted(missing_columns)}"
        )

    figure: Figure = plt.figure(figsize=(15, 5))
    axes: list[Axes] = [
        figure.add_subplot(1, len(metric_names), axis_index)
        for axis_index in range(1, len(metric_names) + 1)
    ]
    for metric_name, axis in zip(metric_names, axes, strict=True):
        axis.scatter(
            runtime_performance_table["Tempo (s)"],
            runtime_performance_table[metric_name],
            color="#4472C4",
            edgecolors="black",
            s=70,
        )
        for model_name in runtime_performance_table.index:
            axis.annotate(
                str(model_name),
                (
                    runtime_performance_table.loc[model_name, "Tempo (s)"],
                    runtime_performance_table.loc[model_name, metric_name],
                ),
                xytext=(5, 5),
                textcoords="offset points",
                fontsize=8,
            )
        axis.set_title(f"Tempo x {metric_name}")
        axis.set_xlabel("Tempo total (segundos)")
        axis.set_ylabel("Desempenho")
        axis.set_ylim(-0.05, 1.05)
        axis.yaxis.set_major_formatter(PercentFormatter(xmax=1))
        axis.grid(alpha=0.25)

    figure.suptitle("Tempo de execução x desempenho por modelo")
    figure.tight_layout()

    return figure
