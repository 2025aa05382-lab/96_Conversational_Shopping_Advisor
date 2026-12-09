# Conversational Shopping Advisor

## Assignment and Team

Course: Conversational AI (S1-26_AIMLCZG521)  
Assessment: Assignment 1, Phase I  
Allotted project: P11 - Conversational Shopping Advisor  
Team members:
- Ganesan V - 2025aa05382
- Suresha K - 2025aa05409
- Paul J Palathingal - 2025aa05360
- Lokesh N Rao - 2025aa05309

Project allocation: `(5382 + 5409 + 5360 + 5309) mod 50 + 1 = 11`.

## 1. Problem Definition

Application domain: consumer retail and product discovery.  
Target users: shoppers who need a short, constrained product shortlist.  
Problem: catalogue search forms are inefficient when a customer expresses budget, brand, category and quality preferences through several turns.  
Benefit: the advisor combines constraints, retains context and explains why each item qualifies.

In scope: synthetic catalogue search, constraint parsing, SQLite session memory, conversational follow-ups, ranking and negative cases.  
Out of scope: payment, account access, real inventory, order placement, external actions, live product scraping and legal/financial advice.

Success criteria:

- Parse category, brand, budget and rating constraints.
- Preserve prior constraints across multi-turn sessions.
- Return only products satisfying active constraints.
- Return a clear no-match result instead of a false positive.
- Execute at least five representative conversations and pass all focused tests.

## 2. Course and Capability Mapping

The Phase I workflow applies L1-L3 through a user-facing conversation loop, turn parsing, context handling and controlled responses. The project-specific Appendix A mapping selects exactly these two L4-L8 capabilities:

Selected L4 capability: deterministic catalogue filtering through a validated application function.  
Selected L5 capability: SQLite-backed session preference memory that survives turns in one conversation.  
L6-L8 retrieval/RAG capabilities are not selected or claimed in this Phase I implementation. The catalogue is a local synthetic JSON file, not a SQLite catalogue or semantic index.

## 3. Five Conversational Use Cases

| ID | Task goal | User input and prior context | Expected system operation | Expected response | Measurable success condition | Lessons |
|---|---|---|---|---|---|---|
| S1 | Find affordable laptops | `Find a laptop under 60000`; new session | Parse category/budget and filter catalogue JSON | Matching laptop shortlist | Every result is a laptop costing <= INR 60,000 | L1-L4 |
| S2 | Add a brand preference | `I prefer Dell`; S1 category/budget retained | Merge brand into SQLite session memory and filter | Dell laptop shortlist | Category and budget persist; all results are Dell laptops | L2-L5 |
| S3 | Refine by rating | `Only options with rating at least 4.5`; S1/S2 context retained | Validate rating, merge state and filter | Dell laptops with rating >= 4.5 | Every result satisfies all active constraints | L2-L5 |
| S4 | Find the lowest-priced laptop | `Find the cheapest laptop under 60000`; isolated session | Filter matching products and sort price ascending | Lowest-priced laptop first | First result is minimum price among all matches | L1-L4 |
| S5 | Switch category and specify brand | `Actually, find Sony headphones below 5000`; prior laptop/Dell context | Replace category, honor explicit Sony, apply new budget | Sony headphones matching budget | All results are Sony headphones <= INR 5,000; no unrelated brand | L2-L5 |

Three additional edge cases (no match, invalid rating, negative budget) and the captured actual outputs for all eight cases are recorded in `transcripts.txt`.

## 4. Architecture

The implementation uses a `respond()` controller. It records turns, calls `parse_request()` to extract and validate constraints, merges extracted values into SQLite preference memory, calls `filter_catalogue()` against local synthetic JSON, ranks allowed items and returns a response. No API key or external action is used.

### Technology-Choice Justification

| Technology | Choice in this project | Justification | Limitation |
|---|---|---|---|
| Streamlit | Web interface and chat-style search | Provides a rapid, deployable Python UI with session state | Limited custom layout compared with a full frontend framework |
| Python | Core dialogue and filtering logic | Simple standard-library implementation with no application server | Regex parsing is not semantic language understanding |
| SQLite | Session preferences and conversation turns | Durable local key-value and turn storage within one process/session | Not designed for distributed multi-user scale |
| JSON | Synthetic product catalogue | Easy to inspect, reproduce and test without external inventory services | No live inventory or semantic product metadata |
| Regular expressions | Constraint parsing | Deterministic and explainable for known categories, brands and numeric phrases | Cannot understand arbitrary paraphrases |
| unittest | Focused application tests | Standard-library repeatable validation of filters, memory, ranking and negative cases | Not a browser automation framework |

![Turn-flow and SQLite preference-memory diagram](dialogue-flow.png)

Core modules: `run_cli`, `respond`, `parse_request`, `save_preference`, `get_preferences`, `filter_catalogue`, `format_response` and `record_turn`.

![Annotated architecture diagram](architecture.png)

