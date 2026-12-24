
from src.workflow.graph import extract_quiz_questions
from src.tools.quiz_validator import QuizValidator


assessment = """
SECTION A: MULTIPLE-CHOICE QUESTIONS

What is the primary component of concrete that provides strength and durability?
A) Cement
B) Water
C) Aggregate
D) Admixture
Correct answer: A
Explanation: Cement binds the aggregate particles.

Which test measures fresh concrete workability?
A) Slump test
B) Compression test
C) Tensile test
D) Impact test
Correct answer: A
Explanation: The slump test measures workability.

SECTION B: SHORT-ANSWER QUESTIONS

Describe the difference between a concrete mix design and a concrete recipe. (10 points)
Model answer: A concrete mix design specifies the proportions of materials.

What is the purpose of curing concrete? (10 points)
Model answer: Curing maintains suitable moisture and temperature for hydration.
"""


# Extract structured questions
questions = extract_quiz_questions(assessment)

print("\n========== PARSER TEST ==========")

print("Total extracted:", len(questions))

for question in questions:
    print(question)


# ----------------------------------------------------------
# TEST 1: QUESTION COUNT
# ----------------------------------------------------------

assert len(questions) == 4, (
    f"Expected 4 questions, but extracted {len(questions)}."
)


# ----------------------------------------------------------
# TEST 2: MCQ OPTION BOUNDARIES
# ----------------------------------------------------------

assert questions[0]["options"]["D"] == "Admixture", (
    "First MCQ option D was extracted incorrectly."
)

assert questions[1]["options"]["D"] == "Impact test", (
    "Second MCQ option D was extracted incorrectly."
)


# ----------------------------------------------------------
# TEST 3: CORRECT ANSWER EXTRACTION
# ----------------------------------------------------------

assert questions[0]["correct_answer"] == "A"
assert questions[1]["correct_answer"] == "A"


# ----------------------------------------------------------
# TEST 4: SHORT-ANSWER MODEL ANSWERS
# ----------------------------------------------------------

assert questions[2]["model_answer"] == (
    "A concrete mix design specifies the proportions of materials."
)

assert questions[3]["model_answer"] == (
    "Curing maintains suitable moisture and temperature for hydration."
)


# ----------------------------------------------------------
# TEST 5: QUIZ VALIDATOR
# ----------------------------------------------------------

validator = QuizValidator()

result = validator.validate_quiz(questions)

print("\n========== VALIDATION RESULTS ==========")

print("Total:", result["total_questions"])
print("Passed:", result["passed"])
print("Failed:", result["failed"])
print("Valid:", result["valid"])
print("Errors:", result["errors"])


assert result["valid"] is True, (
    "Quiz validation did not pass."
)

assert result["passed"] == 4
assert result["failed"] == 0


print("\n========== ALL TESTS PASSED ==========")

print("PASS: Four questions extracted.")
print("PASS: MCQ option boundaries are correct.")
print("PASS: Correct answers extracted.")
print("PASS: Short-answer model answers extracted.")
print("PASS: Quiz validator passed all questions.")
