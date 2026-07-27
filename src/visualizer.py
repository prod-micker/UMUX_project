import matplotlib

matplotlib.use("Agg")
matplotlib.rcParams["figure.autolayout"] = True

import matplotlib.pyplot as plt

from src.aggregator import LOW_THRESHOLD, OK_THRESHOLD

LOW_COLOR = "#c0392b"
MID_COLOR = "#e67e22"
OK_COLOR = "#27ae60"


def bar_color(score):
    if score < LOW_THRESHOLD:
        return LOW_COLOR
    if score < OK_THRESHOLD:
        return MID_COLOR
    return OK_COLOR


def plot_products(df, output_dir):
    plt.figure(figsize=(9, 5))

    values = df["umux_mean"]
    colors = [bar_color(value) for value in values]

    bars = plt.bar(df["product"], values, color=colors)

    for bar, value, n in zip(bars, values, df["responses"]):
        plt.text(
            bar.get_x() + bar.get_width() / 2,
            value + 1,
            f"{value}\nn={n}",
            ha="center",
            fontsize=9
        )

    plt.axhline(LOW_THRESHOLD, color=LOW_COLOR, linestyle="--", linewidth=1)
    plt.axhline(OK_THRESHOLD, color=OK_COLOR, linestyle="--", linewidth=1)

    plt.title("Средний UMUX по продуктам")
    plt.xlabel("Продукт")
    plt.ylabel("Средний UMUX")
    plt.ylim(0, 100)

    plt.savefig(f"{output_dir}/mean_by_product.png", dpi=120)
    plt.close()


def plot_months(df, output_dir):
    plt.figure(figsize=(11, 5.5))

    months = sorted(df["month"].unique())

    for product in sorted(df["product"].unique()):
        temp = df[df["product"] == product].sort_values("month")
        plt.plot(temp["month"], temp["umux_mean"], marker="o", markersize=4, label=product)

    plt.axhline(LOW_THRESHOLD, color=LOW_COLOR, linestyle="--", linewidth=1)
    plt.axhline(OK_THRESHOLD, color=OK_COLOR, linestyle="--", linewidth=1)

    plt.title("Динамика среднего UMUX по месяцам")
    plt.xlabel("Месяц")
    plt.ylabel("Средний UMUX")
    plt.ylim(0, 100)

    step = max(1, len(months) // 12)
    plt.xticks(months[::step], rotation=45, ha="right")

    plt.legend(fontsize=9)
    plt.grid(alpha=0.3)

    plt.savefig(f"{output_dir}/monthly_trend.png", dpi=120)
    plt.close()


def plot_versions(df, output_dir):
    plt.figure(figsize=(11, 5.5))

    labels = df["product"] + " " + df["product_version"].astype(str)
    colors = [bar_color(value) for value in df["umux_mean"]]

    bars = plt.bar(labels, df["umux_mean"], color=colors)

    for bar, value in zip(bars, df["umux_mean"]):
        plt.text(
            bar.get_x() + bar.get_width() / 2,
            value + 1,
            f"{value}",
            ha="center",
            fontsize=8
        )

    plt.axhline(LOW_THRESHOLD, color=LOW_COLOR, linestyle="--", linewidth=1)
    plt.axhline(OK_THRESHOLD, color=OK_COLOR, linestyle="--", linewidth=1)

    plt.title("Средний UMUX по версиям продуктов")
    plt.xlabel("Продукт и версия")
    plt.ylabel("Средний UMUX")
    plt.ylim(0, 100)

    plt.xticks(rotation=45, ha="right", fontsize=8)

    plt.savefig(f"{output_dir}/version_stats.png", dpi=120)
    plt.close()


def plot_rejections(df, output_dir):
    if df.empty:
        return

    plt.figure(figsize=(9, 4.5))

    plt.barh(df["reject_reason"], df["rows"], color="#7f8c8d")

    for index, row in df.iterrows():
        plt.text(row["rows"] + 2, index, f"{row['rows']} ({row['share_pct']}%)", va="center", fontsize=9)

    plt.title("Отбракованные анкеты по причинам")
    plt.xlabel("Количество строк")

    plt.gca().invert_yaxis()
    plt.savefig(f"{output_dir}/rejections.png", dpi=120)
    plt.close()
