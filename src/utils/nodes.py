from dotenv import load_dotenv

from .states import GenerateAnalystsState, InterviewState, ResearchGraphState
from .models import llm
from .objects import Analyst, Perspectives, SearchQuery

from .prompts import (
    analyst_instructions, 
    question_instructions, 
    search_instruction, 
    answer_instructions, 
    section_writer_instructions,
    intro_conclusion_instructions,
    report_writer_instructions
)

from langchain.messages import SystemMessage, HumanMessage, AIMessage
from langgraph.types import interrupt
from langchain_tavily import TavilySearch
from langchain_core.messages import get_buffer_string


load_dotenv()

def ensure_user_turn(messages, instruction: str):
    """Gemini rejects requests that end with a model (AI) turn, so append a user turn if needed."""
    if messages and isinstance(messages[-1], AIMessage):
        return messages + [HumanMessage(content=instruction)]
    return messages

# Nodes
def create_analyst(state: GenerateAnalystsState):
    """Create Analysts"""

    topic = state['topic']
    max_analysts = state['max_analysts']
    human_analyst_feedback = state.get('human_analyst_feedback', "")

    # Enfore Structure outputs
    structured_llm = llm.with_structured_output(Perspectives)

    # System_message
    system_message = analyst_instructions.format(
        topic=topic,
        human_analyst_feedback=human_analyst_feedback,
        max_analysts=max_analysts
    )

    # Generate Analyst
    analysts = structured_llm.invoke(
        [SystemMessage(content=system_message)] + [HumanMessage(content="Please Generate the set of Analysts.")]
    )

    return {"analysts": analysts.analysts} 

def human_feedback(state: GenerateAnalystsState):
    """This is where the human give feedback about the analysts created"""

    feedback = interrupt({
        "question": "Are these analysts okay for you?",
        "analysts": [
            analyst.model_dump() if hasattr(analyst, "model_dump") else analyst for analyst in state.get("analysts", [])
        ],
        "instructions": "Return feedback to regenerate analysts or return empty/perfect/continue/okay to approve and continue the graph "
    })

    if feedback is None:
        return {"human_analyst_feedback": None}

    if isinstance(feedback, str):
        feedback = feedback.strip()

        if feedback == "":
            return {"human_analyst_feedback": None}

        if feedback.lower() in {"perfect", "continue", "okay", "empty", "no feedback", "yes"}:
            return {"human_analyst_feedback": None}

        return {"human_analyst_feedback": feedback}

    return {"human_analyst_feedback": None}

def generate_question(state: InterviewState):
    "node to generate the questiions"

    # Get State Analyst
    analyst = state["analyst"]
    if isinstance(analyst, dict):
        analyst = Analyst.model_validate(analyst)

    messages = state["messages"]

    # Generate Question
    system_message = question_instructions.format(goals=analyst.persona)

    messages = ensure_user_turn(messages, "Please continue the interview with your next question.")
    question = llm.invoke([SystemMessage(content=system_message)] + messages)

    return {"messages": [question]}

def search_web(state: InterviewState):
    "Retrieve docs from the internet"

    # Search query
    structured_llm = llm.with_structured_output(
        SearchQuery
    )

    # search instruction
    search_instruction_system_message = SystemMessage(content=search_instruction)

    messages = ensure_user_turn(state["messages"], "Generate the search query for the conversation above.")
    search_query = structured_llm.invoke([search_instruction_system_message] + messages)

    # search
    tavily_search = TavilySearch(max_results=10)
    data = tavily_search.invoke({"query": search_query.search_query})
    search_docs = data.get("results", data)

    # Format
    formatted_search_docs = "\n\n---\n\n".join(
        [
            f'<Document href="{doc["url"]}"/>\n{doc["content"]}\n</Document>'
            for doc in search_docs
        ]
    )

    return {"context": [formatted_search_docs]}

