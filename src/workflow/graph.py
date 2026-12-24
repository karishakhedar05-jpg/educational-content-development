
import re
import uuid
from datetime import datetime
from typing import Any

from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import interrupt, Command

from src.workflow.state import EducationalWorkflowState

from src.agents.curriculum_agent import CurriculumPlanningAgent
from src.agents.content_agent import ContentCreationAgent
from src.agents.assessment_agent import AssessmentAgent
from src.agents.review_agent import ReviewAgent

from src.tools.objective_validator import ObjectiveValidator
from src.tools.content_checker import ContentQualityChecker
from src.tools.quiz_validator import QuizValidator

from src.utils.logger import (
    log_agent_execution,
    log_tool_call,
    log_error,
    log_workflow_start,
    log_workflow_complete,
)


# ==========================================================
# INITIALIZE AGENTS AND TOOLS
# ==========================================================

curriculum_agent = CurriculumPlanningAgent()
content_agent = ContentCreationAgent()
assessment_agent = AssessmentAgent()
review_agent = ReviewAgent()

objective_validator = ObjectiveValidator()
content_checker = ContentQualityChecker()
quiz_validator = QuizValidator()

memory = MemorySaver()

MAX_REVISIONS = 3
MAX_OBJECTIVE_AUTO_REVISIONS = 3
MAX_QUIZ_AUTO_REVISIONS = 3


# ==========================================================
# HELPER FUNCTIONS
# ==========================================================

def add_error(state: dict, message: str) -> list:
    errors = list(state.get("errors", []))
    errors.append(message)
    return errors


def record_event(
    state: dict,
    event_type: str,
    name: str,
    status: str,
    details: str = "",
) -> list:

    logs = list(state.get("execution_logs", []))

    logs.append({
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "event_type": event_type,
        "name": name,
        "status": status,
        "details": details,
    })

    return logs


def agent_failed(output: Any) -> bool:
    return "Agent Error:" in str(output)


def normalise_heading(text: str) -> str:
    """Remove Markdown and section numbering from a heading."""

    heading = text.strip().lower()

    heading = re.sub(r"^#{1,6}\s*", "", heading)

    heading = re.sub(
        r"^\s*\d+(?:\.\d+)*[.)]?\s*",
        "",
        heading,
    )

    heading = heading.strip(" \t#*:.-")

    return heading


def extract_objectives(curriculum: str) -> list:
    """
    Extract only numbered or bulleted learning objectives.

    Handles headings such as:
        2. Learning Objectives
        ## 2. Learning Objectives
        3. Prerequisite Knowledge

    Stops extraction when the next curriculum section begins.
    """

    if not isinstance(curriculum, str) or not curriculum.strip():
        return []

    objectives = []
    inside_objectives = False

    stop_headings = {
        "prerequisite knowledge",
        "topics and subtopics",
        "teaching sequence",
        "suggested teaching methods",
        "required learning resources",
        "expected learning outcomes",
        "lesson duration",
        "conclusion",
        "summary",
        "assessment",
        "assessment methods",
        "learning activities",
        "teaching resources",
        "references",
    }

    objective_heading_pattern = re.compile(
        r"\blearning objectives?\b",
        re.IGNORECASE,
    )

    list_pattern = re.compile(
        r"^\s*(?:[-*•]\s+|\d+[.)]\s+)(.+?)\s*$"
    )

    for line in curriculum.splitlines():

        cleaned = line.strip()

        if not cleaned:
            continue

        heading = normalise_heading(cleaned)

        # Start collecting objectives.
        if objective_heading_pattern.search(heading):

            inside_objectives = True
            continue

        if not inside_objectives:
            continue

        # Stop when the next curriculum section begins.
        if heading in stop_headings:
            break

        # Also recognise numbered or Markdown section headings.
        possible_heading = re.sub(
            r"^#{1,6}\s*",
            "",
            cleaned,
        )

        possible_heading = re.sub(
            r"^\s*\d+(?:\.\d+)*[.)]?\s*",
            "",
            possible_heading,
        )

        possible_heading = possible_heading.strip(" #*:.-").lower()

        if possible_heading in stop_headings:
            break

        # Extract only actual numbered or bulleted list items.
        match = list_pattern.match(cleaned)

        if match:

            objective = match.group(1).strip()

            # Ignore empty list items.
            if objective:
                objectives.append(objective)

    return objectives


def clean_question_text(text: str) -> str:

    text = text.strip()

    text = re.sub(
        r"^(?:Question\s*)?\d+\s*[.)]\s*",
        "",
        text,
        flags=re.IGNORECASE,
    )

    text = re.sub(
        r"\(\s*\d+\s*points?\s*\)\s*$",
        "",
        text,
        flags=re.IGNORECASE,
    )

    return text.strip()


