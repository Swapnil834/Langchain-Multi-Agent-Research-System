import re
from collections.abc import Callable

from src.agents.agents import (
    create_search_agent,
    scraping_agent,
    writer_chain,
    critic_chain,
)
from src.tools.tools import extract_webpage_content, web_search


PipelineCallback = Callable[[str, str, str], None]


def _emit(callback: PipelineCallback | None, stage: str, title: str, content: str) -> None:
    """Send a pipeline update to the caller and to the terminal."""
    if callback:
        callback(stage, title, content)
    print(content)


def _messages_trace(result: dict) -> str:
    """Create a readable trace of agent messages and tool calls."""
    lines = []
    for message in result.get("messages", []):
        message_type = message.__class__.__name__
        content = getattr(message, "content", "")
        tool_calls = getattr(message, "tool_calls", None)

        if content:
            lines.append(f"{message_type}: {content}")
        if tool_calls:
            lines.append(f"Tool calls: {tool_calls}")

    return "\n\n".join(lines) if lines else "No agent messages returned."


def research_pipeline(
    topic: str,
    callback: PipelineCallback | None = None,
) -> dict[str, str]:
    """Run the research pipeline and optionally report progress to a UI."""
    state: dict[str, str] = {"topic": topic}

    _emit(callback, "search", "Step 1 · Search Agent", f"Searching for: {topic}")

    search_agent = create_search_agent()

    try:
        search_result = search_agent.invoke({
            "messages": [("user", f"Find the most relevant information about {topic}")]
        })
        state["search_result"] = str(search_result["messages"][-1].content)
        state["search_trace"] = _messages_trace(search_result)
    except Exception as error:
        # A provider can occasionally produce malformed tool arguments.
        # Invoke the validated tool directly instead of failing the pipeline.
        state["search_result"] = str(web_search.invoke({"query": topic}))
        state["search_trace"] = (
            "Search agent tool validation failed; used direct web_search fallback.\n\n"
            f"Original error: {error}\n\n"
            f"{state['search_result']}"
        )
    _emit(callback, "search", "Search Results", state["search_trace"])

    urls = list(dict.fromkeys(re.findall(r"https?://[^\s<>\]\[\"']+", state["search_result"])))

    _emit(callback, "scraping", "Step 2 · Scraping Agent", "Extracting webpage content...")

    if urls:
        scraper = scraping_agent()
        web_scraper_result = scraper.invoke({
            "messages": [
                (
                    "user",
                    f"Extract content from this exact URL for the topic '{topic}' "
                    f"using extract_webpage_content: {urls[0]}\n\n"
                    f"Search context:\n{state['search_result']}"
                )
            ]
        })

        state["scraping_trace"] = _messages_trace(web_scraper_result)
        agent_content = str(web_scraper_result["messages"][-1].content)

        # Use a direct tool fallback when the agent describes the task but does not call it.
        if not agent_content.strip() or "Title:" not in agent_content:
            agent_content = str(extract_webpage_content.invoke({"url": urls[0]}))

        state["scrapping_result"] = agent_content
    else:
        state["scraping_trace"] = "No URL was found in the search results."
        state["scrapping_result"] = "No URL was found in the search results."

    _emit(callback, "scraping", "Scraping Result", state["scrapping_result"])

    _emit(callback, "writing", "Step 3 · Writer Agent", "Drafting the research report...")

    research_combined = (
        f"Search Results:\n{state['search_result']}\n\n"
        f"Scraping Results:\n{state['scrapping_result']}"
    )
    state["report"] = str(writer_chain.invoke({
        "topic": topic,
        "research": research_combined,
    }))

    _emit(callback, "writing", "Final Report", state["report"])

    _emit(callback, "critic", "Step 4 · Critic Agent", "Evaluating the report...")

    state["critic_report"] = str(critic_chain.invoke({
        "report": state["report"]
    }))

    _emit(callback, "critic", "Critic Report", state["critic_report"])
    _emit(callback, "complete", "Research Complete", "All agents finished successfully.")

    return state

