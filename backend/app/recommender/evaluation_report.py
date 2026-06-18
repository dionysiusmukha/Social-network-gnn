import csv
from statistics import mean, pstdev
from pathlib import Path


METRICS_DIR = Path("reports/metrics")
GNN_TEST_METRICS = METRICS_DIR / "graphsage_test_metrics.csv"
GNN_CALIBRATION_METRICS = METRICS_DIR / "graphsage_calibration_metrics.csv"
GNN_RANKING_METRICS = METRICS_DIR / "graphsage_ranking_metrics.csv"
GNN_SPLIT_METRICS = METRICS_DIR / "graphsage_split_metrics.csv"
BASELINE_METRICS = METRICS_DIR / "baseline_link_prediction_metrics_fair.csv"
SCORE_EXPORT = METRICS_DIR / "original_model_scores_test_ml_001.csv"
STRUCTURAL_FEATURE_SAMPLE = METRICS_DIR / "structural_node_features_sample.csv"
OUTPUT_PATH = METRICS_DIR / "recommender_evaluation_report.md"
METHOD_LABELS = {
    "Common Neighbors": "Общие соседи",
    "Jaccard Coefficient": "Коэффициент Жаккара",
    "Adamic-Adar": "Adamic-Adar",
    "GraphSAGE": "GraphSAGE",
}