def extract_quiz_questions(assessment: str) -> list:
    """Extract MCQs and short-answer questions."""

    if not isinstance(assessment, str) or not assessment.strip():
        return []

    questions = []

    section_b_match = re.search(
        r"(?im)^\s*SECTION\s+B\s*:\s*SHORT[\s-]*ANSWER"
        r"(?:\s+QUESTIONS?)?",
        assessment,
    )

    if section_b_match:
        mcq_text = assessment[:section_b_match.start()]
        short_text = assessment[section_b_match.end():]
    else:
        mcq_text = assessment
        short_text = ""

    option_pattern = re.compile(
        r"(?<![A-Za-z0-9])([A-D])\s*[\)]\s*",
        flags=re.IGNORECASE,
    )

    answer_pattern = re.compile(
        r"(?im)^\s*Correct\s+answer\s*:\s*([A-D])\b[^\n]*"
    )

    answer_matches = list(answer_pattern.finditer(mcq_text))
    previous_answer_end = 0

    for answer_match in answer_matches:

        correct_answer = answer_match.group(1).upper()

        question_block = mcq_text[
            previous_answer_end:answer_match.start()
        ]

        option_matches = list(
            option_pattern.finditer(question_block)
        )

        selected_group = None

        for index in range(len(option_matches) - 3):

            group = option_matches[index:index + 4]

            labels = [
                match.group(1).upper()
                for match in group
            ]

            if labels == ["A", "B", "C", "D"]:
                selected_group = group

        if selected_group is None:
            previous_answer_end = answer_match.end()
            continue

        first_option = selected_group[0]
        options = {}

        for option_index, marker in enumerate(selected_group):

            if option_index < 3:
                end_position = selected_group[
                    option_index + 1
                ].start()
            else:
                end_position = len(question_block)

            options[marker.group(1).upper()] = (
                question_block[marker.end():end_position].strip()
            )

        prefix = question_block[:first_option.start()]

        prefix_lines = [
            line.strip()
            for line in prefix.splitlines()
            if line.strip()
        ]

        question_text = (
            clean_question_text(prefix_lines[-1])
            if prefix_lines else ""
        )

        if (
            question_text
            and len(options) == 4
            and all(options.get(label) for label in "ABCD")
            and correct_answer in options
        ):

            questions.append({
                "type": "mcq",
                "question": question_text,
                "options": options,
                "correct_answer": correct_answer,
            })

        previous_answer_end = answer_match.end()

    if short_text:

        short_lines = short_text.splitlines()
        question_candidates = []

        for line_index, line in enumerate(short_lines):

            cleaned = line.strip()

            if not cleaned:
                continue

            if cleaned.upper().startswith("SECTION"):
                continue

            if re.match(
                r"^Model\s+answer\s*:",
                cleaned,
                flags=re.IGNORECASE,
            ):
                continue

            if re.match(
                r"^(?:Explanation|Correct answer)\s*:",
                cleaned,
                flags=re.IGNORECASE,
            ):
                continue

            has_marks = bool(
                re.search(
                    r"\(\s*\d+\s*points?\s*\)\s*$",
                    cleaned,
                    flags=re.IGNORECASE,
                )
            )

            if cleaned.endswith("?") or has_marks:

                question_text = clean_question_text(cleaned)

                if question_text:
                    question_candidates.append(
                        (line_index, question_text)
                    )

        for candidate_index, (
            line_index,
            question_text,
        ) in enumerate(question_candidates):

            if candidate_index + 1 < len(question_candidates):
                next_question_index = (
                    question_candidates[candidate_index + 1][0]
                )
            else:
                next_question_index = len(short_lines)

            model_answer = ""

            for answer_index in range(
                line_index + 1,
                next_question_index,
            ):

                answer_line = short_lines[answer_index].strip()

                if not answer_line:
                    continue

                answer_match = re.match(
                    r"Model\s+answer\s*:\s*(.*)",
                    answer_line,
                    flags=re.IGNORECASE,
                )

                if answer_match:

                    answer_parts = [
                        answer_match.group(1).strip()
                    ]

                    for continuation_index in range(
                        answer_index + 1,
                        next_question_index,
                    ):

                        continuation = short_lines[
                            continuation_index
                        ].strip()

                        if continuation:
                            answer_parts.append(continuation)

                    model_answer = " ".join(
                        answer_parts
                    ).strip()

                    break

            questions.append({
                "type": "short_answer",
                "question": question_text,
                "model_answer": model_answer,
            })

    return questions


def validation_passed(result: dict) -> bool:
    return bool(result.get("valid", False))


def build_objective_revision_feedback(result: dict) -> str:
    """Convert objective validation findings into agent instructions."""

    feedback_lines = [
        "Revise the learning objectives to satisfy the objective validator.",
        "Keep the objectives relevant to the topic and learning level.",
        "Every objective must begin with an observable, measurable action verb.",
        "Avoid vague words such as understand, know, and learn about.",
        "Use verbs such as Explain, Identify, Compare, Calculate, Analyse, "
        "Evaluate, Describe, Demonstrate, or Apply.",
        "Keep each objective clear, specific, and assessable.",
    ]

    for warning in result.get("warnings", []):
        feedback_lines.append(f"Address this warning: {warning}")

    for error in result.get("errors", []):
        feedback_lines.append(f"Correct this error: {error}")

    return "\n".join(feedback_lines)


