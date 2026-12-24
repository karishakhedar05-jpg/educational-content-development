
import streamlit as st

from src.workflow.graph import (
    start_educational_workflow,
    complete_human_approval
)


# =====================================================
# PAGE CONFIGURATION
# =====================================================

st.set_page_config(
    page_title="AI Educational Content Development",
    page_icon="📚",
    layout="wide"
)


# =====================================================
# SESSION STATE INITIALIZATION
# =====================================================

DEFAULT_SESSION_VALUES = {
    "workflow_result": None,
    "thread_id": None,
    "error_message": None,
    "workflow_started": False
}

for key, value in DEFAULT_SESSION_VALUES.items():
    if key not in st.session_state:
        st.session_state[key] = value


# =====================================================
# HELPER FUNCTIONS
# =====================================================

def display_validation(title, validation):
    """Display validation results."""

    st.subheader(title)

    if not isinstance(validation, dict) or not validation:
        st.info("No validation information available.")
        return

    if validation.get("valid", False):
        st.success("Validation Passed")
    else:
        st.error("Validation Failed")

    col1, col2 = st.columns(2)

    with col1:
        if "total_objectives" in validation:
            st.metric(
                "Total Objectives",
                validation["total_objectives"]
            )

        elif "word_count" in validation:
            st.metric(
                "Word Count",
                validation["word_count"]
            )

        elif "total_questions" in validation:
            st.metric(
                "Total Questions",
                validation["total_questions"]
            )

    with col2:
        if "passed" in validation:
            st.metric(
                "Passed",
                validation["passed"]
            )

        elif "sections_found" in validation:
            st.metric(
                "Sections Found",
                validation["sections_found"]
            )

    if validation.get("errors"):
        st.error("Validation Errors")
        for error in validation["errors"]:
            st.write(f"- {error}")

    if validation.get("warnings"):
        st.warning("Validation Warnings")
        for warning in validation["warnings"]:
            st.write(f"- {warning}")

    with st.expander("View Detailed Validation Report"):
        st.json(validation)


def display_workflow_content(state):
    """Display generated educational materials."""

    st.header("📚 Generated Educational Materials")

    with st.expander("📘 Curriculum Plan", expanded=True):
        st.markdown(
            state.get("curriculum") or "Not available."
        )

    with st.expander("📖 Educational Content", expanded=True):
        st.markdown(
            state.get("content") or "Not available."
        )

    with st.expander("📝 Assessment and Quiz", expanded=True):
        st.markdown(
            state.get("assessment") or "Not available."
        )

    with st.expander("🔍 Review Feedback", expanded=True):
        st.markdown(
            state.get("review") or "Not available."
        )


def display_execution_logs(state):
    """Display agent and tool execution logs."""

    st.header("⚙️ Workflow Execution Logs")

    logs = state.get("execution_logs", [])

    if logs:
        st.dataframe(
            logs,
            use_container_width=True,
            hide_index=True
        )

        successful = sum(
            1 for event in logs
            if event.get("status") == "SUCCESS"
        )

        st.caption(
            f"Total execution events: {len(logs)} | "
            f"Successful events: {successful}"
        )

    else:
        st.info("No execution logs available.")


def display_final_decision(state):
    """Display final human approval decision."""

    st.header("👤 Final Human Approval Decision")

    if state.get("human_approved"):

        st.success(
            "The educational material has been approved "
            "by the human reviewer."
        )

    else:

        st.error(
            "The educational material has been rejected "
            "by the human reviewer."
        )

    st.write(
        "**Approval Decision:**",
        state.get("approval_decision", "Not available")
    )

    st.write(
        "**Approval Feedback:**",
        state.get("approval_feedback") or "No feedback provided."
    )


# =====================================================
# APPLICATION HEADER
# =====================================================

st.title(
    "📚 AI-Powered Educational Content Development System"
)

st.write(
    "An agentic AI system that coordinates specialised AI agents "
    "to develop curriculum plans, educational content and assessments."
)

st.caption(
    "Powered by LangGraph, specialised AI agents and Ollama."
)

st.divider()


# =====================================================
# SIDEBAR - LESSON CONFIGURATION
# =====================================================

st.sidebar.title("⚙️ Lesson Configuration")

st.sidebar.write(
    "Configure your educational material below."
)

with st.sidebar.form("lesson_configuration"):

    topic = st.text_input(
        "Educational Topic",
        value="Concrete Technology",
        placeholder="Enter a topic"
    )

    level = st.selectbox(
        "Education Level",
        [
            "Beginner",
            "Intermediate",
            "Advanced",
            "Undergraduate"
        ],
        index=3
    )

    duration = st.selectbox(
        "Lesson Duration",
        [
            "30 minutes",
            "45 minutes",
            "60 minutes",
            "90 minutes",
            "120 minutes"
        ],
        index=2
    )

    number_of_questions = st.number_input(
        "Number of Assessment Questions",
        min_value=1,
        max_value=30,
        value=10,
        step=1
    )

    generate_button = st.form_submit_button(
        "🚀 Generate Educational Material",
        type="primary",
        use_container_width=True
    )


st.sidebar.divider()

st.sidebar.info(
    "The generated educational materials will be reviewed "
    "by a human before the workflow is finalised."
)


# =====================================================
# START EDUCATIONAL WORKFLOW
# =====================================================

