
import os
from dotenv import load_dotenv
from langchain_ollama import ChatOllama

load_dotenv()

MODEL_NAME = os.getenv("OLLAMA_MODEL", "llama3.2:3b")
OLLAMA_BASE_URL = os.getenv(
    "OLLAMA_BASE_URL",
    "http://localhost:11434"
)


class ContentCreationAgent:
    """
    Agent responsible for creating and revising
    educational learning materials.
    """

    def __init__(self):
        self.llm = ChatOllama(
            model=MODEL_NAME,
            base_url=OLLAMA_BASE_URL,
            temperature=0
        )

    def generate_content(
        self,
        topic,
        level,
        learning_objectives,
        revision_feedback=""
    ):
        """
        Generate or revise educational content.

        Uses human reviewer feedback when provided.
        """

        revision_instructions = ""

        if revision_feedback and revision_feedback.strip():
            revision_instructions = f"""
HUMAN REVIEWER FEEDBACK:

The previously generated educational material was rejected.

Reviewer feedback:

{revision_feedback}

REVISION REQUIREMENTS:

- Address all relevant academic corrections.
- Correct technical inaccuracies and misconceptions.
- Expand explanations where the reviewer identifies gaps.
- Maintain consistency with the revised learning objectives.
- Use technically accurate terminology.
- Include relevant examples and applications.
- Return the complete revised educational material.
- Do not merely describe the changes; actually implement them.
"""

        prompt = f"""
You are an expert Educational Content Creation Agent.

Create comprehensive educational learning material.

Topic: {topic}
Student Level: {level}

Learning Objectives:
{learning_objectives}

Organise the learning material into these sections:

1. Introduction
2. Explanation of Key Concepts
3. Important Terminology
4. Detailed Topic Explanation
5. Practical Examples and Applications
6. Common Misconceptions
7. Key Points to Remember
8. Chapter Summary

Instructions:

- Use clear and understandable language.
- Explain concepts according to the student level.
- Include relevant practical examples.
- Maintain technical accuracy.
- Ensure the content supports the learning objectives.
- Organise the material using headings and bullet points.
- Clearly distinguish related technical concepts.
- Do not present uncertain claims as established facts.
- Avoid misleading generalisations.

{revision_instructions}

Generate complete and useful educational material.
"""

        try:
            response = self.llm.invoke(prompt)
            return response.content

        except Exception as error:
            return (
                "Content Creation Agent Error: "
                f"{str(error)}"
            )


if __name__ == "__main__":

    agent = ContentCreationAgent()

    objectives = """
    1. Define concrete and explain its importance.
    2. Identify the main components of concrete.
    3. Explain the functions of concrete ingredients.
    4. Describe different types of concrete.
    """

    result = agent.generate_content(
        topic="Introduction to Concrete Technology",
        level="Undergraduate Civil Engineering Students",
        learning_objectives=objectives
    )

    print("\n===== GENERATED EDUCATIONAL CONTENT =====\n")
    print(result)
