# Contribution matrix - Group 96, P11 Conversational Shopping Advisor

Repository: https://github.com/2025aa05382-lab/96_Conversational_Shopping_Advisor

| Member | BITS Registration no. | GitHub Repo ID | Technical contribution | Video timestamp | Demonstrated component | Repository evidence |
|---|---|---|---|---|---|---|
| Ganesan V | 2025aa05382 | 2025aa05382-lab | Core dialogue, preference parsing, and Streamlit app | 00.00 - 5.20, 21.30 - 22.15 | Launch the Streamlit app, submit a shopping request, and show how it parses preferences and handles an invalid rating. | First commit 872660d: "Add shared application baseline" - "Add the initial project files for team review and testing". Files: `app.py` (parse_request, respond, run_cli), `streamlit_app.py`. |
| Suresha K | 2025aa05409 | SureshaKantipudiBits | SQLite memory and conversation logging | 5.20 - 10.40 | Run a two-turn CLI session to show that category and budget persist after a brand follow-up, then show the logged turns in SQLite. | First commit 7dc83fe: "Add shared application baseline" - "Add the initial project files for team review and testing". Files: `app.py` (init_database, save_preference, get_preferences, record_turn). |
| Paul J Palathingal | 2025aa05360 | 2025aa05360-cpu | Catalogue data, filtering and ranking | 10.40 - 15.40 | Run a catalogue search, show eligible products ranked by price, and demonstrate a no-match response. | First commit 2d35f7f: "Updated catalogue filtering and json" - "Updated the catalogue interfacing functions and uploaded catalogue.json". Files: `catalogue.json` (1,012 products), `app.py` (filter_catalogue, format_response, load_catalogue). |
| Lokesh N Rao | 2025aa05309 | lokeshnrao2014-sketch | Tests, evidence, report, and reproduction | 15.40 - 21.30 | Run the unit tests and smoke scenarios, then match a live result to the saved test evidence. | First commit c85dc78: "Add test App" - "Described the tests". Files: `test_app.py`, `README.md`, `unit_test_report.md`, `transcripts.txt`. |

## Technical challenge

| Member | Challenge | Resolution and evidence |
|---|---|---|
| Ganesan V | Users can type values that make no sense, such as a rating of 50 or a negative budget like -500. These had to be rejected without breaking the conversation or overwriting the preferences saved from earlier turns. | `parse_request()` validates the rating (1-5) and price (not negative) and raises `ValueError` before `save_preference()` runs. `error_response()` shows the message. Evidence: E2 and E3 (report section 7.3) and the unit tests `test_invalid_rating_is_rejected` and `test_negative_budget_is_rejected`. |
| Suresha K | Databases created by earlier versions lacked newer preference columns, and several brands had to be stored in one column. | `init_database()` adds missing columns with `ALTER TABLE`, and `save_preference()` stores multiple brands as JSON (commit 7dc83fe). |
| Paul J Palathingal | The parser needs categories and brands that match the catalogue exactly, and a category change must not keep an old brand. | Categories and brands are read from `catalogue.json`; stale-constraint clearing is in `filter_catalogue()` and tested by `test_watch_query_clears_stale_samsung_brand` and `test_category_change_clears_old_constraints`. |
| Lokesh N Rao | Smoke and unit tests had to give the same output on every run, although preferences persist in SQLite. | Each CLI launch and smoke run uses a new session ID; `test_smoke_run_is_repeatable` runs the smoke test twice and compares the output. |