if generate_button:

    if not topic.strip():

        st.session_state.error_message = (
            "Please enter an educational topic."
        )

    else:

        st.session_state.workflow_result = None
        st.session_state.thread_id = None
        st.session_state.error_message = None
        st.session_state.workflow_started = False

        try:

            with st.spinner(
                "🤖 AI agents are generating educational materials. "
                "This may take a few minutes..."
            ):

                result = start_educational_workflow(
                    topic=topic.strip(),
                    level=level,
                    duration=duration,
                    number_of_questions=int(number_of_questions)
                )

            final_state = result.get("final_state")

            if not isinstance(final_state, dict):
                raise RuntimeError(
                    "Workflow did not return a valid final state."
                )

            st.session_state.workflow_result = final_state
            st.session_state.thread_id = result.get("thread_id")
            st.session_state.workflow_started = True

            if not st.session_state.thread_id:
                raise RuntimeError(
                    "Workflow thread ID was not returned."
                )

        except Exception as error:

            st.session_state.error_message = str(error)


# =====================================================
# DISPLAY ERRORS
# =====================================================

if st.session_state.error_message:

    st.error("Workflow Execution Error")

    st.code(st.session_state.error_message)


# =====================================================
# DISPLAY WORKFLOW RESULTS
# =====================================================

if st.session_state.workflow_result:

    state = st.session_state.workflow_result

    st.divider()

    # ---------------------------------------------
    # WORKFLOW STATUS
    # ---------------------------------------------

    st.header("📊 Workflow Status")

    status = state.get("workflow_status", "UNKNOWN")

    if status == "AWAITING_APPROVAL":

        st.warning(
            "⏳ Educational material is awaiting human approval."
        )

    elif status == "APPROVED":

        st.success(
            "✅ Educational material has been approved."
        )

    elif status == "REJECTED":

        st.error(
            "❌ Educational material has been rejected."
        )

    elif status in ["FAILED", "VALIDATION_FAILED"]:

        st.error(
            f"Workflow encountered an issue: {status}"
        )

    else:

        st.info(f"Workflow Status: {status}")

    col1, col2 = st.columns(2)

    with col1:
        st.metric(
            "Workflow Status",
            status
        )

    with col2:
        st.metric(
            "Current Stage",
            state.get("current_stage", "Unknown")
        )

    st.divider()

    # ---------------------------------------------
    # GENERATED EDUCATIONAL MATERIALS
    # ---------------------------------------------

    display_workflow_content(state)

    st.divider()

    # ---------------------------------------------
    # QUALITY VALIDATION RESULTS
    # ---------------------------------------------

    st.header("✅ Quality Validation Results")

    col1, col2, col3 = st.columns(3)

    with col1:
        display_validation(
            "Learning Objectives",
            state.get("objective_validation", {})
        )

    with col2:
        display_validation(
            "Content Quality",
            state.get("content_validation", {})
        )

    with col3:
        display_validation(
            "Quiz Quality",
            state.get("quiz_validation", {})
        )

    st.divider()

    # ---------------------------------------------
    # EXECUTION LOGS
    # ---------------------------------------------

    display_execution_logs(state)

    st.divider()

    # =================================================
    # HUMAN APPROVAL SECTION
    # =================================================

    if status == "AWAITING_APPROVAL":

        st.header("👤 Human Approval Required")

        st.write(
            "Please review the curriculum, educational content, "
            "assessment and review feedback before making a decision."
        )

        feedback = st.text_area(
            "Approval / Rejection Feedback (Optional)",
            placeholder="Enter your comments or suggestions here..."
        )

        col1, col2 = st.columns(2)

        # ---------------------------------------------
        # APPROVE CONTENT
        # ---------------------------------------------

        with col1:

            if st.button(
                "✅ Approve Content",
                type="primary",
                use_container_width=True
            ):

                try:

                    with st.spinner(
                        "Processing human approval..."
                    ):

                        result = complete_human_approval(
                            thread_id=st.session_state.thread_id,
                            decision="approve",
                            feedback=feedback
                        )

                    updated_state = result.get("final_state")

                    if not isinstance(updated_state, dict):
                        raise RuntimeError(
                            "Approval did not return a valid workflow state."
                        )

                    st.session_state.workflow_result = updated_state

                    st.rerun()

                except Exception as error:

                    st.error(
                        f"Approval failed: {str(error)}"
                    )

        # ---------------------------------------------
        # REJECT CONTENT
        # ---------------------------------------------

        with col2:

            if st.button(
                "❌ Reject Content",
                use_container_width=True
            ):

                try:

                    with st.spinner(
                        "Processing human rejection..."
                    ):

                        result = complete_human_approval(
                            thread_id=st.session_state.thread_id,
                            decision="reject",
                            feedback=feedback
                        )

                    updated_state = result.get("final_state")

                    if not isinstance(updated_state, dict):
                        raise RuntimeError(
                            "Rejection did not return a valid workflow state."
                        )

                    st.session_state.workflow_result = updated_state

                    st.rerun()

                except Exception as error:

                    st.error(
                        f"Rejection failed: {str(error)}"
                    )

    # =================================================
    # FINAL DECISION
    # =================================================

    elif status in ["APPROVED", "REJECTED"]:

        display_final_decision(state)


# =====================================================
# INITIAL PAGE MESSAGE
# =====================================================

else:

    if not st.session_state.error_message:

        st.info(
            "👈 Configure your lesson in the sidebar and click "
            "'Generate Educational Material' to begin."
        )

        st.markdown(
            """
            ### System Capabilities

            - 📘 Automated curriculum planning
            - 📖 AI-powered educational content generation
            - 📝 Automated assessment and quiz creation
            - ✅ Learning objective validation
            - 🔍 Educational content quality checking
            - 🤖 Multi-agent workflow orchestration
            - 👤 Human approval and rejection
            - 📊 Workflow execution tracking
            """
        )
