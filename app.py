import sys

import streamlit as st
from streamlit.runtime.scriptrunner import get_script_run_ctx


# Allow `uv run app.py` to behave like `streamlit run app.py`.
# The guard is false only when this file is executed by a plain Python process.
if get_script_run_ctx(suppress_warning=True) is None:
    from streamlit.web import cli as stcli

    sys.argv = [
        "streamlit",
        "run",
        __file__,
        "--server.headless=true",
        *sys.argv[1:],
    ]
    stcli.main()
    raise SystemExit()

from src.pipelines.pipeline import research_pipeline


st.set_page_config(
    page_title="LangChain Multi-Agent Research",
    page_icon="🔎",
    layout="wide",
)

st.title("🔎 Multi-Agent Research Assistant")
st.caption("Search · scrape · write · critique")

with st.sidebar:
    st.header("Research setup")
    topic = st.text_area(
        "What would you like to research?",
        placeholder="Example: Recent advances in biomedical devices",
        height=120,
        key="research_topic",
    )

    run_button = st.button(
        "Run research",
        type="primary",
        width="stretch",
        key="run_research",
    )

if "messages" not in st.session_state:
    st.session_state.messages = []
if "result" not in st.session_state:
    st.session_state.result = None

if run_button:
    if not topic.strip():
        st.warning("Enter a topic before starting the research.")
    else:
        st.session_state.messages = []
        st.session_state.result = None

        status_container = st.status("Starting research agents...", expanded=True)
        trace_placeholder = st.empty()

        def on_pipeline_event(stage: str, title: str, content: str) -> None:
            st.session_state.messages.append({
                "stage": stage,
                "title": title,
                "content": content,
            })

            status_container.update(label=title, state="running", expanded=True)

            trace_placeholder.markdown(
                "\n\n".join(
                    f"### {message['title']}\n\n{message['content']}"
                    for message in st.session_state.messages
                )
            )

        try:
            result = research_pipeline(topic.strip(), callback=on_pipeline_event)
            st.session_state.result = result
            status_container.update(
                label="Research complete",
                state="complete",
                expanded=False,
            )
            st.success("The research pipeline finished successfully.")
        except Exception as error:
            status_container.update(
                label="Research failed",
                state="error",
                expanded=True,
            )
            st.error(f"The pipeline could not complete: {error}")

result = st.session_state.result

if result:
    report_tab, search_tab, scraping_tab, critic_tab, trace_tab = st.tabs(
        ["Report", "Search", "Scraping", "Critic", "Agent Communication"]
    )

    with report_tab:
        report = result.get("report", "")
        st.markdown(report or "No report was generated.")
        if report:
            st.download_button(
                "Download report",
                data=report,
                file_name="research_report.md",
                mime="text/markdown",
            )

    with search_tab:
        st.subheader("Search result")
        st.markdown(result.get("search_result", "No search result."))

    with scraping_tab:
        st.subheader("Extracted webpage content")
        st.markdown(result.get("scrapping_result", "No scraped content."))

    with critic_tab:
        st.subheader("Critic review")
        st.markdown(result.get("critic_report", "No critique was generated."))

    with trace_tab:
        st.subheader("Complete agent communication")

        with st.expander("Search agent messages", expanded=False):
            st.markdown(result.get("search_trace", "No search trace."))

        with st.expander("Scraping agent messages", expanded=False):
            st.markdown(result.get("scraping_trace", "No scraping trace."))

        with st.expander("Pipeline events", expanded=False):
            for message in st.session_state.messages:
                st.markdown(f"**{message['title']}**")
                with st.container(border=True):
                    st.markdown(message["content"])
else:
    st.info("Enter a topic in the sidebar, then choose **Run research**.")
