from typing_extensions import TypedDict, NotRequired, Annotated
from typing import Optional, List
from .objects import Analyst
import operator

from langgraph.graph import MessagesState


# state
class GenerateAnalystsState(TypedDict):
    topic: str                                              # research Topic
    max_analysts: int                                       # number of analysts
    human_analyst_feedback: NotRequired[Optional[str]]      # Human feedback for what is generated
    analysts: NotRequired[List[Analyst]]                    # List of all our Analysts

class InterviewState(MessagesState):
    max_num_turns: int                                      # Number turns of conversation
    context: Annotated[List, operator.add]                  # Source of Docs
    analyst: Analyst                                        # My Analyst
    interview: str                                          # interview transcript
    sections: list                                          # final key we duplicate in outer state for send() API

class ResearchGraphState(TypedDict):
    topic: str                                              # Research Topic
    max_analysts: int                                       # Number of analysts
    human_analyst_feedback: NotRequired[Optional[str]]      # Human Feedback
    analysts: List[Analyst]                                 # Analyst asking question
    sections: Annotated[List, operator.add]                 # Send() API KEY
    introduction: str                                       # Introduction for the final report
    content: str                                            # Content for the final report
    conclusion: str                                         # Conclusion for the final report
    final_report: str                                       # Final Report