def search_web_2(state: InterviewState):
    "Retrieve docs from the internet"

    # Search query
    structured_llm = llm.with_structured_output(
        SearchQuery
    )

    # search instruction
    search_instruction_system_message = SystemMessage(content=search_instruction)

    messages = ensure_user_turn(state["messages"], "Generate the search query for the conversation above.")
    search_query = structured_llm.invoke([search_instruction_system_message] + messages)

    # search
    tavily_search = TavilySearch(max_results=10)
    data = tavily_search.invoke({"query": search_query.search_query})
    search_docs = data.get("results", data)

    # Format
    formatted_search_docs = "\n\n---\n\n".join(
        [
            f'<Document href="{doc["url"]}"/>\n{doc["content"]}\n</Document>'
            for doc in search_docs
        ]
    )

    return {"context": [formatted_search_docs]}

def generate_answer(state: InterviewState):
    "Node to answer a question"

    # Get State
    analyst = state["analyst"]
    messages = state["messages"]
    context = state["context"]

    if isinstance(analyst, dict):
        analyst = Analyst.model_validate(analyst)

    # Answer the question
    system_message = answer_instructions.format(goals=analyst.persona, context=context)
    messages = ensure_user_turn(messages, "Please answer the analyst's question above.")
    answer = llm.invoke([SystemMessage(content=system_message)] + messages)

    # name the message as coming from the expert
    answer.name = "expert"

    # append to the state
    return {"messages": [answer]}

def save_interview(state: InterviewState):
    "Save Interview"

    messages = state["messages"]

    interview = get_buffer_string(messages=messages)

    return {"interview": interview}

def write_section(state: InterviewState):
    """ Node to answer a question """
    # Get state
    interview = state["interview"]
    context = state["context"]
    analyst = state["analyst"]

    if isinstance(analyst, dict):
            analyst = Analyst.model_validate(analyst)
    
    # Write section using either the gathered source docs from interview (context) or the interview itself (interview)
    system_message = section_writer_instructions.format(focus=analyst.description)
    section = llm.invoke(
        [SystemMessage(content=system_message)]+[HumanMessage(content=f"Use this source to write your section: {context}")]
    ) 
                
    # Append it to state
    return {"sections": [section.text]}

def write_report(state: ResearchGraphState):
    # Full set of sections
    sections = state["sections"]
    topic = state["topic"]

    # Concat all sections together
    formatted_str_sections = "\n\n".join([f"{section}" for section in sections])
    
    # Summarize the sections into a final report
    system_message = report_writer_instructions.format(topic=topic, context=formatted_str_sections)    
    report = llm.invoke(
        [SystemMessage(content=system_message)]+[HumanMessage(content=f"Write a report based upon these memos.")]
    ) 
    return {"content": report.text}


def write_introduction(state: ResearchGraphState):
    # Full set of sections
    sections = state["sections"]
    topic = state["topic"]

    # Concat all sections together
    formatted_str_sections = "\n\n".join([f"{section}" for section in sections])
    
    # Summarize the sections into a final report
    
    instructions = intro_conclusion_instructions.format(topic=topic, formatted_str_sections=formatted_str_sections)    
    intro = llm.invoke(
        [instructions]+[HumanMessage(content=f"Write the report introduction")]
    ) 
    return {"introduction": intro.text}

def write_conclusion(state: ResearchGraphState):

    # Full set of sections
    sections = state["sections"]
    topic = state["topic"]

    # Concat all sections together
    formatted_str_sections = "\n\n".join([f"{section}" for section in sections])
    
    # Summarize the sections into a final report
    
    instructions = intro_conclusion_instructions.format(topic=topic, formatted_str_sections=formatted_str_sections)    
    conclusion = llm.invoke([instructions]+[HumanMessage(content=f"Write the report conclusion")]) 
    return {"conclusion": conclusion.text}

def finalize_report(state: ResearchGraphState):
    """ The is the "reduce" step where we gather all the sections, combine them, and reflect on them to write the intro/conclusion """
    # Save full final report
    content = state["content"]
    if content.startswith("## Insights"):
        content = content.strip("## Insights")
    if "## Sources" in content:
        try:
            content, sources = content.split("\n## Sources\n")
        except:
            sources = None
    else:
        sources = None

    final_report = state["introduction"] + "\n\n---\n\n" + content + "\n\n---\n\n" + state["conclusion"]
    if sources is not None:
        final_report += "\n\n## Sources\n" + sources
    return {"final_report": final_report}


