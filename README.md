# Agentic Deep Research Agent

A multi-agent research assistant built with [LangGraph](https://github.com/langchain-ai/langgraph). Give it a topic and it:

1. Creates a team of AI analyst personas, each covering a different angle of the topic.
2. Lets you review the analysts and ask for changes before any research starts.
3. Runs a separate interview between each analyst and an expert. The interviews run in parallel, and the expert answers from live web search results.
4. Combines the interviews into one report with an introduction, a conclusion and cited sources.

Built with **LangGraph**, **Google Gemini** (`langchain-google-genai`) and **Tavily** web search.

## How It Works

### Research Agent (`research_agent`)

```mermaid
flowchart LR
    A([START]) --> B[create_analyst]
    B --> C[human_feedback]
    C -- feedback given --> B
    C -- approved --> D[conduct_interview<br/>× one per analyst]
    D --> E[write_report]
    D --> F[write_introduction]
    D --> G[write_conclusion]
    E --> H[finalize_report]
    F --> H
    G --> H
    H --> I([END])
```

- **create_analyst**: creates up to `max_analysts` analyst personas for the topic.
- **human_feedback**: pauses the graph so you can approve the analysts or ask for changes.
- **conduct_interview**: runs the interview subgraph once for each analyst, all in parallel (LangGraph `Send` API).
- **write_report / write_introduction / write_conclusion**: write the report body, the introduction and the conclusion in parallel.
- **finalize_report**: puts everything together into one final markdown report with a single Sources list.

### Interview Subgraph (`question_answer_graph`)

```mermaid
flowchart LR
    A([START]) --> B[ask_question]
    B --> C[search_web]
    B --> D[search_web_2]
    C --> E[answer_question]
    D --> E
    E -- more turns --> B
    E -- max turns reached --> F[save_interview]
    F --> G[write_section]
    G --> H([END])
```

The analyst asks a question. Two web searches run in parallel and collect context. The expert answers using only that context, with citations. This repeats until the expert has answered `max_num_turns` times (default 2). The interview is then turned into a report section.

## Project Structure

```
.
├── src/
│   ├── agent.py                        # Full research agent graph
│   ├── answering_question_subgraph.py  # Analyst ↔ expert interview subgraph
│   ├── creating_analysts.py            # Standalone analyst-creation graph
│   └── utils/
│       ├── edges.py                    # Conditional routing logic
│       ├── models.py                   # LLM configuration (Gemini)
│       ├── nodes.py                    # Graph node implementations
│       ├── objects.py                  # Pydantic models (Analyst, SearchQuery, ...)
│       ├── prompts.py                  # Prompt templates
│       └── states.py                   # Graph state definitions
├── langgraph.json                      # LangGraph graph registry
├── pyproject.toml
└── .env.example
```

## Getting Started

### Prerequisites

- Python **3.13+**
- [uv](https://docs.astral.sh/uv/) (recommended) or pip
- API keys for:
  - [Google Gemini](https://aistudio.google.com/apikey)
  - [Tavily](https://app.tavily.com/)
  - [LangSmith](https://smith.langchain.com/) (optional, for tracing)

### Installation

```bash
git clone https://github.com/atirek-pro/Agentic-Deep-Research-Agent.git
cd Agentic-Deep-Research-Agent

# with uv
uv sync

# or with pip
python -m venv .venv
.venv\Scripts\activate        # Windows
source .venv/bin/activate     # macOS / Linux
pip install -e .
```

### Configuration

Copy the example environment file and fill in your keys:

```bash
cp .env.example .env
```

```env
GEMINI_API_KEY=<your-gemini-api-key>
TAVILY_API_KEY=<your-tavily-api-key>

# Optional: LangSmith tracing
LANGSMITH_API_KEY=<your-langsmith-api-key>
LANGSMITH_TRACING_V2=true
LANGSMITH_PROJECT=<your-project-name>
LANGSMITH_ENDPOINT=https://api.smith.langchain.com
```

To use a different Gemini model, change `model` in [`src/utils/models.py`](src/utils/models.py).

## Usage

Start the LangGraph development server:

```bash
uv run langgraph dev
```

This opens **LangGraph Studio** in your browser. Three graphs are available:

| Graph | Description |
|---|---|
| `research_agent` | The full pipeline: analysts → interviews → final report |
| `question_answer_graph` | A single analyst–expert interview |
| `create_analysts` | Analyst creation with human feedback only |

### Running the research agent

1. Select `research_agent` and start a run with:

   ```json
   {
     "topic": "The impact of AI agents on software engineering",
     "max_analysts": 3
   }
   ```

2. The graph pauses at **human_feedback** and shows the analysts it created. You can then:
   - send feedback (for example, *"Add an analyst focused on security"*) to create the analysts again, or
   - send `continue` (or `okay`, `perfect`, `yes`, or leave it empty) to approve them.

3. Once approved, the interviews run in parallel. The finished report is saved in the `final_report` key of the graph state.
