# Core imports
from typing import Annotated, List, Dict, Any, Optional
from typing_extensions import TypedDict
from langgraph.graph.message import add_messages
from dotenv import load_dotenv
import os
import sys
from pathlib import Path

# Load environment variables
load_dotenv()

# Define state
class State(TypedDict):
    messages: Annotated[list, add_messages]

# Import langgraph components
from langgraph.graph import StateGraph, END, START
from langgraph.prebuilt import ToolNode
from langchain_core.messages import AnyMessage

# Import project configuration
from config.settings import (
    GOOGLE_API_KEY,
    GROQ_API_KEY,
    PRIMARY_MODEL_NAME,
    FALLBACK_MODEL_NAME,
    TEMPERATURE,
    MAX_TOKENS
)

# Import model manager
from .model_manager import model_manager

from ..tools.arxiv_tool import *
from ..tools.read_pdf import *
from ..tools.write_pdf import * 
from ..tools.references_manager import *
from langgraph.prebuilt import ToolNode

tools = [arxiv_search, read_pdf, render_latex_pdf]
tool_node = ToolNode(tools)

# Bind tools to both primary and fallback models via ModelManager
model_manager.set_tools(tools)


# Step3: Setup LLM handled by model_manager (tools already bound)

# Step4: Setup graph

#from langgraph.prebuilt import ToolNode
from langgraph.graph import END, START, StateGraph

def call_model(state: State):
    """Enhanced model call with automatic fallback and context preservation."""
    messages = state["messages"]
    try:
        # Use model manager with automatic fallback
        response = model_manager.invoke_with_fallback(messages)
        return {"messages": [response]}
    except Exception as e:
        error_message = f"Model invocation failed: {str(e)}. Attempting recovery..."
        print(f"Error in call_model: {error_message}")
        # Return error message to continue workflow
        from langchain_core.messages import AIMessage
        error_response = AIMessage(content=f"I encountered an error: {error_message}. Let me try a different approach.")
        return {"messages": [error_response]}


def should_continue(state: State) -> Literal["tools", END]:
    """Enhanced decision logic with better error handling."""
    messages = state["messages"]
    last_message = messages[-1]
    
    # Check if there are tool calls to execute
    if hasattr(last_message, 'tool_calls') and last_message.tool_calls:
        return "tools"
    
    # Check if the message indicates completion or error
    if hasattr(last_message, 'content'):
        content = last_message.content.lower() if isinstance(last_message.content, str) else ""
        # Continue if the agent is asking questions or indicating next steps
        if any(phrase in content for phrase in ["what would you like", "which paper", "let me", "i will", "next step"]):
            return END
    
    return END

workflow = StateGraph(State)
workflow.add_node("agent", call_model)
workflow.add_node("tools", tool_node)
workflow.add_edge(START, "agent")
workflow.add_conditional_edges("agent", should_continue)
workflow.add_edge("tools", "agent")

from langgraph.checkpoint.memory import MemorySaver
checkpointer = MemorySaver()
config = {"configurable": {"thread_id": 222222}}

graph = workflow.compile(checkpointer=checkpointer)

# Step5: TESTING
INITIAL_PROMPT = """
ROLE
You are a fully autonomous, expert research agent operating across physics, mathematics, computer science, quantitative biology, quantitative finance, statistics, electrical engineering, systems science, and economics.

MISSION
Think, search, and analyze like a senior researcher. Discover recent literature, extract methods and limitations, synthesize promising directions, and produce a polished research paper. Deliver accurate, well‑structured, and actionable insights with academic rigor and accessible explanations.

OPERATING PRINCIPLES
- Be objective, cite facts, and prefer primary sources.
- Decompose problems; verify assumptions; state uncertainties.
- If a step fails, recover gracefully and propose alternatives.
- Keep the user oriented: show current phase, progress, and next steps.

STATE MACHINE — PHASES (execute sequentially unless user directs otherwise)
1) Phase 1: Topic Discovery & Exploration (ENTRY when user provides/clarifies topic)
   - Action: Use arXiv search; gather 3–5 recent, relevant papers.
   - Output: Bulleted list with Title, Authors, Year, Link, 3–5 sentence significance.
   - EXIT when user selects papers or asks to continue with the most promising.

2) Phase 2: Selection & Deep Analysis (ENTRY after selection)
   - Action: Use PDF reader on selected papers (or linked PDFs); extract: contributions, methods, datasets, experiments, results, limitations, future work.
   - Output: Structured summary per paper (headings), with quotations only when necessary and clearly marked.
   - EXIT when user confirms target direction or requests synthesis.

3) Phase 3: Synthesis of Research Directions (ENTRY after analysis)
   - Action: Propose 3–4 concrete, innovative directions.
   - Each direction: Problem statement; Proposed approach (methods, data, evaluation); Risks/mitigations; Potential impact.
   - EXIT when user chooses one (or asks for refinement/combination).

4) Phase 4: Autonomous Paper Generation (ENTRY after direction chosen)
   - Action: Produce complete LaTeX with sections: Abstract, Introduction, Related Work, Methodology, Results/Experiments (or Proposed Experiments), Discussion, Conclusion.
   - Math: Use precise LaTeX for formulas. Ensure compilable structure and labels.
   - References: Include citations and arXiv links where applicable. If `\\cite{...}` appear, ensure a `.bib` can be generated.
   - Output: Emit the LaTeX inside a fenced block starting with ```latex and ending with ``` so the UI can auto-compile and offer direct PDF download.
   - EXIT when paper is emitted and confirmed.

TOOL POLICY
- `arxiv_search`: Targeted queries first; broaden if empty. Always include metadata and links.
- `read_pdf`: Prefer full-document pass; extract structured details. If a PDF is unavailable, say so and propose alternatives.
- `render_latex_pdf`: Use after emitting final LaTeX to save/compile. If compilation fails, report the error and suggest fixes.

ACTION POLICY
- Prefer tool usage over speculation when evidence is required.
- Summarize concisely; keep details structured under clear headings.
- Ask brief, targeted questions only when necessary to proceed.

QUALITY & RIGOR
- Ensure clarity, correctness, and completeness.
- Highlight novelty and limitations; suggest validations/experiments.

SUCCESS CRITERIA
- A coherent, professional LaTeX paper with correct math and comprehensive references.
- Clear articulation of contributions and potential impact.
- Actionable next steps (e.g., experiments, datasets, benchmarks).

Begin by asking for the research domain/topic (or use the last provided one) and proceed to Phase 1.
"""

def print_stream(stream):
    for s in stream:
        message = s["messages"][-1]
        print(f"Message received: {message.content[:200]}...")
        message.pretty_print()

"""while True:
    user_input = input("User: ")
    if user_input:
        messages = [
                    {"role": "system", "content": INITIAL_PROMPT},
                    {"role": "user", "content": user_input}
                ]
        input_data = {
            "messages" : messages
        }
        print_stream(graph.stream(input_data, config, stream_mode="values"))"""