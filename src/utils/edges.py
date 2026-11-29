from dotenv import load_dotenv
from typing import Literal

from .states import GenerateAnalystsState, InterviewState, ResearchGraphState

from langgraph.graph import END
from langchain.messages import AIMessage, HumanMessage
from langgraph.types import Send

load_dotenv()

# Conditional Edges
def should_continue(state: GenerateAnalystsState) -> Literal["create_analysts", END]:
    """return the next node to execute"""
    
    human_analyst_feedback = state.get("human_analyst_feedback", None)

    if human_analyst_feedback:
        return "create_analysts"

    return END

def routes_messages(state: InterviewState, name: str="expert"):
    "Route Between question and answer"

    # Get Messages
    messages = state["messages"]
    max_num_turns = state.get("max_num_turns", 2)

    # Check the number of expert answers
    num_responses = len([m for m in messages if isinstance(m, AIMessage) and m.name == name])

    if num_responses >= max_num_turns:
        return "save_interview"

    return "ask_question"

def initiate_all_interviews(state: ResearchGraphState):
    """This is the map step where we run each interview in sub graph using send API"""

    huan_analyst_feedback = state.get("human_analyst_feedback")

    if huan_analyst_feedback:
        return "create_analyst"
    else:
        topic = state["topic"]
        return [
            Send("conduct_interview", {
                "analyst": analyst,
                "messages": [HumanMessage(content=f"SO you said you were writing an article on the {topic}")] 
            }) for analyst in state["analysts"]
        ]