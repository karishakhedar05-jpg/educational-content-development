
class QuizValidator:
    """
    Validates multiple-choice and short-answer questions
    and checks the requested total question count.
    """

    def validate_quiz(self, questions, expected_count=None):

        errors = []
        warnings = []
        details = []

        # Validate expected question count
        if expected_count is not None:
            if type(expected_count) is not int or expected_count <= 0:
                return {
                    "valid": False,
                    "total_questions": (
                        len(questions) if isinstance(questions, list) else 0
                    ),
                    "expected_count": expected_count,
                    "count_matches": False,
                    "passed": 0,
                    "failed": 0,
                    "errors": [
                        "Expected question count must be a positive integer."
                    ],
                    "warnings": [],
                    "details": []
                }

        if not isinstance(questions, list):
            return {
                "valid": False,
                "total_questions": 0,
                "expected_count": expected_count,
                "count_matches": False if expected_count is not None else None,
                "passed": 0,
                "failed": 0,
                "errors": [
                    "Questions must be provided as a list."
                ],
                "warnings": [],
                "details": []
            }

        total_questions = len(questions)

        count_matches = (
            total_questions == expected_count
            if expected_count is not None
            else None
        )

        if not questions:
            errors.append(
                "Questions must be provided as a non-empty list."
            )

        if expected_count is not None and not count_matches:
            errors.append(
                f"Expected {expected_count} questions, "
                f"but extracted {total_questions}."
            )

        seen_questions = set()
        passed = 0
        failed = 0

        for index, question in enumerate(questions, start=1):

            question_errors = []
            question_warnings = []

            if not isinstance(question, dict):
                question_errors.append(
                    "Question must be provided as a dictionary."
                )

            else:
                question_text = question.get("question", "")
                question_type = question.get("type", "")

                if (
                    not isinstance(question_text, str)
                    or not question_text.strip()
                ):
                    question_errors.append(
                        "Question text is empty."
                    )

                else:
                    normalized = question_text.strip().lower()

                    if normalized in seen_questions:
                        question_errors.append(
                            "Duplicate question detected."
                        )

                    seen_questions.add(normalized)

                if question_type == "mcq":

                    options = question.get("options", {})
                    answer = question.get("correct_answer", "")

                    if (
                        not isinstance(options, dict)
                        or len(options) != 4
                    ):
                        question_errors.append(
                            "MCQ must contain exactly four options."
                        )

                    elif any(
                        not isinstance(value, str) or not value.strip()
                        for value in options.values()
                    ):
                        question_errors.append(
                            "All MCQ options must contain text."
                        )

                    if (
                        not isinstance(options, dict)
                        or answer not in options
                    ):
                        question_errors.append(
                            "Correct answer must match an option key."
                        )

                elif question_type == "short_answer":

                    answer = question.get("model_answer", "")

                    if (
                        not isinstance(answer, str)
                        or not answer.strip()
                    ):
                        question_errors.append(
                            "Short-answer question has no model answer."
                        )

                else:
                    question_errors.append(
                        "Unsupported question type."
                    )

            if question_errors:
                failed += 1

                errors.extend(
                    [
                        f"Question {index}: {error}"
                        for error in question_errors
                    ]
                )

            else:
                passed += 1

            warnings.extend(
                [
                    f"Question {index}: {warning}"
                    for warning in question_warnings
                ]
            )

            details.append({
                "question_number": index,
                "valid": len(question_errors) == 0,
                "errors": question_errors,
                "warnings": question_warnings
            })

        return {
            "valid": (
                failed == 0
                and total_questions > 0
                and count_matches is not False
            ),
            "total_questions": total_questions,
            "expected_count": expected_count,
            "count_matches": count_matches,
            "passed": passed,
            "failed": failed,
            "errors": errors,
            "warnings": warnings,
            "details": details
        }


if __name__ == "__main__":

    validator = QuizValidator()

    sample_questions = [
        {
            "type": "mcq",
            "question": "What is the main binding material in ordinary concrete?",
            "options": {
                "A": "Cement",
                "B": "Sand",
                "C": "Gravel",
                "D": "Water"
            },
            "correct_answer": "A"
        },
        {
            "type": "mcq",
            "question": "Which test measures fresh concrete workability?",
            "options": {
                "A": "Slump test",
                "B": "Compression test",
                "C": "Tensile test",
                "D": "Impact test"
            },
            "correct_answer": "A"
        },
        {
            "type": "short_answer",
            "question": "Explain the hydration process of cement.",
            "model_answer": (
                "Hydration is the chemical reaction between cement "
                "compounds and water that leads to setting and hardening."
            )
        },
        {
            "type": "short_answer",
            "question": "Describe the purpose of curing concrete.",
            "model_answer": ""
        }
    ]

    result = validator.validate_quiz(
        sample_questions,
        expected_count=4
    )

    print("\n===== QUIZ VALIDATION =====\n")
    print(f"Total Questions: {result['total_questions']}")
    print(f"Expected Questions: {result['expected_count']}")
    print(f"Count Matches: {result['count_matches']}")
    print(f"Passed: {result['passed']}")
    print(f"Failed: {result['failed']}")
    print(f"Overall Valid: {result['valid']}")

    print("\nErrors:")
    for error in result["errors"]:
        print("-", error)

    print("\nDetailed Results:")
    for detail in result["details"]:
        print(detail)