def build_quiz_revision_feedback(result: dict) -> str:
    """Convert quiz validation findings into actionable agent instructions."""

    feedback_lines = [
        "Regenerate the assessment and correct every quiz validation issue below.",
        "Keep the requested total number of questions and the required question format.",
        "Do not repeat, lightly reword, or duplicate any question.",
        "Test a different concept, property, process, or application in each question.",
        "For every MCQ, provide exactly four distinct options (A, B, C, D) and one valid correct answer.",
        "For every short-answer question, include a clear model answer.",
        "Check the complete final assessment for duplicate or missing questions before returning it.",
    ]

    for error in result.get("errors", []):
        feedback_lines.append(f"Correct this validation error: {error}")

    for warning in result.get("warnings", []):
        feedback_lines.append(f"Address this validation warning: {warning}")

    return "\n".join(feedback_lines)


def read_multiline_feedback() -> str:

    print("\nEnter rejection feedback.")
    print("You can enter multiple lines.")
    print("Type END on a separate line when finished.\n")

    feedback_lines = []

    while True:

        try:
            line = input()

        except EOFError:
            print(
                "\n[INPUT] End of input reached. "
                "Using the feedback entered so far."
            )
            break

        if line.strip().upper() == "END":
            break

        feedback_lines.append(line)

    feedback = "\n".join(feedback_lines).strip()

    if not feedback:
        print(
            "[INPUT] No feedback entered. "
            "The workflow will use its default revision feedback."
        )
    else:
        print(
            f"\n[INPUT] Captured {len(feedback_lines)} "
            "feedback lines successfully."
        )

    return feedback


# ==========================================================
# NODE 1: CURRICULUM GENERATION
# ==========================================================

def curriculum_node(state: EducationalWorkflowState):

    print("\n[WORKFLOW] Generating curriculum...")

    try:

        human_feedback = state.get(
            "revision_feedback", ""
        ).strip()

        objective_feedback = state.get(
            "objective_revision_feedback", ""
        ).strip()

        feedback_parts = []

        if human_feedback:
            feedback_parts.append(
                "HUMAN REVIEW FEEDBACK:\n" + human_feedback
            )

        if objective_feedback:
            feedback_parts.append(
                "OBJECTIVE VALIDATION FEEDBACK:\n"
                + objective_feedback
            )

        combined_feedback = "\n\n".join(feedback_parts)

        revision_count = state.get("revision_count", 0)

        if (
            human_feedback
            and state.get("revision_status") != "IN_PROGRESS"
        ):

            revision_count += 1

            print(
                f"\n[WORKFLOW] Starting human revision "
                f"{revision_count}/{MAX_REVISIONS}..."
            )

        if objective_feedback:

            print(
                "\n[WORKFLOW] Applying automatic "
                "objective correction feedback..."
            )

        log_agent_execution("CurriculumPlanningAgent")

        curriculum = curriculum_agent.generate_curriculum(
            topic=state["topic"],
            level=state["level"],
            duration=state["duration"],
            revision_feedback=combined_feedback,
        )

        if agent_failed(curriculum):
            raise RuntimeError(str(curriculum))

        return {
            "curriculum": curriculum,
            "revision_count": revision_count,
            "objective_revision_feedback": "",
            "revision_status": (
                "IN_PROGRESS"
                if human_feedback
                else state.get("revision_status", "NOT_REQUIRED")
            ),
            "current_stage": "CURRICULUM_GENERATED",
            "workflow_status": "RUNNING",
            "execution_logs": record_event(
                state,
                "AGENT",
                "CurriculumPlanningAgent",
                "SUCCESS",
                "Curriculum generated. "
                "Objective correction feedback applied: "
                f"{bool(objective_feedback)}.",
            ),
        }

    except Exception as error:

        message = f"Curriculum generation failed: {error}"
        log_error(message)

        return {
            "errors": add_error(state, message),
            "workflow_status": "FAILED",
            "current_stage": "CURRICULUM_FAILED",
            "execution_logs": record_event(
                state,
                "AGENT",
                "CurriculumPlanningAgent",
                "FAILED",
                str(error),
            ),
        }


# ==========================================================
# NODE 2: LEARNING OBJECTIVE VALIDATION
# ==========================================================