def read_single_row(path: Path) -> dict[str, str]:
    with open(path, "r", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        return next(reader)


def read_rows(path: Path) -> list[dict[str, str]]:
    with open(path, "r", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        return list(reader)


def format_float(value: str | float) -> str:
    return f"{float(value):.4f}"


def format_precise(value: float) -> str:
    return f"{value:.8f}"


def format_percent(value: float) -> str:
    return f"{value * 100:.1f}%"


def get_best_baseline(rows: list[dict[str, str]], metric: str) -> dict[str, str]:
    return max(
        rows,
        key=lambda row: float(row[metric])
    )


def format_method_name(method: str) -> str:
    return METHOD_LABELS.get(method, method)


def build_structural_features_section() -> list[str]:
    if not STRUCTURAL_FEATURE_SAMPLE.exists():
        return []

    rows = read_rows(STRUCTURAL_FEATURE_SAMPLE)

    if not rows:
        return []

    lines = [
        "",
        "## Структурные признаки вершин",
        "",
        "Для каждой вершины графа были рассчитаны три структурных признака. "
        "Степень вершины рассчитывается как количество инцидентных ей рёбер "
        "в неориентированном социальном графе. В модель передаётся не сырая "
        "степень, а нормализованное значение `degree / max_degree`, поэтому "
        "этот признак находится в диапазоне от 0 до 1.",
        "",
        "Коэффициент кластеризации рассчитан функцией `nx.clustering(graph)` "
        "из NetworkX. Он показывает, насколько соседи конкретной вершины "
        "связаны между собой. Значение 1.0 означает, что все соседи вершины "
        "образуют полный локальный кластер, а 0.0 означает отсутствие связей "
        "между соседями.",
        "",
        "PageRank рассчитан функцией `nx.pagerank(graph)` из NetworkX со "
        "стандартными параметрами, включая коэффициент затухания `alpha=0.85`. "
        "Так как граф неориентированный, каждое ребро фактически учитывается "
        "как двусторонний переход. PageRank отражает относительную важность "
        "вершины с учётом связей с другими важными вершинами.",
        "",
        "Ниже приведена выборка top-10 вершин по сырой степени. Полная таблица "
        "сохранена в `reports/metrics/structural_node_features.csv`, а выборка "
        "в `reports/metrics/structural_node_features_sample.csv`.",
        "",
        "| Node ID | Степень | Норм. степень | Коэф. кластеризации | PageRank |",
        "| ---: | ---: | ---: | ---: | ---: |",
    ]

    for row in rows:
        lines.append(
            (
                f"| {row['node_id']} | {row['degree']} | "
                f"{format_float(row['normalized_degree'])} | "
                f"{format_float(row['clustering_coefficient'])} | "
                f"{format_precise(float(row['pagerank']))} |"
            )
        )

    return lines


def build_split_metrics_section() -> list[str]:
    if not GNN_SPLIT_METRICS.exists():
        return []

    rows = read_rows(GNN_SPLIT_METRICS)

    if not rows:
        return []

    split_labels = {
        "train": "Обучающая",
        "validation": "Валидационная",
        "test": "Тестовая",
    }

    lines = [
        "",
        "## Метрики по обучающей, валидационной и тестовой выборкам",
        "",
        "Ниже приведены метрики сохранённой GraphSAGE-модели для всех трёх "
        "выборок. Разбиение воспроизведено с фиксированным `random_seed=42`, "
        "так как исходный `train.py` сохранял итоговые метрики, но не сохранял "
        "сами списки train/validation/test рёбер.",
        "",
        "| Выборка | Positive | Negative | Всего пар | Loss | AUC | AP |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]

    for row in rows:
        lines.append(
            (
                f"| {split_labels.get(row['split'], row['split'])} | "
                f"{row['positive_pairs']} | "
                f"{row['negative_pairs']} | "
                f"{row['pairs']} | "
                f"{format_float(row['loss'])} | "
                f"{format_float(row['auc'])} | "
                f"{format_float(row['ap'])} |"
            )
        )

    lines.extend([
        "",
        "Во всех трёх выборках используется одинаковое соотношение положительных "
        "и отрицательных примеров 1:1. Близкие значения AUC и AP на train, "
        "validation и test показывают, что качество модели стабильно и не "
        "наблюдается резкого разрыва между обучением и проверкой.",
    ])

    return lines


def build_score_diagnostics_section() -> list[str]:
    if not SCORE_EXPORT.exists():
        return []

    rows = read_rows(SCORE_EXPORT)

    if not rows:
        return []

    raw_logits = [
        float(row["raw_logit"])
        for row in rows
    ]
    sigmoid_scores = [
        float(row["sigmoid_score"])
        for row in rows
    ]
    display_scores = [
        float(row["display_score"])
        for row in rows
    ]

    sigmoid_saturated_count = sum(
        1
        for score in sigmoid_scores
        if score >= 0.99
    )
    sigmoid_rounded_unique_count = len({
        round(score, 6)
        for score in sigmoid_scores
    })

    raw_range = max(raw_logits) - min(raw_logits)
    sigmoid_range = max(sigmoid_scores) - min(sigmoid_scores)
    display_range = max(display_scores) - min(display_scores)

    return [
        "",
        "## Диагностика шкалы оценок",
        "",
        "Эти показатели рассчитаны по top-20 экспортированным рекомендациям "
        f"из файла `{SCORE_EXPORT}`. Они объясняют, почему сырые значения "
        "sigmoid не стоит напрямую показывать в интерфейсе как проценты "
        "релевантности.",
        "",
        "| Метрика | Значение |",
        "| --- | ---: |",
        f"| Количество экспортированных рекомендаций | {len(rows)} |",
        f"| Минимальный raw logit | {format_float(min(raw_logits))} |",
        f"| Максимальный raw logit | {format_float(max(raw_logits))} |",
        f"| Диапазон raw logit | {format_float(raw_range)} |",
        f"| Средний raw logit | {format_float(mean(raw_logits))} |",
        f"| Стандартное отклонение raw logit | {format_float(pstdev(raw_logits))} |",
        f"| Минимальный sigmoid | {format_precise(min(sigmoid_scores))} |",
        f"| Максимальный sigmoid | {format_precise(max(sigmoid_scores))} |",
        f"| Диапазон sigmoid | {format_precise(sigmoid_range)} |",
        f"| Стандартное отклонение sigmoid | {format_precise(pstdev(sigmoid_scores))} |",
        (
            f"| Значения sigmoid >= 0.99 | {sigmoid_saturated_count}/"
            f"{len(rows)} ({format_percent(sigmoid_saturated_count / len(rows))}) |"
        ),
        f"| Уникальные sigmoid после округления до 6 знаков | {sigmoid_rounded_unique_count} |",
        f"| Минимальная отображаемая оценка | {format_float(min(display_scores))} |",
        f"| Максимальная отображаемая оценка | {format_float(max(display_scores))} |",
        f"| Диапазон отображаемой оценки | {format_float(display_range)} |",
        "",
        "Диагностика показывает насыщение sigmoid: модель продолжает ранжировать "
        "кандидатов по raw logit, но sigmoid сжимает верхние рекомендации почти "
        "до одинаковых значений около 1.0. Поэтому для интерфейса лучше подходят "
        "калиброванные отображаемые оценки, а не сырые sigmoid-значения.",
    ]


def build_calibration_metrics_section() -> list[str]:
    if not GNN_CALIBRATION_METRICS.exists():
        return []

    metrics = read_single_row(GNN_CALIBRATION_METRICS)

    return [
        "",
        "## Проверка калибровки вероятностей",
        "",
        "Эта дополнительная проверка оценивает, насколько sigmoid-выходы модели "
        "похожи на хорошо откалиброванные вероятности на воспроизведённой "
        "тестовой выборке для задачи предсказания рёбер. Чем ниже Brier score "
        "и ECE, тем лучше.",
        "",
        "| Метрика | Значение |",
        "| --- | ---: |",
        f"| Random seed | {metrics['random_seed']} |",
        f"| Тестовые пары | {metrics['test_pairs']} |",
        f"| Положительные пары | {metrics['positive_pairs']} |",
        f"| Отрицательные пары | {metrics['negative_pairs']} |",
        f"| Test loss | {format_float(metrics['test_loss'])} |",
        f"| Brier score | {format_float(metrics['brier_score'])} |",
        f"| Expected calibration error, 10 интервалов | {format_float(metrics['ece'])} |",
        f"| Средняя sigmoid-вероятность | {format_float(metrics['mean_probability'])} |",
        f"| Минимальная sigmoid-вероятность | {format_float(metrics['min_probability'])} |",
        f"| Максимальная sigmoid-вероятность | {format_float(metrics['max_probability'])} |",
        f"| Стандартное отклонение sigmoid-вероятности | {format_float(metrics['probability_std'])} |",
        (
            f"| Sigmoid-вероятности >= 0.99 | "
            f"{metrics['saturated_probability_count']} "
            f"({format_percent(float(metrics['saturated_probability_share']))}) |"
        ),
        "",
        "Эти метрики калибровки отделены от AUC/AP. Модель может хорошо "
        "ранжировать пары пользователей, но при этом выдавать sigmoid-значения, "
        "которые не стоит интерпретировать как точные вероятности.",
    ]


def build_ranking_metrics_section() -> list[str]:
    if not GNN_RANKING_METRICS.exists():
        return []

    rows = read_rows(GNN_RANKING_METRICS)

    if not rows:
        return []

    lines = [
        "",
        "## Метрики ранжирования Top-K",
        "",
        "Precision@K, Recall@K и NDCG@K напрямую оценивают список рекомендаций: "
        "для каждого исходного пользователя модель ранжирует скрытые положительные "
        "связи относительно сэмплированных отрицательных кандидатов. Пользователи, "
        "у которых меньше K тестовых кандидатов, исключаются из расчёта для этого K.",
        "",
        "| K | Пользователи | Пары-кандидаты | Среднее число релевантных пар | Precision@K | Recall@K | NDCG@K |",
        "| ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]

    for row in rows:
        lines.append(
            (
                f"| {row['k']} | {row['evaluated_users']} | "
                f"{row['candidate_pairs']} | "
                f"{format_float(row['mean_relevant_pairs'])} | "
                f"{format_float(row['precision_at_k'])} | "
                f"{format_float(row['recall_at_k'])} | "
                f"{format_float(row['ndcg_at_k'])} |"
            )
        )

    rows_by_k = {
        int(row["k"]): row
        for row in rows
    }

    lines.extend([
        "",
        "Precision@K показывает, какая доля пользователей в первых K позициях "
        "является настоящими скрытыми связями из тестовой выборки. Recall@K "
        "показывает, какую долю всех скрытых релевантных связей пользователя "
        "модель смогла восстановить в первых K позициях. NDCG@K дополнительно "
        "учитывает порядок: правильные рекомендации ближе к началу списка "
        "получают больший вес.",
        "",
        "## Подробный анализ Top-K метрик",
        "",
        "Top-K метрики ближе к реальной продуктовой задаче, чем AUC и AP, потому "
        "что интерфейс показывает конечный список рекомендаций, а не все возможные "
        "пары пользователей. В данном эксперименте модель оценивается по тому, "
        "как она ранжирует скрытые положительные связи относительно "
        "сэмплированных отрицательных кандидатов для каждого пользователя.",
        "",
        "### Интерпретация результатов",
        "",
        (
            "При K=5 значение Precision@5 равно "
            f"{format_float(rows_by_k[5]['precision_at_k'])}. Это означает, что "
            "в среднем около 3.72 пользователя из первых 5 рекомендаций являются "
            "настоящими скрытыми связями из тестовой выборки. Recall@5 равен "
            f"{format_float(rows_by_k[5]['recall_at_k'])}, поэтому модель "
            "восстанавливает большую часть скрытых релевантных связей даже "
            "в коротком списке рекомендаций."
        ) if 5 in rows_by_k else "",
        "",
        (
            "При K=10 значение Precision@10 равно "
            f"{format_float(rows_by_k[10]['precision_at_k'])}, а NDCG@10 достигает "
            f"{format_float(rows_by_k[10]['ndcg_at_k'])}. Это показывает, что "
            "релевантные кандидаты не только попадают в список рекомендаций, "
            "но и обычно располагаются близко к его началу для пользователей "
            "с минимум 10 тестовыми кандидатами."
        ) if 10 in rows_by_k else "",
        "",
        (
            "При K=20 все три метрики имеют очень высокие значения, но этот "
            "результат нужно интерпретировать осторожно: только "
            f"{rows_by_k[20]['evaluated_users']} пользователя имели минимум "
            "20 тестовых кандидатов и были включены в расчёт. Поэтому K=20 "
            "полезен как дополнительная проверка, а K=5 и K=10 являются более "
            "устойчивыми для общих выводов."
        ) if 20 in rows_by_k else "",
        "",
        "Значения для разных K нельзя строго сравнивать напрямую, потому что "
        "множество оцениваемых пользователей меняется при изменении K. Чем больше "
        "K, тем больше тестовых кандидатов требуется, поэтому в расчёт попадает "
        "меньше пользователей.",
        "",
        "### Precision@K",
        "",
        "Precision@K отвечает на вопрос: какая доля первых K рекомендованных "
        "пользователей действительно является релевантной согласно скрытым "
        "тестовым связям?",
        "",
        "Плюсы:",
        "",
        "- Метрика легко интерпретируется для интерфейса: высокий Precision@K "
        "означает, что видимый список рекомендаций содержит много полезных "
        "кандидатов.",
        "- Хорошо подходит для сценариев, где интерфейс показывает небольшое "
        "количество пользователей, например 5, 10 или 20 рекомендаций.",
        "- Не зависит от калибровки вероятностей, а оценивает только порядок "
        "ранжирования.",
        "",
        "Минусы:",
        "",
        "- Игнорирует релевантных пользователей, которые находятся ниже позиции K.",
        "- Не различает, находится ли релевантный пользователь на первом или, "
        "например, пятом месте: оба варианта считаются попаданием в top-K.",
        "- Может выглядеть завышенной, если среди тестовых кандидатов много лёгких "
        "отрицательных примеров или если оцениваются только пользователи с "
        "достаточным числом кандидатов.",
        "",
        "### Recall@K",
        "",
        "Recall@K отвечает на вопрос: какую долю всех скрытых релевантных связей "
        "пользователя модель смогла восстановить в первых K рекомендациях?",
        "",
        "Плюсы:",
        "",
        "- Показывает, насколько полно модель находит релевантных пользователей.",
        "- Полезна в сценариях, где пропуск хорошей рекомендации считается "
        "существенной ошибкой.",
        "- Дополняет Precision@K: precision показывает качество видимого списка, "
        "а recall показывает покрытие скрытых положительных связей.",
        "",
        "Минусы:",
        "",
        "- Сильно зависит от того, сколько положительных связей есть у каждого "
        "пользователя в тестовой выборке.",
        "- Может быть низкой для пользователей с большим числом скрытых связей, "
        "даже если верхняя часть списка рекомендаций качественная.",
        "- Не штрафует плохой порядок внутри top-K, если релевантные элементы "
        "всё же попали в первые K позиций.",
        "",
        "### NDCG@K",
        "",
        "NDCG@K оценивает не только факт попадания релевантных пользователей "
        "в первые K позиций, но и их порядок. Правильная рекомендация на первом "
        "месте даёт больший вклад, чем правильная рекомендация на десятом месте.",
        "",
        "Плюсы:",
        "",
        "- Лучше отражает качество ранжирования, когда порядок рекомендаций важен.",
        "- Вознаграждает модель за размещение релевантных пользователей ближе "
        "к началу списка.",
        "- Нормализуется для разных пользователей, поэтому может усредняться "
        "между пользователями.",
        "",
        "Минусы:",
        "",
        "- Менее интуитивна, чем Precision@K и Recall@K.",
        "- В данной бинарной постановке задачи релевантность принимает только "
        "значения 0 или 1, поэтому NDCG@K не отражает разные уровни предпочтения "
        "пользователя.",
        "- Очень высокий NDCG может возникать, если набор кандидатов проще, чем "
        "реальный сценарий приложения со всеми возможными пользователями.",
        "",
        "### Общий вывод",
        "",
        "Top-K метрики подтверждают, что GraphSAGE эффективно решает задачу "
        "ранжирования рекомендаций: Precision@K и Recall@K показывают, что "
        "многие скрытые связи восстанавливаются в первых позициях, а NDCG@K "
        "показывает, что релевантные пользователи обычно расположены близко "
        "к началу списка. Основное ограничение заключается в том, что оценка "
        "использует сэмплированных отрицательных кандидатов из offline test split. "
        "Поэтому эти метрики демонстрируют высокое качество offline-ранжирования, "
        "но не гарантируют такую же пользовательскую вовлечённость в реальном "
        "online-сценарии.",
    ])

    return lines


def build_report() -> str:
    gnn = read_single_row(GNN_TEST_METRICS)
    baselines = read_rows(BASELINE_METRICS)

    best_auc_baseline = get_best_baseline(
        baselines,
        "auc"
    )
    best_ap_baseline = get_best_baseline(
        baselines,
        "ap"
    )

    gnn_auc = float(gnn["test_auc"])
    gnn_ap = float(gnn["test_ap"])

    auc_lift = gnn_auc - float(best_auc_baseline["auc"])
    ap_lift = gnn_ap - float(best_ap_baseline["ap"])

    lines = [
        "# Отчёт об оценке рекомендательной системы",
        "",
        "## Постановка задачи",
        "",
        "Нейросетевая рекомендательная система оценивается как модель "
        "предсказания рёбер в графе: для пары пользователей модель оценивает, "
        "насколько вероятна социальная связь между ними.",
        "",
        "Сырой выход модели представляет собой logit. Во время обучения и "
        "тестирования он преобразуется через sigmoid в значение, похожее на "
        "вероятность, чтобы рассчитывать метрики бинарного предсказания связей. "
        "В интерфейсе приложения проценты рекомендаций калибруются отдельно, "
        "поскольку большие logit-значения могут насыщать sigmoid почти до 1.0.",
        "",
        "## Модель",
        "",
        "- Архитектура: GraphSAGE",
        "- Задача: бинарное предсказание связи между пользователями",
        "- Функция потерь: BCEWithLogitsLoss",
        "- Тестовая выборка: скрытые рёбра графа и отрицательные сэмплы",
    ]

    lines.extend(build_structural_features_section())

    lines.extend([
        "",
        "## Метрики",
        "",
        "- AUC: качество ранжирования положительных и отрицательных пар пользователей.",
        "- AP: average precision, полезная метрика для ранжирования рекомендаций "
        "при разреженных положительных примерах.",
        "- Test loss: бинарная кросс-энтропия на скрытых тестовых примерах.",
        "",
        "## Результаты GNN на тестовой выборке",
        "",
        "| Метрика | Значение |",
        "| --- | ---: |",
        f"| Лучшая эпоха | {gnn['best_epoch']} |",
        f"| Test loss | {format_float(gnn['test_loss'])} |",
        f"| Test AUC | {format_float(gnn_auc)} |",
        f"| Test AP | {format_float(gnn_ap)} |",
        "",
        "## Сравнение с базовыми методами",
        "",
        "| Метод | AUC | AP |",
        "| --- | ---: | ---: |",
    ])

    for row in baselines:
        lines.append(
            (
                f"| {format_method_name(row['method'])} | "
                f"{format_float(row['auc'])} | {format_float(row['ap'])} |"
            )
        )

    lines.extend([
        f"| GraphSAGE | {format_float(gnn_auc)} | {format_float(gnn_ap)} |",
        "",
        "## Улучшение относительно лучшего базового метода",
        "",
        "| Метрика | Лучший базовый метод | GraphSAGE | Разница |",
        "| --- | ---: | ---: | ---: |",
        (
            f"| AUC | {format_float(best_auc_baseline['auc'])} "
            f"({format_method_name(best_auc_baseline['method'])}) | "
            f"{format_float(gnn_auc)} | "
            f"+{format_float(auc_lift)} |"
        ),
        (
            f"| AP | {format_float(best_ap_baseline['ap'])} "
            f"({format_method_name(best_ap_baseline['method'])}) | "
            f"{format_float(gnn_ap)} | "
            f"+{format_float(ap_lift)} |"
        ),
        "",
        "## Интерпретация",
        "",
        "AUC, близкий к 1.0, означает, что модель обычно ранжирует настоящую "
        "социальную связь выше, чем сэмплированную отрицательную пару. AP, "
        "близкий к 1.0, означает, что модель эффективно размещает настоящие "
        "связи ближе к началу ранжированного списка кандидатов.",
        "",
        "В текущем эксперименте GraphSAGE превосходит структурные базовые методы. "
        "Это подтверждает вывод о том, что обучаемые эмбеддинги узлов лучше "
        "захватывают закономерности графа, чем только ручные метрики соседства.",
    ])

    lines.extend(build_split_metrics_section())
    lines.extend(build_ranking_metrics_section())
    lines.extend(build_score_diagnostics_section())
    lines.extend(build_calibration_metrics_section())

    lines.extend([
        "",
        "## Что указать в письменном отчёте",
        "",
        "В письменной работе стоит указать:",
        "",
        "1. Постановку задачи как link prediction: положительные примеры — "
        "существующие рёбра, отрицательные примеры — сэмплированные пары без ребра.",
        "2. Стратегию разделения данных на train/validation/test.",
        "3. AUC и AP как основные объективные метрики качества.",
        "4. Сравнение с базовыми методами: Общие соседи, Коэффициент Жаккара "
        "и Adamic-Adar.",
        "5. Уточнение, что проценты в интерфейсе являются калиброванными "
        "отображаемыми оценками, а offline-метрики считаются по raw logits "
        "и sigmoid-выходам модели.",
    ])

    return "\n".join(lines) + "\n"


def main():
    if not GNN_TEST_METRICS.exists():
        raise FileNotFoundError(GNN_TEST_METRICS)

    if not BASELINE_METRICS.exists():
        raise FileNotFoundError(BASELINE_METRICS)

    report = build_report()

    OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )
    OUTPUT_PATH.write_text(
        report,
        encoding="utf-8"
    )

    print(f"Evaluation report saved to {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
