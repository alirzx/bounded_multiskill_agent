"""Convert semantic intent into a bounded execution plan."""
from pydantic import ValidationError

from ..errors import InvalidResponse
from ..schemas import Mode, RouteCandidate, RoutePlan, Status


def validate_candidate(candidate: RouteCandidate) -> RoutePlan:
    common = {"language": candidate.language}
    if len(candidate.skills) > 2 or candidate.status == Status.TOO_MANY:
        return RoutePlan(skills=[], mode=Mode.NONE, status=Status.TOO_MANY, **common)
    if candidate.status == Status.UNSUPPORTED:
        return RoutePlan(skills=[], mode=Mode.NONE, status=Status.UNSUPPORTED, **common)
    if candidate.status == Status.CLARIFY:
        return RoutePlan(skills=candidate.skills, mode=Mode.NONE, status=Status.CLARIFY, **common)
    try:
        return RoutePlan(skills=candidate.skills, mode=candidate.mode,
                         status=candidate.status, **common)
    except ValidationError:
        raise InvalidResponse("Incoherent routing plan.") from None
