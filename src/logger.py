import logging

LOG_FORMAT = "%(asctime)s [%(levelname)s] %(name)s: %(message)s"

# Библиотеки, служебные сообщения которых не должны засорять лог пайплайна
NOISY_LOGGERS = ["matplotlib", "PIL"]


def setup_logging(log_file, log_level="INFO"):
    """Настраивает вывод лога в консоль и в файл. Вызывается один раз из точки входа."""
    logging.basicConfig(
        level=log_level,
        format=LOG_FORMAT,
        handlers=[
            logging.FileHandler(log_file, mode="w", encoding="utf-8"),
            logging.StreamHandler()
        ],
        force=True
    )

    for name in NOISY_LOGGERS:
        logging.getLogger(name).setLevel(logging.WARNING)


def get_logger(name):
    """Логгер модуля. Имя попадает в лог, поэтому видно, на каком шаге возникло сообщение."""
    return logging.getLogger(name)
