from functools import lru_cache
from importlib.resources import files


@lru_cache(maxsize=12)
def load_prompt(name: str) -> str:
    return files("multi_skill_agent").joinpath("prompts", name + ".txt").read_text(
        encoding="utf-8"
    )