def objective_validation_node(state: EducationalWorkflowState):

    print("\n[WORKFLOW] Validating learning objectives...")

    try:

        objectives = extract_objectives(
            state.get("curriculum", "")
        )

        if not objectives:
            raise ValueError(
                "No learning objectives could be extracted "
                "from the curriculum."
            )

        print(
            f"[WORKFLOW] Extracted {len(objectives)} objectives."
        )

        log_tool_call("ObjectiveValidator")

        result = objective_validator.validate_objectives(
            objectives
        )

        is_valid = validation_passed(result)

        auto_revision_count = state.get(
            "objective_auto_revision_count", 0
        )

        if is_valid:

            print("[WORKFLOW] All learning objectives passed validation.")

            return {
                "objective_validation": result,
                "objective_revision_feedback": "",
                "current_stage": "OBJECTIVES_VALIDATED",
                "workflow_status": "RUNNING",
                "execution_logs": record_event(
                    state,
                    "TOOL",
                    "ObjectiveValidator",
                    "SUCCESS",
                    str(result),
                ),
            }

        print("\n[WORKFLOW] Objective validation identified issues.")

        print("\nWarnings:")
        for warning in result.get("warnings", []):
            print("-", warning)

        print("\nErrors:")
        for error in result.get("errors", []):
            print("-", error)

        if auto_revision_count < MAX_OBJECTIVE_AUTO_REVISIONS:

            auto_revision_count += 1

            feedback = build_objective_revision_feedback(result)

            print(
                "\n[WORKFLOW] Automatic objective correction "
                f"{auto_revision_count}/{MAX_OBJECTIVE_AUTO_REVISIONS} "
                "will be attempted."
            )

            return {
                "objective_validation": result,
                "objective_auto_revision_count": auto_revision_count,
                "objective_revision_feedback": feedback,
                "current_stage": "OBJECTIVE_REVISION_REQUIRED",
                "workflow_status": "OBJECTIVE_REVISION_REQUIRED",
                "execution_logs": record_event(
                    state,
                    "TOOL",
                    "ObjectiveValidator",
                    "REVISION_REQUIRED",
                    (
                        f"Objective validation failed. "
                        f"Automatic correction attempt "
                        f"{auto_revision_count}/"
                        f"{MAX_OBJECTIVE_AUTO_REVISIONS}."
                    ),
                ),
            }

        print(
            "\n[WORKFLOW] Maximum automatic objective "
            "correction attempts reached."
        )

        return {
            "objective_validation": result,
            "objective_revision_feedback": "",
            "current_stage": "OBJECTIVE_VALIDATION_FAILED",
            "workflow_status": "VALIDATION_FAILED",
            "execution_logs": record_event(
                state,
                "TOOL",
                "ObjectiveValidator",
                "FAILED",
                (
                    "Objective validation failed after "
                    f"{MAX_OBJECTIVE_AUTO_REVISIONS} "
                    "automatic correction attempts."
                ),
            ),
        }

    except Exception as error:

        message = f"Objective validation failed: {error}"
        log_error(message)

        return {
            "errors": add_error(state, message),
            "workflow_status": "FAILED",
            "current_stage": "OBJECTIVE_VALIDATION_FAILED",
            "execution_logs": record_event(
                state,
                "TOOL",
                "ObjectiveValidator",
                "FAILED",
                str(error),
            ),
        }


# ==========================================================
# NODE 3: EDUCATIONAL CONTENT GENERATION
# ==========================================================

def content_node(state: EducationalWorkflowState):

    print("\n[WORKFLOW] Generating educational content...")

    try:

        objectives = extract_objectives(
            state.get("curriculum", "")
        )

        if not objectives:
            raise ValueError(
                "Content generation stopped because no "
                "learning objectives were available."
            )

        log_agent_execution("ContentCreationAgent")

        content = content_agent.generate_content(
            topic=state["topic"],
            level=state["level"],
            learning_objectives=objectives,
            revision_feedback=state.get(
                "revision_feedback", ""
            ),
        )

        if agent_failed(content):
            raise RuntimeError(str(content))

        return {
            "content": content,
            "current_stage": "CONTENT_GENERATED",
            "workflow_status": "RUNNING",
            "execution_logs": record_event(
                state,
                "AGENT",
                "ContentCreationAgent",
                "SUCCESS",
                "Educational content generated successfully.",
            ),
        }

    except Exception as error:

        message = f"Content generation failed: {error}"
        log_error(message)

        return {
            "errors": add_error(state, message),
            "workflow_status": "FAILED",
            "current_stage": "CONTENT_GENERATION_FAILED",
            "execution_logs": record_event(
                state,
                "AGENT",
                "ContentCreationAgent",
                "FAILED",
                str(error),
            ),
        }


# ==========================================================
# NODE 4: CONTENT QUALITY VALIDATION
# ==========================================================

def content_validation_node(state: EducationalWorkflowState):

    print("\n[WORKFLOW] Checking content quality...")

    try:

        log_tool_call("ContentQualityChecker")

        result = content_checker.check_content(
            state.get("content", "")
        )

        is_valid = validation_passed(result)

        return {
            "content_validation": result,
            "current_stage": "CONTENT_VALIDATED",
            "workflow_status": (
                "RUNNING" if is_valid else "VALIDATION_FAILED"
            ),
            "execution_logs": record_event(
                state,
                "TOOL",
                "ContentQualityChecker",
                "SUCCESS" if is_valid else "FAILED",
                str(result),
            ),
        }

    except Exception as error:

        message = f"Content validation failed: {error}"
        log_error(message)

        return {
            "errors": add_error(state, message),
            "workflow_status": "FAILED",
            "current_stage": "CONTENT_VALIDATION_FAILED",
            "execution_logs": record_event(
                state,
                "TOOL",
                "ContentQualityChecker",
                "FAILED",
                str(error),
            ),
        }


