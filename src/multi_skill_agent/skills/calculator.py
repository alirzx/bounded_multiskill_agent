from ..errors import CalculationError
from ..schemas import ExpressionReply, Skill, SkillResult
from ..tools.arithmetic import calculate, looks_like_expression
from .common import generate_reply


def execute(provider, settings, task, trace):
    source = task.prior_output if task.prior_output is not None else task.prompt
    if looks_like_expression(source):
        expression = source
    else:
        reply = generate_reply(provider, settings, "calculator", task, ExpressionReply, trace)
        if reply.status == "clarify":
            return SkillResult(skill=Skill.CALCULATOR, status="clarify", text=reply.question)
        expression = reply.expression
    try:
        result = calculate(expression)
    except CalculationError as exc:
        text = (
            "عبارت محاسباتی نامعتبر یا خارج از محدوده پشتیبانی است."
            if task.plan.language == "fa"
            else str(exc)
        )
        return SkillResult(skill=Skill.CALCULATOR, status="clarify", text=text)
    return SkillResult(skill=Skill.CALCULATOR, status="ok", text=result, numeric_result=result)