![Annotated multi-turn data-flow diagram](dialogue-flow.png)

## 5. Implementation Evidence

Run `python app.py --test` for eight isolated smoke cases (five functional, three edge cases) and `python test_app.py` for 25 unit tests. The smoke output is stable across consecutive runs and includes each input, expected condition and actual response. The SQLite database stores session preferences and conversation turns. `catalogue.json` contains 1,012 synthetic products across 19 categories. Fresh CLI launches and smoke executions use unique session IDs so previous state does not contaminate the next run.

## 6. Initial Evaluation

Test coverage includes budget and minimum-price filtering, brand and multi-brand filtering, rating filtering, mobile/watch aliases, stale-preference clearing, multi-turn memory, category switching with an explicit brand, cheapest-first ranking, invalid rating, negative budget, no-match behavior and smoke-run isolation. The current suite reports 25 tests passed.

Latest test log: Ran 25 tests in 2.277 seconds; all 25 tests passed. The eight deterministic smoke scenarios also passed.

Negative tests: Apple laptops below INR 10,000 yields no match; rating 50 and a negative budget return validation messages. See `transcripts.txt` for the actual outputs.

## 7. Limitations

The parser supports known categories and brands and is therefore intentionally limited. It does not perform semantic paraphrase understanding, live inventory access or LLM reasoning. It does not claim actual purchase availability or market-wide product coverage.

## 8. Phase II Plan Only

Possible enhancement: add a local or hosted embedding retriever over an expanded catalogue and add LLM-based fallback parsing. It is not implemented or tested in Phase I.

## 9. AI-Use Disclosure

Generative AI assistance was used to draft and revise portions of the application, regression tests, report text and diagrams. Team members must review the implementation, verify every claim, and disclose any additional AI use according to course policy. AI assistance does not establish individual authorship or contribution.

## 10. Reproduction, Ownership and References

Use the Miniforge Python installation shown in `README.md`; run `app.py`, `app.py --test`, and `test_app.py`. GitHub repository: https://github.com/2025aa05382-lab/CnvAI_Shopping_Advisor. Deployed Streamlit app: https://cnvaishoppingadvisor-4hfe2cyhfeml5lm5slgirp.streamlit.app/. The current local repository commit is shared project evidence only; it is not member-specific authorship evidence. Verified individual commit IDs and Microsoft Stream timestamps/URL must be supplied by the team before final submission. Do not treat placeholders or the combined commit as proof of individual contribution.

Reference: Python sqlite3 and json standard library documentation; course handout lessons L1-L8. No external customer data or credentials were used.

## 11. Deployed Streamlit App Test Scenarios

### 11.1 Five functional scenarios

| ID | What to enter | Pass if | Test result |
|---|---|---|---|
| S1 | Find a laptop under 60000 | Active preferences show laptop and INR 60,000; every result is a laptop at or below INR 60,000 | Passed |
| S2 | Enter I prefer Dell in the same chat | Dell is added while laptop and INR 60,000 remain active; every result satisfies all constraints | Passed |
| S3 | Enter Only options with rating at least 4.5 | Laptop, Dell, budget and rating 4.5+ remain active; every result satisfies all constraints | Passed |
| S4 | Start fresh and enter Find the cheapest laptop under 60000 | Chat and product cards agree and products are ordered by ascending price | Passed |
| S5 | Switch from laptop context to Actually, find Sony headphones below 5000 | Category and brand switch correctly and the INR 5,000 cap applies | Passed |

### 11.2 Three edge cases

| ID | What to enter | Pass if | Test result |
|---|---|---|---|
| E1 | Find Apple laptops below 10000 | The app reports no match and shows no product cards | Passed |
| E2 | Find laptops with rating at least 50 | The app reports that rating must be from 1 to 5 | Passed |
| E3 | Find headphones under -500 | The app reports that budget cannot be negative | Passed |

### 11.3 Three regression checks

| ID | What to enter | Pass if | Test result |
|---|---|---|---|
| R1 | Find laptops under 60000, then Find cheapest mobile | Category changes to phone, old laptop budget clears, and phones are cheapest-first | Passed |
| R2 | Find the cheapest Samsung and Apple watches, then Start over and enter under 60000 | Start over clears old brands and ranking; the sidebar shows only the INR 60,000 budget and results are unrestricted by Samsung/Apple | Passed |
| R3 | Start fresh, find cheapest laptop, then prefer Lenovo | Chat and cards both rank Lenovo Laptop B48 Compact at INR 34,965 first, with no higher-priced Lenovo result preceding it | Passed |

### 11.4 Verification summary

Automated verification: 25 of 25 unit tests passed and all eight smoke scenarios passed. The live Streamlit interface was manually checked for latest-response/current-match consistency, active-preference updates, prompt/response history ordering, reset behavior, category switching, ranking, invalid constraints, and no-match handling. The catalogue contains 1,012 products across 19 categories.