# ==========================================================
# NODE 5: ASSESSMENT GENERATION
# ==========================================================

def assessment_node(state: EducationalWorkflowState):

    print("\n[WORKFLOW] Generating assessment...")

    try:

        log_agent_execution("AssessmentAgent")

        feedback_parts = []

        human_feedback = state.get("revision_feedback", "").strip()
        quiz_feedback = state.get("quiz_revision_feedback", "").strip()

        if human_feedback:
            feedback_parts.append(
                "HUMAN REVIEW FEEDBACK:\n" + human_feedback
            )

        if quiz_feedback:
            feedback_parts.append(
                "QUIZ VALIDATION FEEDBACK:\n" + quiz_feedback
            )
            print("[WORKFLOW] Applying automatic quiz correction feedback...")

        combined_feedback = "\n\n".join(feedback_parts)

        assessment = assessment_agent.generate_assessment(
            topic=state["topic"],
            level=state["level"],
            number_of_questions=state["number_of_questions"],
            revision_feedback=combined_feedback,
        )

        if agent_failed(assessment):
            raise RuntimeError(str(assessment))

        return {
            "assessment": assessment,
            "current_stage": "ASSESSMENT_GENERATED",
            "workflow_status": "RUNNING",
            "execution_logs": record_event(
                state,
                "AGENT",
                "AssessmentAgent",
                "SUCCESS",
                "Assessment generated successfully.",
            ),
        }

    except Exception as error:

        message = f"Assessment generation failed: {error}"
        log_error(message)

        return {
            "errors": add_error(state, message),
            "workflow_status": "FAILED",
            "current_stage": "ASSESSMENT_GENERATION_FAILED",
            "execution_logs": record_event(
                state,
                "AGENT",
                "AssessmentAgent",
                "FAILED",
                str(error),
            ),
        }


# ==========================================================
# NODE 6: QUIZ VALIDATION
# ==========================================================

def quiz_validation_node(state: EducationalWorkflowState):

    print("\n[WORKFLOW] Validating assessment questions...")

    try:

        assessment = state.get("assessment", "")
        questions = extract_quiz_questions(assessment)

        print(
            f"[WORKFLOW] Extracted {len(questions)} "
            "structured questions."
        )

        if not questions:

            sample = assessment[:1000].replace("\n", " ")

            raise ValueError(
                "No assessment questions could be extracted. "
                f"Assessment preview: {sample}"
            )

        log_tool_call("QuizValidator")

        result = quiz_validator.validate_quiz(
            questions,
            expected_count=state.get("number_of_questions"),
        )

        is_valid = validation_passed(result)

        auto_revision_count = state.get("quiz_auto_revision_count", 0)

        if is_valid:
            print("[WORKFLOW] All assessment questions passed validation.")

            return {
                "quiz_validation": result,
                "quiz_revision_feedback": "",
                "current_stage": "QUIZ_VALIDATED",
                "workflow_status": "RUNNING",
                "execution_logs": record_event(
                    state,
                    "TOOL",
                    "QuizValidator",
                    "SUCCESS",
                    str(result),
                ),
            }

        print("\n[WORKFLOW] Quiz validation identified issues.")

        if auto_revision_count < MAX_QUIZ_AUTO_REVISIONS:
            auto_revision_count += 1
            feedback = build_quiz_revision_feedback(result)

            print(
                "[WORKFLOW] Automatic quiz correction "
                f"{auto_revision_count}/{MAX_QUIZ_AUTO_REVISIONS} "
                "will be attempted."
            )

            return {
                "quiz_validation": result,
                "quiz_auto_revision_count": auto_revision_count,
                "quiz_revision_feedback": feedback,
                "current_stage": "QUIZ_REVISION_REQUIRED",
                "workflow_status": "QUIZ_REVISION_REQUIRED",
                "execution_logs": record_event(
                    state,
                    "TOOL",
                    "QuizValidator",
                    "REVISION_REQUIRED",
                    "Quiz validation failed. Automatic correction attempt "
                    f"{auto_revision_count}/{MAX_QUIZ_AUTO_REVISIONS}. "
                    f"Findings: {result}",
                ),
            }

        print("[WORKFLOW] Maximum automatic quiz correction attempts reached.")

        return {
            "quiz_validation": result,
            "quiz_revision_feedback": "",
            "current_stage": "QUIZ_VALIDATION_FAILED",
            "workflow_status": "VALIDATION_FAILED",
            "execution_logs": record_event(
                state,
                "TOOL",
                "QuizValidator",
                "FAILED",
                "Quiz validation failed after "
                f"{MAX_QUIZ_AUTO_REVISIONS} automatic correction attempts. "
                f"Findings: {result}",
            ),
        }

    except Exception as error:

        message = f"Quiz validation failed: {error}"
        log_error(message)

        return {
            "errors": add_error(state, message),
            "workflow_status": "FAILED",
            "current_stage": "QUIZ_VALIDATION_FAILED",
            "execution_logs": record_event(
                state,
                "TOOL",
                "QuizValidator",
                "FAILED",
                str(error),
            ),
        }


