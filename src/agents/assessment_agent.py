
import os

from dotenv import load_dotenv
from langchain_ollama import ChatOllama


# ==========================================================
# ENVIRONMENT CONFIGURATION
# ==========================================================

load_dotenv()

MODEL_NAME = os.getenv("OLLAMA_MODEL", "llama3.2:3b")

OLLAMA_BASE_URL = os.getenv(
    "OLLAMA_BASE_URL",
    "http://localhost:11434",
)


# ==========================================================
# ASSESSMENT AGENT
# ==========================================================

class AssessmentAgent:
    """
    Agent responsible for generating and revising
    educational assessments.

    Supports automatic revisions based on quiz validator
    feedback as well as human reviewer feedback.
    """

    def __init__(self):

        self.llm = ChatOllama(
            model=MODEL_NAME,
            base_url=OLLAMA_BASE_URL,
            temperature=0,
        )

    def generate_assessment(
        self,
        topic,
        level,
        number_of_questions,
        revision_feedback="",
    ):
        """
        Generate or revise a structured assessment.

        Revision feedback can contain:
        - Quiz validation errors.
        - Duplicate-question warnings.
        - Human reviewer suggestions.
        """

        mcq_count = (number_of_questions + 1) // 2
        short_count = number_of_questions - mcq_count

        revision_instructions = ""

        if revision_feedback and revision_feedback.strip():

            revision_instructions = f"""
REVISION FEEDBACK:

The previous assessment did not satisfy all requirements.

The following feedback identifies the problems:

{revision_feedback}

MANDATORY REVISION INSTRUCTIONS:

1. Address every issue described in the feedback.
2. Replace duplicate or repeated questions completely.
3. Do not simply reword an existing question.
4. Test a different concept, application or learning objective.
5. Preserve technically accurate questions where appropriate.
6. Correct inaccurate questions, options and answers.
7. Ensure exactly one correct option per MCQ.
8. Provide meaningful explanations for MCQ answers.
9. Provide technically accurate short-answer model answers.
10. Return the complete revised assessment.
11. Generate exactly {number_of_questions} questions.
"""

        prompt = f"""
You are an expert Educational Assessment Agent
specialising in undergraduate-level education.

Create a technically accurate assessment.

TOPIC: {topic}

STUDENT LEVEL: {level}

TOTAL QUESTIONS: {number_of_questions}

QUESTION DISTRIBUTION:

- Multiple-choice questions: {mcq_count}
- Short-answer questions: {short_count}

==================================================
IMPORTANT FORMATTING INSTRUCTIONS
==================================================

Follow the exact structure below.

Do not omit section headings.
Do not put the assessment inside a Markdown code block.
Do not add introductory text before SECTION A.

SECTION A: MULTIPLE-CHOICE QUESTIONS

For every MCQ, use this exact format:

1. Write the complete question on its own line.
A) First option
B) Second option
C) Third option
D) Fourth option
Correct answer: A
Explanation: Explain why the selected answer is correct.

Continue until all {mcq_count} MCQs have been generated.

SECTION B: SHORT-ANSWER QUESTIONS

For every short-answer question, use this exact format:

1. Write the complete short-answer question here? (10 points)
Model answer: Write a technically accurate model answer here.

Continue until all {short_count} short-answer questions have
been generated.

==================================================
CONTENT QUALITY REQUIREMENTS
==================================================

1. Cover important concepts from the specified topic.
2. Include both basic and application-based questions.
3. Test different learning objectives and concepts.
4. Never repeat the same question.
5. Never create questions that are merely reworded versions
   of other questions.
6. Avoid overlapping questions that test exactly the same
   knowledge.
7. Use four meaningful and distinct options for every MCQ.
8. Ensure exactly one correct option per MCQ.
9. Use only A, B, C or D for the correct answer.
10. Provide a meaningful explanation for every MCQ.
11. Provide a model answer for every short-answer question.
12. Keep the difficulty appropriate for the student level.
13. Ensure all technical statements and answers are accurate.
14. Do not confuse related but distinct technical concepts.
15. Generate exactly {number_of_questions} questions in total.
16. Number questions sequentially within each section.
17. Check the complete assessment for repetition before
    returning the final output.

{revision_instructions}

==================================================
FINAL SELF-CHECK
==================================================

Before returning the assessment, verify:

- Correct total number of questions.
- Correct MCQ and short-answer distribution.
- No duplicate questions.
- No substantially repeated questions.
- Four options for every MCQ.
- One correct answer for every MCQ.
- Explanation for every MCQ.
- Model answer for every short-answer question.
- Technical accuracy and appropriate difficulty.

Return only the complete assessment in the required format.
"""

        try:

            response = self.llm.invoke(prompt)

            return response.content

        except Exception as error:

            return (
                "Assessment Agent Error: "
                f"{str(error)}"
            )


# ==========================================================
# INDEPENDENT TEST
# ==========================================================

if __name__ == "__main__":

    agent = AssessmentAgent()

    result = agent.generate_assessment(
        topic="Introduction to Concrete Technology",
        level="Undergraduate Civil Engineering Students",
        number_of_questions=10,
    )

    print("\n===== GENERATED ASSESSMENT =====\n")
    print(result)
