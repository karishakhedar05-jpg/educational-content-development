
import pytest

from src.tools.objective_validator import ObjectiveValidator
from src.tools.content_checker import ContentQualityChecker
from src.tools.quiz_validator import QuizValidator


# ============================================================
# TEST DATA
# ============================================================

def get_complete_content():
    """Return sample educational content with all required sections."""

    return """
    Introduction

    Concrete is an important construction material used in civil
    engineering projects. It is produced by combining cement,
    water, fine aggregate and coarse aggregate. Concrete is widely
    used because it can be moulded into different shapes.

    Key Concepts

    Cement hydration is a chemical reaction between cement and water.
    The water cement ratio influences concrete strength and durability.
    Aggregates provide bulk and influence the properties of concrete.
    Proper mixing and compaction help improve concrete quality.
    Curing maintains suitable moisture and temperature conditions.

    Examples

    Concrete is used in residential buildings, bridges, roads and dams.
    Reinforced concrete combines concrete with steel reinforcement.
    Slump testing is commonly used to assess fresh concrete workability.
    Compressive strength testing evaluates hardened concrete strength.

    Summary

    Concrete is essential in modern construction.
    Its quality depends on materials, mix proportions, mixing,
    placing, compaction and curing.
    Engineers select suitable materials and proportions to achieve
    the required strength, durability and performance.
    """


def get_valid_mcq():
    return {
        "type": "mcq",
        "question": "Which test measures fresh concrete workability?",
        "options": {
            "A": "Slump test",
            "B": "Compression test",
            "C": "Tensile test",
            "D": "Impact test"
        },
        "correct_answer": "A"
    }


def get_valid_short_answer():
    return {
        "type": "short_answer",
        "question": "Explain cement hydration.",
        "model_answer": (
            "Hydration is the chemical reaction between cement "
            "compounds and water."
        )
    }


# ============================================================
# OBJECTIVE VALIDATOR TESTS
# ============================================================

def test_01_valid_learning_objectives():
    validator = ObjectiveValidator()

    objectives = [
        "Explain the properties of fresh concrete.",
        "Identify the main components of concrete.",
        "Calculate the water cement ratio of a concrete mix."
    ]

    result = validator.validate_objectives(objectives)

    assert result["valid"] is True
    assert result["passed"] == 3
    assert result["failed"] == 0


def test_02_vague_learning_objective():
    validator = ObjectiveValidator()

    result = validator.validate_objectives([
        "Understand the properties of concrete materials."
    ])

    assert result["valid"] is False
    assert result["failed"] == 1
    assert len(result["warnings"]) > 0


def test_03_empty_objective_list():
    validator = ObjectiveValidator()

    result = validator.validate_objectives([])

    assert result["valid"] is False
    assert result["total_objectives"] == 0
    assert "No learning objectives provided." in result["errors"]


def test_04_invalid_objective_input():
    validator = ObjectiveValidator()

    result = validator.validate_objectives("Explain concrete.")

    assert result["valid"] is False
    assert "Objectives must be provided as a list." in result["errors"]


def test_05_mixed_valid_and_invalid_objectives():
    validator = ObjectiveValidator()

    objectives = [
        "Explain the properties of fresh concrete.",
        "",
        "Understand the process of cement hydration."
    ]

    result = validator.validate_objectives(objectives)

    assert result["valid"] is False
    assert result["total_objectives"] == 3
    assert result["passed"] == 1
    assert result["failed"] == 2


# ============================================================
# CONTENT QUALITY CHECKER TESTS
# ============================================================

def test_06_complete_educational_content():
    checker = ContentQualityChecker()

    result = checker.check_content(get_complete_content())

    assert result["valid"] is True
    assert result["sections_found"] == 4
    assert result["sections_missing"] == []
    assert result["word_count"] >= 100


def test_07_empty_content():
    checker = ContentQualityChecker()

    result = checker.check_content("")

    assert result["valid"] is False
    assert result["word_count"] == 0
    assert result["sections_found"] == 0
    assert "Content is empty or invalid." in result["errors"]


def test_08_missing_required_content_section():
    checker = ContentQualityChecker()

    content = """
    Introduction

    Concrete is a construction material made from cement and aggregates.
    It is used in buildings, roads and bridges.

    Key Concepts

    Concrete strength depends on material quality and mix proportions.
    Curing supports cement hydration and improves concrete performance.

    Summary

    Proper concrete production requires suitable materials and curing.
    """

    result = checker.check_content(content)

    assert result["valid"] is False
    assert result["sections_found"] == 3
    assert "examples" in result["sections_missing"]
    assert len(result["errors"]) > 0


