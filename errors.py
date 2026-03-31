"""Custom exceptions for the spending analysis agent."""


class SpendingAgentError(Exception):
    """Base exception for spending agent errors."""


class AgentAuthError(SpendingAgentError):
    """Raised when AWS credentials or permissions are invalid."""


class AgentNotFoundError(SpendingAgentError):
    """Raised when the agent ID or alias is not found."""


class AgentServiceError(SpendingAgentError):
    """Raised on network or transient Bedrock Agent Runtime errors."""


class AgentUnexpectedError(SpendingAgentError):
    """Raised for any other unexpected error."""


class CSVParseError(SpendingAgentError):
    """Raised when a CSV file cannot be read (file not found, permissions)."""


class ChartError(SpendingAgentError):
    """Raised when chart generation or saving fails."""
