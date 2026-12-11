# Contribution matrix - Group 96, P11 Conversational Shopping Advisor

Repository: https://github.com/2025aa05382-lab/96_Conversational_Shopping_Advisor
Commit IDs below were checked on the repository's commit pages. Items in [brackets] are still to be filled in by the member.

| Member | Registration no. | Technical contribution | Video timestamp | Demonstrated component | Repository evidence |
|---|---|---|---|---|---|
| Ganesan V | 2025aa05382 | Core dialogue, preference parsing, and Streamlit app | [START]-[END] | Launch the Streamlit app, submit a shopping request, show how it parses preferences and handles an invalid rating. | Commit c4b11eab00de33674c432a593a373b0240a59dde ("Update app.py"). Files: `src/app.py` (parse_request, respond, run_cli), `src/streamlit_app.py`. |
| Suresha K | 2025aa05409 | SQLite memory and conversation logging | [START]-[END] | Run a two-turn CLI session showing category and budget persist after a brand follow-up, then show the logged turns in SQLite. | Commit 7dc83fea1f487a2940c335c05c4af55c4bf65e35 ("Update SQLite memory implementation"). Files: `src/app.py` (init_database, save_preference, get_preferences, record_turn). |
| Paul J Palathingal | 2025aa05360 | Catalogue data, filtering and ranking | [START]-[END] | Run a catalogue search, show eligible products ranked by price, demonstrate a no-match response. | Commit 2d35f7f2bb715a562f5ded575078412692d2d250 ("Updated catalogue filtering and json"): adds `src/catalogue.json` (1,012 products). `src/app.py` (filter_catalogue, format_response, load_catalogue): [commit ID to be added]. |
| Lokesh N Rao | 2025aa05309 | Tests, evidence, report, and reproduction | [START]-[END] | Run the unit tests and smoke scenarios, then match a live result to the saved test evidence. | Commit c85dc7836ad3992d01e6f2462e1fe57379022e91 ("Add test App"): `tests/test_app.py`. `README.md`, `evidence/unit_test_report.md`, `evidence/transcripts.txt`: [commit IDs to be added]. |

## Technical challenge resolved (draft from repository evidence; each member to confirm)

| Member | Challenge | Resolution and evidence |
|---|---|---|
| Ganesan V | The hosted Linux environment may not allow writes beside the application files. | `DB_PATH` uses the system temp directory on non-Windows systems and `shopping.db` on Windows (top of `src/app.py`). |
| Suresha K | Databases from earlier versions lacked newer preference columns, and several brands had to be stored in one column. | `init_database()` adds missing columns with `ALTER TABLE`; `save_preference()` stores multiple brands as JSON (commit 7dc83fe). |
| Paul J Palathingal | Parser vocabulary must match the catalogue, and a category change must not keep an old brand. | Categories and brands are read from `catalogue.json`; stale-constraint clearing is in `filter_catalogue()`, covered by `test_watch_query_clears_stale_samsung_brand` and `test_category_change_clears_old_constraints`. |
| Lokesh N Rao | Tests had to give the same output on every run although preferences persist in SQLite. | Each CLI launch and smoke run uses a new session ID; `test_smoke_run_is_repeatable` runs the smoke test twice and compares output. |

Individual contribution declaration (signature and date per member): to be attached.
