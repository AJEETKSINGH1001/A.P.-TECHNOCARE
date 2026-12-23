import logging
from .settings import LOG_DIR

def setup_logging():
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    fmt=logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s")
    root=logging.getLogger(); root.setLevel(logging.INFO)
    if not root.handlers:
        fh=logging.FileHandler(LOG_DIR/"application.log", encoding="utf-8"); fh.setFormatter(fmt); root.addHandler(fh)
        eh=logging.FileHandler(LOG_DIR/"error.log", encoding="utf-8"); eh.setLevel(logging.ERROR); eh.setFormatter(fmt); root.addHandler(eh)
