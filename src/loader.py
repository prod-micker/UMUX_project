import pandas as pd
from pathlib import Path

from src.logger import get_logger

log = get_logger(__name__)


def collect_files(paths):
    files = []

    for raw_path in paths:
        path = Path(raw_path)

        if path.is_file():
            files.append(path)

        elif path.is_dir():
            found = sorted(path.glob("*.csv"))

            if not found:
                raise ValueError(f"В папке {path} нет CSV файлов.")

            files.extend(found)

        else:
            raise ValueError(f"Неверный путь: {path}")

    return files


def load_data(paths):
    files = collect_files(paths)

    dfs = []

    for file in files:
        df = pd.read_csv(file, encoding="utf-8-sig")
        df["source_file"] = file.name

        log.info("Загружен файл %s: %d строк", file.name, len(df))

        dfs.append(df)

    result = pd.concat(dfs, ignore_index=True)

    log.info("Всего загружено строк: %d", len(result))

    return result
