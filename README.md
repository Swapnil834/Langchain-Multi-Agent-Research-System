# LangChain Multi-Agent Research System

A four-agent research pipeline that searches the web, extracts webpage content, writes a report, and provides a critic review.

## Run the Streamlit UI

```powershell
uv run streamlit run app.py
```

Open the local URL shown by Streamlit, enter a research topic, and run the pipeline.

The UI displays:

- Live agent progress
- Search results
- Extracted webpage content
- The final research report
- The critic review
- Search and scraping agent communication traces

## Run in the terminal

```powershell
uv run main.py
```
