
from langchain.agents import create_agent
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from src.tools.tools import web_search, extract_webpage_content

from dotenv import load_dotenv

from src.prompt.prompt import (
    WEB_SEARCH_SYSTEM_PROMPT,
    WEB_PAGE_EXTRACTOR_SYSTEM_PROMPT,
)

load_dotenv()

primary_model = "openai/gpt-oss-120b"
fallback_models = [
    "openai/gpt-oss-safeguard-20b",
    "qwen/qwen3.8-27b",
    "allam-2-7b",
    "meta-llama/llama-prompt-guard-2-86m",
    "meta-llama/llama-prompt-guard-2-22m",
]

# ==========================================
# 1. Initialize LLM with automatic fallbacks
# ==========================================

primary_llm = ChatGroq(
    model=primary_model,
    temperature=0,
)

fallback_llms = [
    ChatGroq(model=model_name, temperature=0)
    for model_name in fallback_models
]

llm = primary_llm.with_fallbacks(fallback_llms)


# ==========================================
# 2. Create Web Search Agent
# ==========================================

def create_search_agent():

    return create_agent(
        model=llm,
        tools=[web_search],
        system_prompt=WEB_SEARCH_SYSTEM_PROMPT,
    )


# ==========================================
# 3. Create Web Page Extractor Agent
# ==========================================

def scraping_agent():

    return create_agent(
        model=llm,
        tools=[extract_webpage_content],
        system_prompt=WEB_PAGE_EXTRACTOR_SYSTEM_PROMPT,
    )


# ==========================================
# 4. Create Writer Prompt
# ==========================================

writer_prompt = ChatPromptTemplate.from_messages([
    (
        "system",
        """
        You are an expert research writer.

        Your responsibility is to create clear, accurate,
        and well-structured research reports using the
        information provided.

        Guidelines:
        - Understand the research topic.
        - Organize information using meaningful headings.
        - Combine related information logically.
        - Remove duplicate information.
        - Use simple and professional language.
        - Preserve important facts, figures, and technical terms.
        - Do not invent information or unsupported claims.
        - Mention limitations or missing information.
        - Include source titles and URLs when available.

        Write a comprehensive and readable research report.
        """
    ),
    (
        "human",
        """
        Research Topic:
        {topic}

        Search Results and Extracted Content:
        {research}

        Prepare a structured research report based on the
        provided information.
        """
    )
])


# ==========================================
# 5. Create Writer Chain
# ==========================================

writer_chain = (
    writer_prompt
    | llm
    | StrOutputParser()
)

# Critic Chain

critic_prompt = ChatPromptTemplate.from_messages([
    (
        "system",
        "You are a sharp and constructive research critic. "
        "Be honest and specific."
    ),
    (
        "human",
        """
        Review the research report below and evaluate it strictly.

        Report:
        {report}

        Respond in this exact format:

        Score: X/10

        Strengths:
        - ...
        - ...

        One line verdict:
        ..."""
    )
])

critic_chain = (
    critic_prompt|
    llm|
    StrOutputParser()
)

