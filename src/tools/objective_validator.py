import re


class ObjectiveValidator:
    """
    Validates learning objectives using rule-based checks.

    Checks objective wording, measurable action verbs,
    length, and vague language.

    This tool does not replace expert evaluation of
    educational quality or technical correctness.
    """

    def __init__(self):

        self.measurable_verbs = [
            "define",
            "identify",
            "describe",
            "explain",
            "compare",
            "calculate",
            "analyse",
            "analyze",
            "evaluate",
            "design",
            "demonstrate",
            "classify",
            "list",
            "summarise",
            "summarize",
            "construct",
            "apply",
            "differentiate",
            "interpret",
            "solve",
            "assess",
            "measure",
            "select",
            "justify",
            "predict",
            "inspect",
            "estimate",
            "compute",
            "verify",
            "illustrate",
            "discuss",
            "formulate",
            "prepare",
            "test",
            "examine",
            "calculate",
            "outline",
            "organise",
            "organize",
            "sequence",
            "specify",
            "class",
            "develop",
            "demonstrate",
        ]

        self.vague_words = [
            "understand",
            "know",
            "learn about",
            "be familiar with",
            "appreciate",
            "be aware of",
            "gain knowledge of",
        ]

        # Longest verbs are checked first.
        self.measurable_verbs.sort(
            key=len,
            reverse=True
        )

    def _clean_objective(self, objective):
        """
        Remove common numbering and bullet prefixes.
        """

        text = objective.strip()

        text = re.sub(
            r"^\s*(?:[-*•]|\d+[.)])\s*",
            "",
            text
        )

        return text.strip()

    def _starts_with_measurable_verb(self, text):
        """
        Check whether an objective begins with an
        accepted measurable action verb.
        """

        text_lower = text.lower().strip()

        for verb in self.measurable_verbs:

            pattern = rf"^{re.escape(verb)}\b"

            if re.match(pattern, text_lower):
                return True

        return False

    def validate_objectives(self, objectives):
        """
        Validate a list of learning objectives.

        Args:
            objectives: List of objective strings.

        Returns:
            Dictionary containing validation results.
        """

        if not isinstance(objectives, list):

            return {
                "valid": False,
                "total_objectives": 0,
                "passed": 0,
                "failed": 0,
                "errors": [
                    "Objectives must be provided as a list."
                ],
                "warnings": [],
                "details": []
            }

        if not objectives:

            return {
                "valid": False,
                "total_objectives": 0,
                "passed": 0,
                "failed": 0,
                "errors": [
                    "No learning objectives provided."
                ],
                "warnings": [],
                "details": []
            }

        errors = []
        warnings = []
        objective_results = []

        passed = 0
        failed = 0

        for index, objective in enumerate(
            objectives,
            start=1
        ):

            objective_errors = []
            objective_warnings = []

            if (
                not isinstance(objective, str)
                or not objective.strip()
            ):

                objective_errors.append(
                    "Objective must be a non-empty string."
                )

            else:

                text = self._clean_objective(objective)
                text_lower = text.lower()

                word_count = len(text.split())

                if word_count < 4:

                    objective_warnings.append(
                        "Objective may be too short. "
                        "Provide a specific observable outcome."
                    )

                if word_count > 35:

                    objective_warnings.append(
                        "Objective may be unnecessarily long. "
                        "Use concise wording."
                    )

                vague_matches = [
                    vague_word
                    for vague_word in self.vague_words
                    if re.search(
                        rf"\b{re.escape(vague_word)}\b",
                        text_lower
                    )
                ]

                if vague_matches:

                    objective_warnings.append(
                        "Contains vague wording: "
                        + ", ".join(vague_matches)
                        + ". Replace it with an observable "
                        "action verb."
                    )

                if not self._starts_with_measurable_verb(text):

                    objective_warnings.append(
                        "Objective does not begin with a "
                        "recognised measurable action verb. "
                        "Begin with a verb such as Explain, "
                        "Identify, Compare, Calculate, "
                        "Analyse, or Evaluate."
                    )

            # An objective passes only when it has neither
            # structural errors nor validation warnings.
            objective_valid = (
                not objective_errors
                and not objective_warnings
            )

            if objective_valid:
                passed += 1
            else:
                failed += 1

            errors.extend(
                [
                    f"Objective {index}: {error}"
                    for error in objective_errors
                ]
            )

            warnings.extend(
                [
                    f"Objective {index}: {warning}"
                    for warning in objective_warnings
                ]
            )

            objective_results.append({
                "objective_number": index,
                "valid": objective_valid,
                "errors": objective_errors,
                "warnings": objective_warnings
            })

        return {
            "valid": failed == 0,
            "total_objectives": len(objectives),
            "passed": passed,
            "failed": failed,
            "errors": errors,
            "warnings": warnings,
            "details": objective_results
        }


if __name__ == "__main__":

    validator = ObjectiveValidator()

    sample_objectives = [
        "Define concrete and explain its importance in civil engineering.",
        "Identify the main components of concrete.",
        "Understand the process of cement hydration.",
        "Calculate the water-cement ratio of a concrete mix."
    ]

    result = validator.validate_objectives(
        sample_objectives
    )

    print("\n===== LEARNING OBJECTIVE VALIDATION =====\n")

    print(
        f"Total Objectives: {result['total_objectives']}"
    )

    print(f"Passed: {result['passed']}")
    print(f"Failed: {result['failed']}")
    print(f"Overall Valid: {result['valid']}")

    print("\nWarnings:")

    for warning in result["warnings"]:
        print("-", warning)

    print("\nErrors:")

    for error in result["errors"]:
        print("-", error)

    print("\nDetailed Results:")

    for detail in result["details"]:
        print(detail)