def test_09_short_but_structurally_complete_content():
    checker = ContentQualityChecker()

    content = """
    Introduction
    Concrete is widely used in construction.

    Key Concepts
    Cement and water react during hydration.

    Examples
    Concrete is used in bridges and buildings.

    Summary
    Proper curing improves concrete performance.
    """

    result = checker.check_content(content)

    assert result["valid"] is True
    assert result["sections_found"] == 4
    assert result["word_count"] < 100
    assert len(result["warnings"]) > 0


# ============================================================
# QUIZ VALIDATOR TESTS
# ============================================================

def test_10_valid_mcq_question():
    validator = QuizValidator()

    result = validator.validate_quiz([get_valid_mcq()])

    assert result["valid"] is True
    assert result["passed"] == 1
    assert result["failed"] == 0


def test_11_valid_short_answer_question():
    validator = QuizValidator()

    result = validator.validate_quiz([get_valid_short_answer()])

    assert result["valid"] is True
    assert result["passed"] == 1
    assert result["failed"] == 0


def test_12_empty_quiz():
    validator = QuizValidator()

    result = validator.validate_quiz([])

    assert result["valid"] is False
    assert result["total_questions"] == 0
    assert len(result["errors"]) > 0


def test_13_mcq_with_missing_options():
    validator = QuizValidator()

    question = get_valid_mcq()
    question["options"] = {
        "A": "Slump test",
        "B": "Compression test"
    }

    result = validator.validate_quiz([question])

    assert result["valid"] is False
    assert result["failed"] == 1
    assert any(
        "exactly four options" in error
        for error in result["errors"]
    )


def test_14_short_answer_without_model_answer():
    validator = QuizValidator()

    question = get_valid_short_answer()
    question["model_answer"] = ""

    result = validator.validate_quiz([question])

    assert result["valid"] is False
    assert result["failed"] == 1
    assert any(
        "no model answer" in error
        for error in result["errors"]
    )


def test_15_duplicate_quiz_questions():
    validator = QuizValidator()

    question_1 = get_valid_mcq()
    question_2 = get_valid_mcq()

    result = validator.validate_quiz([
        question_1,
        question_2
    ])

    assert result["valid"] is False
    assert result["total_questions"] == 2
    assert result["passed"] == 1
    assert result["failed"] == 1
    assert any(
        "Duplicate question detected." in error
        for error in result["errors"]
    )


# ============================================================
# EXPECTED QUESTION COUNT TESTS
# ============================================================

def test_16_quiz_with_correct_expected_question_count():
    validator = QuizValidator()

    questions = [
        get_valid_mcq(),
        get_valid_short_answer()
    ]

    result = validator.validate_quiz(
        questions,
        expected_count=2
    )

    assert result["valid"] is True
    assert result["total_questions"] == 2
    assert result["expected_count"] == 2
    assert result["count_matches"] is True
    assert result["passed"] == 2
    assert result["failed"] == 0


def test_17_quiz_with_fewer_questions_than_expected():
    validator = QuizValidator()

    questions = [
        get_valid_mcq()
    ]

    result = validator.validate_quiz(
        questions,
        expected_count=2
    )

    assert result["valid"] is False
    assert result["total_questions"] == 1
    assert result["expected_count"] == 2
    assert result["count_matches"] is False
    assert any(
        "Expected 2 questions, but extracted 1." in error
        for error in result["errors"]
    )


def test_18_quiz_with_more_questions_than_expected():
    validator = QuizValidator()

    questions = [
        get_valid_mcq(),
        get_valid_short_answer()
    ]

    result = validator.validate_quiz(
        questions,
        expected_count=1
    )

    assert result["valid"] is False
    assert result["total_questions"] == 2
    assert result["expected_count"] == 1
    assert result["count_matches"] is False
    assert any(
        "Expected 1 questions, but extracted 2." in error
        for error in result["errors"]
    )


def test_19_invalid_expected_question_count():
    validator = QuizValidator()

    questions = [
        get_valid_mcq()
    ]

    result = validator.validate_quiz(
        questions,
        expected_count=0
    )

    assert result["valid"] is False
    assert len(result["errors"]) > 0


# ============================================================
# END OF TEST SUITE
# TOTAL TESTS: 19
# ============================================================