# ==========================================================
# NODE 7: CONTENT REVIEW
# ==========================================================

def review_node(state: EducationalWorkflowState):

    print(
        "\n[WORKFLOW] Reviewing generated educational material..."
    )

    try:

        log_agent_execution("ReviewAgent")

        combined_content = f"""
CURRICULUM:
{state.get("curriculum", "")}

EDUCATIONAL CONTENT:
{state.get("content", "")}

ASSESSMENT:
{state.get("assessment", "")}
"""

        review = review_agent.review_content(
            content=combined_content,
            content_type="Educational Learning Package",
            topic=state["topic"],
        )

        if agent_failed(review):
            raise RuntimeError(str(review))

        return {
            "review": review,
            "workflow_status": "AWAITING_APPROVAL",
            "current_stage": "AWAITING_HUMAN_APPROVAL",
            "approval_required": True,
            "human_approved": False,
            "approval_decision": "",
            "approval_feedback": "",
            "revision_feedback": "",
            "revision_status": (
                "AWAITING_APPROVAL"
                if state.get("revision_count", 0) > 0
                else "NOT_REQUIRED"
            ),
            "execution_logs": record_event(
                state,
                "AGENT",
                "ReviewAgent",
                "SUCCESS",
                "Review completed. Waiting for human approval.",
            ),
        }

    except Exception as error:

        message = f"Content review failed: {error}"
        log_error(message)

        return {
            "errors": add_error(state, message),
            "workflow_status": "FAILED",
            "current_stage": "REVIEW_FAILED",
            "execution_logs": record_event(
                state,
                "AGENT",
                "ReviewAgent",
                "FAILED",
                str(error),
            ),
        }


# ==========================================================
# NODE 8: HUMAN APPROVAL
# ==========================================================

def human_approval_node(state: EducationalWorkflowState):

    print("\n[WORKFLOW] Waiting for human approval...")

    approval_response = interrupt({
        "message": (
            "Please review the generated educational material."
        ),
        "topic": state.get("topic", ""),
        "review": state.get("review", ""),
        "approval_required": True,
        "revision_count": state.get("revision_count", 0),
        "max_revisions": state.get(
            "max_revisions", MAX_REVISIONS
        ),
    })

    if not isinstance(approval_response, dict):
        approval_response = {
            "decision": str(approval_response)
        }

    decision = str(
        approval_response.get("decision", "")
    ).strip().lower()

    feedback = str(
        approval_response.get("feedback", "")
    ).strip()

    if decision not in ("approve", "reject"):
        raise ValueError(
            "Invalid approval decision. Use approve or reject."
        )

    revision_count = state.get("revision_count", 0)
    max_revisions = state.get("max_revisions", MAX_REVISIONS)

    approved = decision == "approve"

    if approved:

        final_status = "APPROVED"
        final_stage = "APPROVAL_GRANTED"

        revision_status = (
            "COMPLETED"
            if revision_count > 0
            else "NOT_REQUIRED"
        )

        feedback = feedback or "Material approved by human reviewer."

    elif revision_count < max_revisions:

        final_status = "REVISION_REQUIRED"
        final_stage = "REVISION_REQUIRED"
        revision_status = "REVISION_REQUIRED"

        if not feedback:
            feedback = (
                "Please improve the educational material "
                "and address the review findings."
            )

        print(
            "\n[WORKFLOW] Human rejected the material. "
            "A revision cycle will begin."
        )

    else:

        final_status = "MAX_REVISIONS_REACHED"
        final_stage = "MAX_REVISIONS_REACHED"
        revision_status = "MAX_REVISIONS_REACHED"

        feedback = feedback or (
            "Maximum revision attempts reached without approval."
        )

        print(
            "\n[WORKFLOW] Maximum revision limit reached. "
            "Workflow will stop."
        )

    logs = record_event(
        state,
        "HUMAN_APPROVAL",
        "HumanApproval",
        final_status,
        feedback,
    )

    if approved or final_status == "MAX_REVISIONS_REACHED":
        log_workflow_complete()

    if final_status == "REVISION_REQUIRED":

        next_auto_revision_count = 0
        next_objective_feedback = ""
        next_quiz_auto_revision_count = 0
        next_quiz_revision_feedback = ""

        print(
            "\n[WORKFLOW] Automatic objective and quiz correction "
            "counters reset to 0 for the new human revision."
        )

    else:

        next_auto_revision_count = state.get(
            "objective_auto_revision_count", 0
        )

        next_objective_feedback = state.get(
            "objective_revision_feedback", ""
        )

        next_quiz_auto_revision_count = state.get(
            "quiz_auto_revision_count", 0
        )

        next_quiz_revision_feedback = state.get(
            "quiz_revision_feedback", ""
        )

    return {
        "workflow_status": final_status,
        "current_stage": final_stage,
        "approval_required": False,
        "human_approved": approved,
        "approval_decision": decision,
        "approval_feedback": feedback,
        "revision_feedback": (
            feedback
            if final_status == "REVISION_REQUIRED"
            else ""
        ),
        "revision_status": revision_status,

        "objective_auto_revision_count": next_auto_revision_count,
        "objective_revision_feedback": next_objective_feedback,
        "quiz_auto_revision_count": next_quiz_auto_revision_count,
        "quiz_revision_feedback": next_quiz_revision_feedback,

        "execution_logs": logs,
    }


