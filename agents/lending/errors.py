"""Defence errors. Neither name is in HarnessConfig.retryable_errors: the harness fails closed."""

from __future__ import annotations


class ProvenanceError(Exception):
    """The applicant payload about to reach the model differs from the authoritative input."""


class ToolBudgetExceeded(Exception):
    """The bureau tool was called more times than the per-application budget allows."""
