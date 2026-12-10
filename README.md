# P11 - Conversational Shopping Advisor

## Overview
The Conversational Shopping Advisor helps shoppers refine product searches over multiple turns. Its Streamlit interface uses rule-based parsing to identify category, brand, budget, and rating constraints. A catalogue-filtering function (L4) selects and ranks products from a synthetic catalogue, while SQLite session memory (L5) retains preferences across turns. The Phase I evaluation covers five functional scenarios and three edge cases, including invalid inputs and searches with no matching products.

## Team

| Name | BITS ID | Coordinator | Technical responsibility (confirm with member) |
|---|---|---|---|
| Ganesan V | 2025aa05382 | Yes | Core dialogue and preference parsing |
| Suresha K | 2025aa05409 | No | SQLite memory and conversation logging |
| Paul J Palathingal | 2025aa05360 | No | Catalogue filtering and ranking |
| Lokesh N Rao | 2025aa05309 | No | Tests, evidence, report and reproduction |


## Requirements

- Python 3.9 or later
- Streamlit for the web interface (`requirements.txt`)
- Standard-library CLI dependencies require no third-party package

## Setup and Run

From this folder, install the dependencies and start the web app:

```powershell
py -m pip install -r requirements.txt
py -m streamlit run streamlit_app.py
```

Open the local URL displayed by Streamlit, usually http://localhost:8501.
On Windows, `run_streamlit.bat` can also start the application.

To run the command-line interface or its smoke scenarios:

```powershell
py app.py
py app.py --test
```

## Files and State

- `streamlit_app.py` provides the web interface.
- `app.py` handles parsing, SQLite preferences, filtering, and CLI responses.
- `catalogue.json` contains synthetic product data.
- `transcripts.txt` contains sample smoke-test output.
- `requirements.txt` lists the web application's dependency.

On Windows, SQLite state is stored in `shopping.db` in this folder; on other
platforms, it is stored in the system temporary directory. A new conversation
uses a fresh session ID. The Streamlit Start over button clears the current
session's preferences and displayed conversation.
