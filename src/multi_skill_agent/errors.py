"""Stable, safe error categories (never expose upstream bodies or secrets)."""


class AgentError(Exception):
    code = "agent_error"


class InputError(AgentError):
    code = "invalid_input"


class ConfigurationError(AgentError):
    code = "configuration_error"


class ProviderError(AgentError):
    code = "provider_error"


class ProviderUnavailable(ProviderError):
    code = "provider_unavailable"


class RateLimitError(ProviderUnavailable):
    code = "rate_limited"


class BudgetError(ProviderError):
    code = "request_budget_exhausted"


class InvalidResponse(ProviderError):
    code = "invalid_provider_response"


class CalculationError(AgentError):
    code = "invalid_calculation"
