from ..schemas import Skill
from .common import text_skill


def execute(provider, settings, task, trace):
    return text_skill(Skill.TRANSLATOR, provider, settings, task, trace)
