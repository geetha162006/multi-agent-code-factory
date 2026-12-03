from langchain_core.prompts import ChatPromptTemplate
from app.llm import get_chat_model
from app.schemas import LLMRequirementSet, CodeGenerationResult, TestSuite

ANALYSIS_SYSTEM = """You are a careful requirements analyst. Extract ONLY requirements supported by the BRD.
Never invent values, thresholds, or behavior. Every requirement must cite a verbatim source_quote and section_id.
Classify each requirement as functional, business_rule, input, output, constraint, or assumption.
Record ambiguity, missing information, and conflicts as issues; do not silently resolve them.
Copy the public interface exactly. If no Interface section or function signature is present, set interface=null and raise a blocking missing_information issue."""

CODING_SYSTEM = """You are a Python implementation engineer. Generate one complete solution.py.
Use only Python standard-library imports from: decimal, math, re, typing, datetime, collections, dataclasses, enum.
No file/network I/O, print/input, subprocess, eval/exec, or top-level executable behavior.
Implement exactly the provided interface and use type hints and docstrings containing 'Implements: REQ-...'.
Do not guess missing business behavior. Report requirements you cannot implement and explain assumptions.
Return complete source code and a mapping covering every requirement ID."""

TESTING_SYSTEM = """You are a test engineer. Generate pytest test functions from requirements and interface only.
You are NOT given the implementation source. Each test must link to one or more valid requirement IDs.
Cover normal, boundary, invalid_input, and business_rule cases where supported. Use pytest.raises and pytest.approx as appropriate.
Return complete individual test function bodies. Do not import anything except pytest and solution; deterministic code adds the imports."""

class BRDAnalysisAgent:
    def __init__(self, model=None):
        self.model = model or get_chat_model()
    def run(self, title, sectioned):
        prompt = ChatPromptTemplate.from_messages([("system", ANALYSIS_SYSTEM),
          ("human", "BRD title: {title}\nBRD sections:\n{content}")])
        chain = prompt | self.model.with_structured_output(LLMRequirementSet)
        return chain.invoke({"title": title or "Untitled", "content": sectioned})

class CodingAgent:
    def __init__(self, model=None):
        self.model = model or get_chat_model()
    def run(self, requirement_set):
        prompt = ChatPromptTemplate.from_messages([("system", CODING_SYSTEM),
          ("human", "Validated requirements and interface (JSON):\n{spec}\n\nReturn CodeGenerationResult.")])
        chain = prompt | self.model.with_structured_output(CodeGenerationResult)
        return chain.invoke({"spec": requirement_set.model_dump_json(indent=2)})

class TestingAgent:
    def __init__(self, model=None):
        self.model = model or get_chat_model()
    def run(self, requirement_set):
        # Intentionally only pass requirement data and interface, never solution.py.
        prompt = ChatPromptTemplate.from_messages([("system", TESTING_SYSTEM),
          ("human", "Requirements and interface (JSON):\n{spec}\n\nReturn TestSuite.")])
        chain = prompt | self.model.with_structured_output(TestSuite)
        return chain.invoke({"spec": requirement_set.model_dump_json(indent=2)})
