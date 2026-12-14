from langchain.tools import tool
import requests
import os
from dotenv import load_dotenv
load_dotenv()
from rich import print
from tavily import TavilyClient
from bs4 import BeautifulSoup
from readability import Document
import trafilatura
import re

tavily = TavilyClient(api_key=os.getenv("TAVILY_API_KEY"))

@tool
def web_search(query: str) -> str:
    """
    Search the web for recent, relevant, and reliable information.

    Args:
        query: A natural-language search query. This must be a non-empty string.
    """
    if not isinstance(query, str) or not query.strip():
        return "Error: web_search requires a non-empty 'query' string."

    results = tavily.search(query=query.strip(), max_results=5)

    out = []

    for r in results["results"]:
        out.append(
            f"Title: {r['title']}\n"
            f"URL: {r['url']}\n"
            f"Snippet: {r['content'][:300]}\n"
        )
    return "\n---\n".join(out)



@tool
def extract_webpage_content(url: str) -> str:
    """
    Extract readable text content from a webpage URL using BeautifulSoup.
    Returns the webpage title and cleaned text content.
    """

    try:
        headers = {
            "User-Agent": "Mozilla/5.0"
        }

        response = requests.get(
            url,
            headers=headers,
            timeout=15
        )

        response.raise_for_status()

        # Parse webpage HTML
        soup = BeautifulSoup(response.text, "lxml")

        # Extract webpage title
        title = (
            soup.title.get_text(strip=True)
            if soup.title
            else "No title found"
        )

        # Remove unwanted HTML elements
        for element in soup([
            "script",
            "style",
            "nav",
            "footer",
            "header",
            "aside",
            "form",
            "noscript"
        ]):
            element.decompose()

        # Extract clean text
        content = soup.get_text(
            separator=" ",
            strip=True
        )

        # Limit extracted content
        content = content[:10000]

        return (
            f"Title: {title}\n\n"
            f"URL: {url}\n\n"
            f"Content:\n{content}"
        )

    except requests.RequestException as e:
        return f"Error fetching webpage: {str(e)}"

    except Exception as e:
        return f"Error extracting webpage content: {str(e)}"
