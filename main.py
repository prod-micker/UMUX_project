import argparse
import os

import pandas as pd

from src.logger import get_logger, setup_logging
from src.loader import load_data
from src.validator import validate_columns

from src.cleaner import (
    clean_dates,
    clean_scores,
    drop_missing_critical,
    normalize_optional_columns,
    normalize_products,
    remove_duplicates
)

from src.scoring import calculate_umux

from src.aggregator import (
    add_month_column,
    build_rejection_stats,
    build_summary,
    mean_by_month,
    mean_by_product,
    mean_by_segment,
    mean_by_version,
    version_drops
)

from src.visualizer import (
    plot_months,
    plot_products,
    plot_rejections,
    plot_versions
)

log = get_logger(__name__)


def parse_args():
    parser = argparse.ArgumentParser(description="Пайплайн обработки анкет UMUX-Lite.")

    parser.add_argument(
        "--input",
        nargs="+",
        required=True,
        help="Путь к CSV файлу или папке с CSV. Можно указать несколько."
    )

    parser.add_argument(
        "--output",
        default="output",
        help="Папка для результатов (по умолчанию: output)."
    )

    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Уровень логирования (по умолчанию: INFO)."
    )

    return parser.parse_args()


def main():
    args = parse_args()

    os.makedirs(args.output, exist_ok=True)
    setup_logging(f"{args.output}/pipeline.log", args.log_level)

    # 1. Загрузка
    df = load_data(args.input)
    validate_columns(df)

    total_rows = len(df)

    # 2. Очистка и валидация. Отбракованные строки собираются в rejected.
    rejected = []

    df = remove_duplicates(df, rejected)
    df = clean_dates(df, rejected)
    df = clean_scores(df, rejected)
    df = normalize_products(df)
    df = normalize_optional_columns(df)
    df = drop_missing_critical(df, rejected)

    valid_rows = len(df)

    if valid_rows == 0:
        raise ValueError("После очистки не осталось ни одной валидной анкеты.")

    rejected_df = (
        pd.concat(rejected, ignore_index=True) if rejected else pd.DataFrame(columns=["reject_reason"])
    )

    log.info(
        "Валидных анкет: %d из %d (отбраковано %.1f%%)",
        valid_rows,
        total_rows,
        (total_rows - valid_rows) / total_rows * 100
    )

    # 3. Расчёт скора
    df = calculate_umux(df)
    df = add_month_column(df)

    # 4. Агрегация
    products = mean_by_product(df)
    versions = mean_by_version(df)
    months = mean_by_month(df)
    segments = mean_by_segment(df)
    rejection_stats = build_rejection_stats(rejected_df, total_rows)
    drops = version_drops(versions)

    # 5. Вывод
    df.to_csv(f"{args.output}/cleaned_data.csv", index=False)
    rejected_df.to_csv(f"{args.output}/rejected_rows.csv", index=False)

    products.to_csv(f"{args.output}/product_stats.csv", index=False)
    versions.to_csv(f"{args.output}/version_stats.csv", index=False)
    months.to_csv(f"{args.output}/monthly_stats.csv", index=False)
    segments.to_csv(f"{args.output}/segment_stats.csv", index=False)
    rejection_stats.to_csv(f"{args.output}/rejection_stats.csv", index=False)
    drops.to_csv(f"{args.output}/version_drops.csv", index=False)

    plot_products(products, args.output)
    plot_months(months, args.output)
    plot_versions(versions, args.output)
    plot_rejections(rejection_stats, args.output)

    summary = build_summary(total_rows, valid_rows, rejection_stats, products, drops)

    with open(f"{args.output}/summary.txt", "w", encoding="utf-8") as file:
        file.write(summary)

    print()
    print(summary)
    print()
    print(f"Результаты сохранены в папку: {args.output}")


if __name__ == "__main__":
    main()
