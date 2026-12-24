
from typing import TypedDict, Any


class EducationalWorkflowState(TypedDict, total=False):
    """
    Shared state for the AI-Powered Educational
    Content Development System.

    Supports content generation, validation, automatic
    corrections, human approval, and revision cycles.
    """

    # ------------------------------------------------------
    # USER INPUTS
    # ------------------------------------------------------

    topic: str
    level: str
    duration: str
    number_of_questions: int

    # ------------------------------------------------------
    # AGENT OUTPUTS
    # ------------------------------------------------------

    curriculum: str
    content: str
    assessment: str
    review: str

    # ------------------------------------------------------
    # VALIDATION RESULTS
    # ------------------------------------------------------

    objective_validation: dict[str, Any]
    content_validation: dict[str, Any]
    quiz_validation: dict[str, Any]

    # ------------------------------------------------------
    # WORKFLOW TRACKING
    # ------------------------------------------------------

    workflow_status: str
    current_stage: str
    execution_logs: list[dict[str, Any]]

    # ------------------------------------------------------
    # ERROR HANDLING
    # ------------------------------------------------------

    errors: list[str]

    # ------------------------------------------------------
    # HUMAN APPROVAL
    # ------------------------------------------------------

    approval_required: bool
    human_approved: bool
    approval_decision: str
    approval_feedback: str

    # ------------------------------------------------------
    # HUMAN REVISION MANAGEMENT
    # ------------------------------------------------------

    revision_count: int
    max_revisions: int
    revision_feedback: str
    revision_status: str

    # ------------------------------------------------------
    # AUTOMATIC OBJECTIVE CORRECTIONS
    # ------------------------------------------------------

    objective_auto_revision_count: int
    objective_revision_feedback: str

    # ------------------------------------------------------
    # AUTOMATIC QUIZ CORRECTIONS
    # ------------------------------------------------------

    quiz_auto_revision_count: int
    quiz_revision_feedback: str
