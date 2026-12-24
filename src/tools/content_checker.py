
class ContentQualityChecker:
    """
    Performs basic structural and completeness checks
    on generated educational content.
    """

    def __init__(self):
        self.required_sections = [
            "introduction",
            "key concepts",
            "examples",
            "summary"
        ]

    def check_content(self, content):

        errors = []
        warnings = []
        section_results = {}

        if not isinstance(content, str) or not content.strip():
            return {
                "valid": False,
                "word_count": 0,
                "sections_found": 0,
                "sections_missing": self.required_sections,
                "errors": ["Content is empty or invalid."],
                "warnings": [],
                "section_results": {}
            }

        cleaned_content = content.strip()
        content_lower = cleaned_content.lower()

        word_count = len(cleaned_content.split())

        if word_count < 100:
            warnings.append(
                "Content is short. Consider adding more explanations."
            )

        if word_count > 5000:
            warnings.append(
                "Content is very long. Consider dividing it into sections."
            )

        for section in self.required_sections:

            found = section in content_lower

            section_results[section] = found

            if not found:
                warnings.append(
                    f"Required section missing: {section}"
                )

        sections_found = sum(section_results.values())

        if sections_found < len(self.required_sections):
            errors.append(
                "Educational content is missing one or more required sections."
            )

        if len(set(cleaned_content.split())) < 10:
            errors.append(
                "Content contains too little unique information."
            )

        return {
            "valid": len(errors) == 0,
            "word_count": word_count,
            "sections_found": sections_found,
            "sections_missing": [
                section
                for section, found in section_results.items()
                if not found
            ],
            "errors": errors,
            "warnings": warnings,
            "section_results": section_results
        }


if __name__ == "__main__":

    checker = ContentQualityChecker()

    sample_content = """
    Introduction to Concrete Technology

    Introduction:
    Concrete is an important construction material.

    Key Concepts:
    Concrete consists of cement, water, fine aggregate,
    and coarse aggregate.

    Examples:
    Concrete is used in buildings, bridges, and roads.

    Summary:
    Concrete is widely used in civil engineering.
    """

    result = checker.check_content(sample_content)

    print("\n===== CONTENT QUALITY CHECK =====\n")

    print(f"Word Count: {result['word_count']}")
    print(f"Sections Found: {result['sections_found']}/4")
    print(f"Sections Missing: {result['sections_missing']}")
    print(f"Overall Valid: {result['valid']}")

    print("\nErrors:")
    for error in result["errors"]:
        print("-", error)

    print("\nWarnings:")
    for warning in result["warnings"]:
        print("-", warning)

    print("\nSection Results:")
    for section, found in result["section_results"].items():
        print(f"{section}: {found}")