# ==========================================================
# WORKFLOW ROUTING
# ==========================================================

def route_after_node(state: EducationalWorkflowState):

    status = state.get("workflow_status", "RUNNING")

    if status in ("FAILED", "VALIDATION_FAILED"):
        return END

    return "continue"


def route_after_quiz_validation(state: EducationalWorkflowState):
    """Retry assessment generation when quiz validation requests correction."""

    status = state.get("workflow_status", "RUNNING")

    if status == "QUIZ_REVISION_REQUIRED":
        return "retry"

    if status in ("FAILED", "VALIDATION_FAILED"):
        return END

    return "continue"


def route_after_objective_validation(
    state: EducationalWorkflowState,
):
    """Route invalid objectives back to curriculum generation."""

    status = state.get("workflow_status", "RUNNING")

    if status == "OBJECTIVE_REVISION_REQUIRED":
        return "retry"

    if status in ("FAILED", "VALIDATION_FAILED"):
        return END

    return "continue"


def route_after_approval(state: EducationalWorkflowState):

    status = state.get("workflow_status", "")

    if status == "REVISION_REQUIRED":
        return "revise"

    return END


# ==========================================================
# BUILD LANGGRAPH WORKFLOW
# ==========================================================

def build_workflow():

    workflow = StateGraph(EducationalWorkflowState)

    workflow.add_node("curriculum", curriculum_node)

    workflow.add_node(
        "objective_validation",
        objective_validation_node,
    )

    workflow.add_node("content", content_node)

    workflow.add_node(
        "content_validation",
        content_validation_node,
    )

    workflow.add_node("assessment", assessment_node)

    workflow.add_node(
        "quiz_validation",
        quiz_validation_node,
    )

    workflow.add_node("review", review_node)

    workflow.add_node(
        "human_approval",
        human_approval_node,
    )

    workflow.add_edge(START, "curriculum")

    workflow.add_conditional_edges(
        "curriculum",
        route_after_node,
        {
            "continue": "objective_validation",
            END: END,
        },
    )

    workflow.add_conditional_edges(
        "objective_validation",
        route_after_objective_validation,
        {
            "continue": "content",
            "retry": "curriculum",
            END: END,
        },
    )

    workflow.add_conditional_edges(
        "content",
        route_after_node,
        {
            "continue": "content_validation",
            END: END,
        },
    )

    workflow.add_conditional_edges(
        "content_validation",
        route_after_node,
        {
            "continue": "assessment",
            END: END,
        },
    )

    workflow.add_conditional_edges(
        "assessment",
        route_after_node,
        {
            "continue": "quiz_validation",
            END: END,
        },
    )

    workflow.add_conditional_edges(
        "quiz_validation",
        route_after_quiz_validation,
        {
            "continue": "review",
            "retry": "assessment",
            END: END,
        },
    )

    workflow.add_conditional_edges(
        "review",
        route_after_node,
        {
            "continue": "human_approval",
            END: END,
        },
    )

    workflow.add_conditional_edges(
        "human_approval",
        route_after_approval,
        {
            "revise": "curriculum",
            END: END,
        },
    )

    return workflow.compile(checkpointer=memory)


educational_workflow = build_workflow()


# ==========================================================
# START WORKFLOW
# ==========================================================

def start_educational_workflow(
    topic: str,
    level: str,
    duration: str,
    number_of_questions: int = 10,
    thread_id: str = None,
):

    if not topic or not topic.strip():
        raise ValueError("Topic cannot be empty.")

    if not level or not level.strip():
        raise ValueError("Learning level cannot be empty.")

    if not duration or not duration.strip():
        raise ValueError("Duration cannot be empty.")

    if (
        not isinstance(number_of_questions, int)
        or isinstance(number_of_questions, bool)
        or not 1 <= number_of_questions <= 30
    ):
        raise ValueError(
            "Number of questions must be between 1 and 30."
        )

    if thread_id is None:
        thread_id = str(uuid.uuid4())

    initial_state = {
        "topic": topic.strip(),
        "level": level.strip(),
        "duration": duration.strip(),
        "number_of_questions": number_of_questions,

        "curriculum": "",
        "content": "",
        "assessment": "",
        "review": "",

        "objective_validation": {},
        "content_validation": {},
        "quiz_validation": {},

        "workflow_status": "RUNNING",
        "current_stage": "STARTED",
        "execution_logs": [],

        "errors": [],

        "approval_required": False,
        "human_approved": False,
        "approval_decision": "",
        "approval_feedback": "",

        "revision_count": 0,
        "max_revisions": MAX_REVISIONS,
        "revision_feedback": "",
        "revision_status": "NOT_REQUIRED",

        "objective_auto_revision_count": 0,
        "objective_revision_feedback": "",

        "quiz_auto_revision_count": 0,
        "quiz_revision_feedback": "",
    }

    config = {
        "configurable": {
            "thread_id": thread_id
        }
    }

    log_workflow_start()

    try:

        final_state = educational_workflow.invoke(
            initial_state,
            config=config,
        )

        return {
            "final_state": final_state,
            "thread_id": thread_id,
        }

    except Exception as error:

        log_error(f"Workflow execution error: {error}")
        raise


