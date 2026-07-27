REQUIRED_COLUMNS = [
    "response_id",
    "submitted_at",
    "product",
    "product_version",
    "platform",
    "country",
    "user_segment",
    "score1",
    "score2"
]


def validate_columns(df):
    missing = []

    for column in REQUIRED_COLUMNS:
        if column not in df.columns:
            missing.append(column)

    if missing:
        raise ValueError(
            f"Отсутствуют колонки: {missing}"
        )

    if df.empty:
        raise ValueError("Входные данные пустые.")

    return True
