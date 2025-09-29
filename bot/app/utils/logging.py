import logging, sys

def setup_logging(level: str = "INFO") -> None:
    lvl = getattr(logging, level.upper(), logging.INFO)
    for h in logging.root.handlers[:]:
        logging.root.removeHandler(h)
    handler = logging.StreamHandler(stream=sys.stdout)
    handler.setLevel(lvl)
    handler.setFormatter(logging.Formatter(
        fmt="%(asctime)s %(levelname)s %(name)s — %(message)s",
        datefmt="%H:%M:%S",
    ))
    root = logging.getLogger()
    root.setLevel(lvl)
    root.addHandler(handler)
    logging.getLogger("aiogram").setLevel(lvl)
    logging.getLogger("aiohttp").setLevel(lvl)
    logging.getLogger("asyncio").setLevel(logging.WARNING)
    root.info("Logging initialized (level=%s)", level.upper())
