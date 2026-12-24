
import logging
import os

# ==========================================
# LOGGER CONFIGURATION
# ==========================================

LOG_DIR = "logs"
os.makedirs(LOG_DIR, exist_ok=True)

LOG_FILE = os.path.join(LOG_DIR, "workflow.log")


# ==========================================
# CREATE LOGGER
# ==========================================

logger = logging.getLogger("EducationalWorkflow")

logger.setLevel(logging.INFO)

# Prevent duplicate handlers
if not logger.handlers:

    # File handler
    file_handler = logging.FileHandler(
        LOG_FILE,
        encoding="utf-8"
    )

    # Console handler
    console_handler = logging.StreamHandler()

    # Log format
    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(message)s"
    )

    file_handler.setFormatter(formatter)
    console_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)


# ==========================================
# LOGGING FUNCTIONS
# ==========================================

def log_agent_execution(agent_name):
    logger.info(f"Agent executed: {agent_name}")


def log_tool_call(tool_name):
    logger.info(f"Tool called: {tool_name}")


def log_state_transition(previous_state, next_state):
    logger.info(
        f"State transition: {previous_state} -> {next_state}"
    )


def log_error(error_message):
    logger.error(f"Workflow error: {error_message}")


def log_workflow_start():
    logger.info("Educational workflow started")


def log_workflow_complete():
    logger.info("Educational workflow completed")
