import logging

def setup_logging(level: str) -> None:
    logging.basicConfig(
        level=level.upper(),
        format="%(levelname)s:     %(name)s: %(message)s %(asctime)s ",
    )