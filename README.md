# P11 - Conversational Shopping Advisor (Group 96)

- Course: Conversational AI (S1-26_AIMLCZG521), Assignment 1, Phase I.

- GitHub: https://github.com/2025aa05382-lab/96_Conversational_Shopping_Advisor

- Streamlit: https://96conversationalshoppingadvisor-apve3vlgpjtk2hfaj5xuos.streamlit.app/

- Streams link (video): [https://96conversationalshoppingadvisor-apve3vlgpjtk2hfaj5xuos.streamlit.app/](https://wilpbitspilaniacin0-my.sharepoint.com/personal/2025aa05409_wilp_bits-pilani_ac_in/_layouts/15/stream.aspx?id=%2Fpersonal%2F2025aa05409%5Fwilp%5Fbits%2Dpilani%5Fac%5Fin%2FDocuments%2F96%5FConversational%5FShopping%5FAdvisor%2Emp4&nav=eyJyZWZlcnJhbEluZm8iOnsicmVmZXJyYWxBcHAiOiJPbmVEcml2ZUZvckJ1c2luZXNzIiwicmVmZXJyYWxBcHBQbGF0Zm9ybSI6IldlYiIsInJlZmVycmFsTW9kZSI6InZpZXciLCJyZWZlcnJhbFZpZXciOiJNeUZpbGVzTGlua0NvcHkifX0&ga=1&LOF=1&referrer=StreamWebApp%2EWeb&referrerScenario=AddressBarCopied%2Eview%2Ef0ffe05b%2De623%2D4a6f%2D8cb5%2D1555f17637e9)

## Purpose

A multi-turn shopping assistant. The shopper states category, brand, price and rating constraints over several turns; the advisor keeps them in SQLite session memory (L5), filters and ranks a synthetic 1,012-product catalogue (L4), and replies only with products that meet every active constraint. Parsing is rule-based (regular expressions); no LLM or external API is used.

## Architecture

Streamlit UI (`streamlit_app.py`) -> `parse_request()` (validation) -> `filter_catalogue()` (decisions, memory read/write, L4 filter and ranking) -> `format_response()` -> reply. Preferences live in SQLite (`preferences` table, one row per session); chat messages live in Streamlit session state. Diagrams: `docs/architecture-v2.png` and `docs/component-flow-v2.png`. Full description: `report/`.

## Prerequisites

- Python 3.9 or later
- Streamlit 1.62.0 (`requirements.txt`) for the web UI; the CLI needs only the standard library
- No API keys or secrets (`.env.example` is a placeholder); data is synthetic

## Setup and run

Run all commands from this folder (the one containing `requirements.txt`). Use `py` (Windows) or `python3` if `python` is not available.

```powershell
python -m pip install -r requirements.txt
python -m streamlit run streamlit_app.py     # web app, usually http://localhost:8501
python app.py                                # CLI conversation (type exit to quit)
```

On Windows, `run_streamlit.bat` also starts the web app.

## Expected input and output

```text
You: Find a laptop under 60000
Preferences: category laptop, budget <= INR 60,000.
Top matches:
1. dell Dell Laptop X09 Max - INR 49,250; rating 4.8; RAM options, SSD storage
2. dell Inspiron 14 - INR 55,990; rating 4.6; 14-inch, 16 GB RAM, 512 GB SSD
3. hp Pavilion 15 - INR 57,990; rating 4.5; 15-inch, 16 GB RAM, 512 GB SSD
4. lenovo IdeaPad Slim - INR 49,500; rating 4.4; 14-inch, 8 GB RAM, 512 GB SSD
5. dell Dell Laptop B15 One - INR 54,607; rating 4.4; RAM options, SSD storage
You: I prefer Dell
Preferences: category laptop, brand dell, budget <= INR 60,000.
```

## Tests

```powershell
python -m unittest discover -s tests -v          # expected: Ran 36 tests ... OK (3 tests need Streamlit)
python app.py --test                         # 8 smoke scenarios; output matches evidence/transcripts.txt
python tests/extra_tests.py > evidence/transcripts_extra.txt   # R1-R3, E4-E5, F1-F5, memory rows, latency
```

`extra_tests.py` uses a temporary database.

## Known limitations

- Only known categories and brands and simple phrasing are understood; there is no paraphrase handling or spelling correction.
- Observed failures (see `evidence/transcripts_extra.txt`): `50k` is read as INR 50 (F1); `between X and Y` is ignored (F2); `Not Dell` selects Dell (F3); `cheap` does not rank by price (F4); a missing `catalogue.json` raises an unhandled `FileNotFoundError` (F5).
- Catalogue details are free text, so RAM, storage and screen size cannot be filtered.
- Single-user local SQLite file; Streamlit chat messages are not persisted.

## Team ownership

| Name | BITS ID | Coordinator | Technical responsibility |
|---|---|---|---|
| Ganesan V | 2025aa05382 | Yes | Core dialogue, preference parsing, Streamlit app |
| Suresha K | 2025aa05409 | No | SQLite memory and conversation logging |
| Paul J Palathingal | 2025aa05360 | No | Catalogue and catalogue filtering and ranking |
| Lokesh N Rao | 2025aa05309 | No | Tests, evidence, report and reproduction |

Commit IDs, video timestamps and challenge statements: `CONTRIBUTIONS.md`.

## Package layout

```text
report/           technical report (DOCX; export the final PDF as Group_96_A1_PhaseI_Report.pdf)
tests/            test_app.py (36 tests), extra_tests.py
evidence/         transcripts.txt, transcripts_extra.txt, unit_test_report.md, screenshots/, prayogshala/
docs/             architecture and component-flow diagrams
app.py, streamlit_app.py, catalogue.json, run_streamlit.bat README.md  requirements.txt  .env.example  CONTRIBUTIONS.md  STREAM_LINK.txt
```
