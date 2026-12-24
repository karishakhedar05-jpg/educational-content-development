import os
from dotenv import load_dotenv
from langchain_ollama import ChatOllama

load_dotenv()

MODEL_NAME = os.getenv("OLLAMA_MODEL", "llama3.2:3b")
OLLAMA_BASE_URL = os.getenv(
    "OLLAMA_BASE_URL",
    "http://localhost:11434"
)


class CurriculumPlanningAgent:
    """
    Agent responsible for developing curriculum structures,
    measurable learning objectives, and lesson sequences.
    """

    def __init__(self):
        self.llm = ChatOllama(
            model=MODEL_NAME,
            base_url=OLLAMA_BASE_URL,
            temperature=0
        )

    def generate_curriculum(
        self,
        topic,
        level,
        duration,
        revision_feedback=""
    ):
        """
        Generate or revise a structured curriculum.

        Revision feedback may contain human reviewer feedback
        and/or automatic objective-validation feedback.
        """

        revision_instructions = ""

        if revision_feedback and revision_feedback.strip():

            revision_instructions = f"""
REVISION FEEDBACK:

{revision_feedback}

MANDATORY REVISION REQUIREMENTS:

- Address every relevant point in the feedback.
- Correct inaccurate or misleading information.
- Preserve technically correct material.
- Rewrite any learning objective that does not meet
  the measurable-objective requirements below.
- Return the complete revised curriculum.
"""

        prompt = f"""
You are an expert Curriculum Planning Agent specialising
in undergraduate engineering education.

Create a complete, technically accurate lesson plan.

LESSON DETAILS:

Educational Topic: {topic}
Student Level: {level}
Total Lesson Duration: {duration}

REQUIRED CURRICULUM SECTIONS:

1. Lesson Title
2. Learning Objectives
3. Prerequisite Knowledge
4. Topics and Subtopics
5. Teaching Sequence
6. Suggested Teaching Methods
7. Required Learning Resources
8. Expected Learning Outcomes

MANDATORY LEARNING OBJECTIVE REQUIREMENTS:

Generate 4 to 6 learning objectives.

Every objective MUST:

1. Begin with one clear, measurable action verb.
2. Describe an observable student performance.
3. Be specific to the given educational topic.
4. Be appropriate for the specified student level.
5. Be achievable within the lesson duration.
6. Contain sufficient detail to assess student learning.

Use action verbs such as:

Define, Identify, Describe, Explain, Compare, Calculate,
Analyse, Analyze, Evaluate, Design, Demonstrate, Classify,
List, Summarise, Summarize, Construct, Apply, Differentiate,
Interpret, Solve, Assess, Measure, Select, Justify, Predict,
Inspect, Estimate, Compute, Verify, and Illustrate.

DO NOT begin an objective with vague verbs or phrases such as:

Understand, Know, Learn, Appreciate, Become familiar with,
or Be aware of.

EXAMPLES OF ACCEPTABLE OBJECTIVES:

- Explain the chemical process of cement hydration.
- Differentiate between the setting and hardening of concrete.
- Calculate the water-cement ratio of a concrete mix.
- Compare the effects of curing methods on concrete strength.

EXAMPLES OF UNACCEPTABLE OBJECTIVES:

- Understand concrete technology.
- Know the properties of concrete.
- Learn about cement hydration.

FORMAT THE LEARNING OBJECTIVES EXACTLY LIKE THIS:

2. Learning Objectives

1. Explain ...
2. Identify ...
3. Compare ...
4. Calculate ...

Do not put introductory sentences, explanations, or other
headings inside the numbered learning objectives list.

ADDITIONAL REQUIREMENTS:

- Topics must follow a logical teaching sequence.
- Content must be appropriate for the specified student level.
- The teaching sequence must fit the requested duration.
- Learning resources must be realistic and relevant.
- Do not invent textbook authors or publication details.
- Avoid placeholder references.
- Maintain technical accuracy.
- Clearly distinguish related technical concepts.

{revision_instructions}

Before returning the curriculum, check every learning
objective against the mandatory requirements.

If an objective begins with a vague verb, rewrite it.

Return the complete result in a clear and organised format.
"""

        try:
            response = self.llm.invoke(prompt)

            if not isinstance(response.content, str):
                return (
                    "Curriculum Planning Agent Error: "
                    "The model returned an unexpected response format."
                )

            return response.content

        except Exception as error:
            return (
                "Curriculum Planning Agent Error: "
                f"{str(error)}"
            )


if __name__ == "__main__":

    agent = CurriculumPlanningAgent()

    result = agent.generate_curriculum(
        topic="Introduction to Concrete Technology",
        level="Undergraduate Civil Engineering Students",
        duration="60 minutes"
    )

    print("\n===== GENERATED CURRICULUM =====\n")
    print(result)