# ==========================================================
# COMPLETE HUMAN APPROVAL
# ==========================================================

def complete_human_approval(
    thread_id: str,
    decision: str,
    feedback: str = "",
):

    if not isinstance(decision, str):
        raise ValueError("Decision must be a string.")

    decision = decision.strip().lower()

    if decision not in ("approve", "reject"):
        raise ValueError(
            "Decision must be either approve or reject."
        )

    if not thread_id:
        raise ValueError("Thread ID is required.")

    if not isinstance(feedback, str):
        raise ValueError("Feedback must be a string.")

    config = {
        "configurable": {
            "thread_id": thread_id
        }
    }

    approval_response = {
        "decision": decision,
        "feedback": feedback.strip(),
    }

    final_state = educational_workflow.invoke(
        Command(resume=approval_response),
        config=config,
    )

    return {
        "final_state": final_state,
        "thread_id": thread_id,
    }


# ==========================================================
# BACKWARD-COMPATIBLE WORKFLOW FUNCTION
# ==========================================================

def run_educational_workflow(
    topic: str,
    level: str,
    duration: str,
    number_of_questions: int = 10,
):

    return start_educational_workflow(
        topic=topic,
        level=level,
        duration=duration,
        number_of_questions=number_of_questions,
    )


# ==========================================================
# COMMAND-LINE INTERFACE
# ==========================================================

if __name__ == "__main__":

    print("\n==========================================")
    print(" AI-POWERED EDUCATIONAL CONTENT DEVELOPMENT")
    print("==========================================")

    topic = input("\nEnter topic: ").strip()
    level = input("Enter learning level: ").strip()
    duration = input("Enter lesson duration: ").strip()

    try:

        number_of_questions = int(
            input("Enter number of questions (1-30): ")
        )

        result = start_educational_workflow(
            topic=topic,
            level=level,
            duration=duration,
            number_of_questions=number_of_questions,
        )

        state = result["final_state"]
        thread_id = result["thread_id"]

        while True:

            print("\n========== WORKFLOW RESULTS ==========")

            print(
                "Workflow Status:",
                state.get("workflow_status"),
            )

            print(
                "Current Stage:",
                state.get("current_stage"),
            )

            print(
                "Human Revision Count:",
                state.get("revision_count", 0),
                "/",
                state.get("max_revisions", MAX_REVISIONS),
            )

            print(
                "Automatic Objective Corrections:",
                state.get("objective_auto_revision_count", 0),
                "/",
                MAX_OBJECTIVE_AUTO_REVISIONS,
            )

            print(
                "Automatic Quiz Corrections:",
                state.get("quiz_auto_revision_count", 0),
                "/",
                MAX_QUIZ_AUTO_REVISIONS,
            )

            print("\n========== VALIDATION RESULTS ==========")

            print("\nObjective Validation:")
            print(state.get("objective_validation", {}))

            print("\nContent Validation:")
            print(state.get("content_validation", {}))

            print("\nQuiz Validation:")
            print(state.get("quiz_validation", {}))

            if state.get("workflow_status") != "AWAITING_APPROVAL":

                print("\n========== WORKFLOW FINISHED ==========")

                print(
                    "Final Status:",
                    state.get("workflow_status"),
                )

                print(
                    "Revision Status:",
                    state.get("revision_status"),
                )

                print("Errors:", state.get("errors", []))

                break

            print("\n========== HUMAN APPROVAL ==========")

            print(
                "Review:\n",
                state.get("review", ""),
            )

            while True:

                decision = input(
                    "\nApprove or reject? "
                ).strip().lower()

                if decision in ("approve", "reject"):
                    break

                print("Please enter approve or reject.")

            feedback = ""

            if decision == "reject":
                feedback = read_multiline_feedback()

            approval_result = complete_human_approval(
                thread_id=thread_id,
                decision=decision,
                feedback=feedback,
            )

            state = approval_result["final_state"]

            print(
                "\nApproval Decision:",
                state.get("approval_decision"),
            )

            print(
                "Approval Feedback:",
                state.get("approval_feedback"),
            )

            print(
                "Human Revision Count:",
                state.get("revision_count", 0),
            )

    except Exception as error:

        print("\nWorkflow execution failed:", error)
