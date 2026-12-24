# AI-Powered Educational Content Development System

An agentic AI system that coordinates specialised AI agents to develop curriculum plans, educational content and assessments, with automated quality validation and human approval.

## 1. Project Overview

Developing structured educational materials requires curriculum planning, content creation, assessment preparation and quality review.

This project automates these activities through a multi-agent workflow built using LangGraph and locally hosted language models through Ollama.

The system generates educational materials based on a user-provided topic, education level, lesson duration and number of assessment questions. It validates the generated outputs and requests human approval before finalising the workflow.

## 2. Project Objectives

- Automate educational curriculum planning.
- Generate structured educational content.
- Create MCQ and short-answer assessments.
- Validate learning objectives using rule-based checks.
- Evaluate content structure and completeness.
- Validate quiz questions, answers and expected question count.
- Coordinate specialised AI agents through LangGraph.
- Maintain workflow execution logs.
- Incorporate human feedback and revision.
- Require human approval before finalising generated materials.

## 3. Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.12 | Core programming language |
| LangGraph | Multi-agent workflow orchestration |
| LangChain | LLM integration framework |
| Ollama | Local language model execution |
| Llama 3.2 3B | Educational material generation |
| Streamlit | Interactive user interface |
| Pydantic | Data validation support |
| Pytest | Automated testing |
| Python logging | Execution tracking |

## 4. System Architecture

The system consists of four specialised AI agents, three validation tools and a LangGraph-based workflow.

### AI Agents

**1. Curriculum Planning Agent**
- Develops lesson curriculum plans.
- Structures learning objectives.
- Supports revision feedback.

**2. Content Creation Agent**
- Generates educational explanations.
- Organises material into structured sections.
- Incorporates revision feedback.

**3. Assessment Agent**
- Generates assessment questions.
- Supports MCQ and short-answer formats.
- Incorporates revision feedback.

**4. Review Agent**
- Reviews generated educational material.
- Provides structured review feedback.

### Validation Tools

**1. Objective Validator**
- Checks measurable action verbs.
- Identifies vague wording.
- Checks objective length and structure.

**2. Content Quality Checker**
- Checks required content sections.
- Calculates word count.
- Identifies missing sections and insufficient unique information.

**3. Quiz Validator**
- Checks question structure and supported question types.
- Validates MCQ options and correct answers.
- Checks short-answer model answers.
- Detects duplicate questions.
- Checks whether the extracted question count matches the requested count.
- Reports validation errors when the expected question count is not met.

### Workflow Orchestration

LangGraph coordinates the agents and validation tools using a shared workflow state.

The workflow supports:
- Curriculum generation.
- Automatic objective correction.
- Educational content generation.
- Assessment generation.
- Quiz validation and automatic correction.
- Quality review.
- Human feedback and revision.
- Final human approval or rejection.

## 5. Human-in-the-Loop Approval

Human approval is an important part of the system.

After generating and validating educational materials, the workflow pauses for human review.

The reviewer can:

1. Inspect the curriculum, educational content and assessment.
2. Review validation results and execution logs.
3. Approve the generated material.
4. Reject the material and provide feedback.
5. Allow the workflow to revise the material.

The workflow supports up to three human revision cycles in the configured implementation.

Final approval is required to reach the APPROVED status.

## 6. Project Structure

```text
educational-content-development/
│
├── app.py
├── README.md
├── requirements.txt
├── .env.example
├── .gitignore
├── test_quiz_parser.py
│
├── data/
│   └── README.md
│
├── logs/
│   └── workflow.log
│
├── results/
│   ├── successful_workflow_run.txt
│   ├── latest_workflow_run.txt
│   ├── workflow_execution_log.txt
│   └── test_results.txt
│
├── reports/
│
├── screenshots/
│   ├── 01_successful_workflow.png
│   ├── 02_validation_results.png
│   └── 03_automated_testing.png
│
├── src/
│   ├── agents/
│   │   ├── curriculum_agent.py
│   │   ├── content_agent.py
│   │   ├── assessment_agent.py
│   │   └── review_agent.py
│   │
│   ├── tools/
│   │   ├── objective_validator.py
│   │   ├── content_checker.py
│   │   └── quiz_validator.py
│   │
│   ├── utils/
│   │   └── logger.py
│   │
│   └── workflow/
│       ├── graph.py
│       └── state.py
│
└── tests/
    └── test_validators.py
```

## 7. Installation and Setup

### Prerequisites

- Python 3.12
- Anaconda or Miniconda
- Git
- Ollama

### Step 1: Clone the repository

```bash
git clone https://github.com/karishakhedar05-jpg/educational-content-development.git
cd educational-content-development
```

Replace the placeholder with the actual repository URL.

### Step 2: Create the environment

```bash
conda create -n ag10_env python=3.12 -y
conda activate ag10_env
```

### Step 3: Install dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Install and start Ollama

Install Ollama and download the required model:

```bash
ollama pull llama3.2:3b
```

Ensure the Ollama service is running.

### Step 5: Configure environment variables

Copy `.env.example` to `.env` and configure:

```text
OLLAMA_MODEL=llama3.2:3b
OLL