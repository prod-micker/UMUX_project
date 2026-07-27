import pandas as pd

from src.logger import get_logger

log = get_logger(__name__)

# Словарь синонимов продуктов: ключ - нормализованное написание, значение - каноническое имя
PRODUCT_ALIASES = {
    "payments": "Payments",
    "payment": "Payments",
    "search": "Search",
    "serch": "Search",
    "onboarding": "Onboarding",
    "onboardng": "Onboarding",
    "checkout": "Checkout",
    "check out": "Checkout",
    "profile": "Profile"
}

PLATFORM_ALIASES = {
    "web": "Web",
    "android": "Android",
    "ios": "iOS"
}

SEGMENT_ALIASES = {
    "new": "new",
    "returning": "returning",
    "power": "power"
}

# Поля, без которых анкету посчитать нельзя
CRITICAL_COLUMNS = ["response_id", "product", "submitted_at", "score1", "score2"]

# Поля, отсутствие которых не мешает расчёту скора
OPTIONAL_COLUMNS = ["product_version", "platform", "country", "user_segment"]

UNKNOWN = "Unknown"


def reject(df, mask, reason, rejected):
    """Убирает строки по маске и складывает их в список отбракованных с указанием причины."""
    mask = mask.fillna(False)

    bad = df[mask].copy()

    if len(bad) > 0:
        bad["reject_reason"] = reason
        rejected.append(bad)
        log.info("Отбраковано %d строк, причина: %s", len(bad), reason)

    return df[~mask].copy()


def normalize_key(series):
    """Приводит текстовое поле к ключу для сопоставления: без регистра, пробелов и разделителей."""
    return (
        series.astype("string")
        .str.strip()
        .str.lower()
        .str.replace(r"[\s_\-]+", " ", regex=True)
        .replace({"": pd.NA, "nan": pd.NA, "none": pd.NA})
    )


def apply_aliases(series, aliases, column_name):
    """Сопоставляет значения со словарём. Несопоставленные пишет в лог и оставляет как есть."""
    key = normalize_key(series)
    mapped = key.map(aliases)

    unknown = key[mapped.isna() & key.notna()].unique()

    if len(unknown) > 0:
        log.warning(
            "Колонка %s: значения вне словаря %s (оставлены как есть)",
            column_name,
            list(unknown)
        )

    return mapped.fillna(key.str.title())


def remove_duplicates(df, rejected):
    mask = df.duplicated(subset="response_id", keep="first")
    return reject(df, mask, "duplicate_response_id", rejected)


def clean_dates(df, rejected):
    df["submitted_at"] = pd.to_datetime(df["submitted_at"], errors="coerce", format="mixed")
    df = reject(df, df["submitted_at"].isna(), "unparseable_date", rejected)
    future = df["submitted_at"] > pd.Timestamp.now()
    return reject(df, future, "date_in_future", rejected)


def clean_scores(df, rejected):
    for column in ["score1", "score2"]:
        df[column] = pd.to_numeric(df[column], errors="coerce")

    empty = df["score1"].isna() | df["score2"].isna()
    df = reject(df, empty, "score_not_numeric", rejected)

    not_integer = (df["score1"] % 1 != 0) | (df["score2"] % 1 != 0)
    df = reject(df, not_integer, "score_not_integer", rejected)

    out_of_range = (
        ~df["score1"].between(1, 5)
        | ~df["score2"].between(1, 5)
    )
    df = reject(df, out_of_range, "score_out_of_range", rejected)

    df["score1"] = df["score1"].astype(int)
    df["score2"] = df["score2"].astype(int)

    return df


def normalize_products(df):
    df["product"] = apply_aliases(df["product"], PRODUCT_ALIASES, "product")
    return df


def normalize_optional_columns(df):
    """Опциональные поля не отбраковываются, пропуски помечаются как Unknown."""
    df["platform"] = apply_aliases(df["platform"], PLATFORM_ALIASES, "platform")
    df["user_segment"] = apply_aliases(df["user_segment"], SEGMENT_ALIASES, "user_segment")

    df["country"] = normalize_key(df["country"]).str.upper()

    df["product_version"] = df["product_version"].astype("string").str.strip()

    for column in OPTIONAL_COLUMNS:
        df[column] = df[column].fillna(UNKNOWN)

    return df


def drop_missing_critical(df, rejected):
    for column in CRITICAL_COLUMNS:
        mask = df[column].isna()
        df = reject(df, mask, f"missing_{column}", rejected)

    return df
