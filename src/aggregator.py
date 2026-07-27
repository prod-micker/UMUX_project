import pandas as pd

# Пороги интерпретации.
# 68 - отраслевая норма SUS (System Usability Scale). UMUX-Lite коррелирует с SUS
# 50 - граница явного неблагополучия
LOW_THRESHOLD = 50.0
OK_THRESHOLD = 68.0

# Ниже этого числа анкет среднее считается ненадёжным
MIN_SAMPLE = 30


def add_month_column(df):
    df["month"] = df["submitted_at"].dt.to_period("M").astype(str)
    return df


def aggregate(df, keys):
    """Среднее и размер выборки по любому набору ключей."""
    result = (
        df.groupby(keys)["umux_score"]
        .agg(umux_mean="mean", responses="count")
        .reset_index()
    )

    result["umux_mean"] = result["umux_mean"].round(1)

    return result


def mean_by_product(df):
    result = aggregate(df, ["product"])
    return result.sort_values("umux_mean").reset_index(drop=True)


def mean_by_version(df):
    result = aggregate(df, ["product", "product_version"])
    return result.sort_values(["product", "product_version"]).reset_index(drop=True)


def mean_by_month(df):
    result = aggregate(df, ["month", "product"])
    return result.sort_values(["product", "month"]).reset_index(drop=True)


def mean_by_segment(df):
    result = aggregate(df, ["product", "user_segment"])
    return result.sort_values(["product", "user_segment"]).reset_index(drop=True)


def build_rejection_stats(rejected_df, total_rows):
    """Количество и доля отбракованных анкет в разрезе причин."""
    if rejected_df.empty:
        return pd.DataFrame(columns=["reject_reason", "rows", "share_pct"])

    stats = (
        rejected_df.groupby("reject_reason")
        .size()
        .reset_index(name="rows")
        .sort_values("rows", ascending=False)
    )

    stats["share_pct"] = (stats["rows"] / total_rows * 100).round(2)

    return stats.reset_index(drop=True)


def label(score):
    if score < LOW_THRESHOLD:
        return "критично"
    if score < OK_THRESHOLD:
        return "ниже нормы"
    return "норма"


def version_drops(versions):
    """Версии, у которых средний UMUX ниже предыдущей версии того же продукта."""
    drops = []

    for product, group in versions.groupby("product"):
        group = group.sort_values("product_version")
        previous = None

        for _, row in group.iterrows():
            if previous is not None and row["umux_mean"] < previous["umux_mean"]:
                drops.append({
                    "product": product,
                    "version": row["product_version"],
                    "umux_mean": row["umux_mean"],
                    "prev_version": previous["product_version"],
                    "prev_umux": previous["umux_mean"],
                    "delta": round(row["umux_mean"] - previous["umux_mean"], 1)
                })
            previous = row

    return pd.DataFrame(drops)


def build_summary(total_rows, valid_rows, rejection_stats, products, drops):
    """Текстовая сводка."""
    rejected_rows = total_rows - valid_rows
    rejected_share = rejected_rows / total_rows * 100 if total_rows else 0

    lines = []
    lines.append("=" * 62)
    lines.append("СВОДКА ПО UMUX-LITE")
    lines.append("=" * 62)

    lines.append("")
    lines.append("КАЧЕСТВО ДАННЫХ")
    lines.append(f"  Загружено строк:   {total_rows}")
    lines.append(f"  Валидных анкет:    {valid_rows}")
    lines.append(f"  Отбраковано:       {rejected_rows} ({rejected_share:.1f}%)")

    if not rejection_stats.empty:
        lines.append("")
        lines.append("  Причины отбраковки:")
        for _, row in rejection_stats.iterrows():
            lines.append(f"    {row['reject_reason']:<28} {row['rows']:>5}  ({row['share_pct']}%)")

    lines.append("")
    lines.append("UMUX ПО ПРОДУКТАМ (порог: <50 критично, 50-68 ниже нормы)")
    for _, row in products.iterrows():
        note = "" if row["responses"] >= MIN_SAMPLE else "  [мало анкет]"
        lines.append(
            f"  {row['product']:<14} {row['umux_mean']:>6}   n={row['responses']:<5} "
            f"{label(row['umux_mean'])}{note}"
        )

    problems = products[products["umux_mean"] < OK_THRESHOLD]

    lines.append("")
    lines.append("ТРЕБУЮТ ВНИМАНИЯ")

    if problems.empty:
        lines.append("  Продуктов ниже порога нет.")
    else:
        for _, row in problems.iterrows():
            lines.append(f"  {row['product']}: {row['umux_mean']} ({label(row['umux_mean'])})")

    lines.append("")
    lines.append("ПАДЕНИЕ ОТНОСИТЕЛЬНО ПРЕДЫДУЩЕЙ ВЕРСИИ")

    if drops.empty:
        lines.append("  Ухудшений между версиями нет.")
    else:
        for _, row in drops.iterrows():
            lines.append(
                f"  {row['product']} {row['prev_version']} -> {row['version']}: "
                f"{row['prev_umux']} -> {row['umux_mean']} ({row['delta']:+})"
            )

    lines.append("")
    lines.append("=" * 62)

    return "\n".join(lines)
