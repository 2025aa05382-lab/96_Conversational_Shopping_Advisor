# Unit Test Results

## Execution

The submission-local test suite was run from `submission/streamlit-app` against its `app.py` implementation.

```powershell
python -m unittest -v test_app
```

**Result:** 36 tests passed, 0 failures, 0 errors (`Ran 36 tests in 2.965s; OK`). Each test below was reported as `ok` by the verbose test run.

## Test Cases

Cases are grouped by the primary application function or behavior they verify. `parse_request` is mostly exercised through `filter_catalogue` and `respond`, and called directly by two cases.

### `parse_request` (through `filter_catalogue`)

| Test case | Verification | Result |
|---|---|---|
| `test_brand_filter` | Recognizes Dell as the selected brand and returns only Dell products. | Passed |
| `test_budget_filter` | Parses a laptop budget of INR 60,000 and returns products within the cap. | Passed |
| `test_minimum_price_filter` | Parses an INR 30,000 minimum price for laptop matches. | Passed |
| `test_price_above_filter` | Parses an INR 30,000 minimum price for phone matches. | Passed |
| `test_price_at_least_filter` | Parses “priced at least INR 30,000” as a minimum-price constraint. | Passed |
| `test_plural_category_filter` | Recognizes the plural category “headphones.” | Passed |
| `test_rating_at_least_does_not_create_minimum_price` | Parses a rating threshold without setting a minimum price. | Passed |
| `test_rating_filter` | Parses a minimum rating of 4.5 and filters returned products accordingly. | Passed |
| `test_rating_above_does_not_create_minimum_price` | “Find laptops with rating above 4.5” sets a 4.5 minimum rating and no minimum price. | Passed |
| `test_rupee_symbol_and_rs_budgets_are_parsed` | Budgets written as “₹60,000”, “Rs 60000” and “INR 60,000” cap results at INR 60,000. | Passed |
| `test_top_rated_with_budget_is_not_read_as_a_rating` | “Show top rated laptops under 60000” is read as a budget, not as a rating of 60000. | Passed |
| `test_follow_up_wording_is_not_rejected_as_unsupported` | Follow-ups such as “I prefer Dell”, “under 50000” and “Start over” are not mistaken for unsupported products. | Passed |

### Unsupported products (`parse_request` / `respond`)

| Test case | Verification | Result |
|---|---|---|
| `test_unsupported_category_keeps_saved_preferences` | After Apple earbuds under 30000, “find water bottle under 60000” is rejected and the saved category, brand and budget are unchanged. | Passed |
| `test_unsupported_category_fresh_session` | In a fresh session the same request is rejected and nothing is saved. | Passed |

### Streamlit interface (`streamlit_app.py`)

These cases run the real `streamlit_app.py` with Streamlit's test harness, once in a fresh session and once after a valid search.

| Test case | Verification | Result |
|---|---|---|
| `test_negative_budget_message_is_shown` | The negative-budget message is shown; result cards and saved preferences are unchanged. | Passed |
| `test_invalid_rating_message_is_shown` | The invalid-rating message is shown; result cards and saved preferences are unchanged. | Passed |
| `test_unsupported_category_message_is_shown` | The unsupported-product clarification is shown; result cards and saved preferences are unchanged. | Passed |

### `filter_catalogue`

| Test case | Verification | Result |
|---|---|---|
| `test_category_change` | Applies the headphones category and returns only headphone products. | Passed |
| `test_same_category_followup_preserves_constraints` | After laptops under 60000 and Dell, repeating laptops with rating 4.5 keeps Dell and the INR 60,000 budget and applies the rating. | Passed |
| `test_category_change_clears_old_constraints` | Clears old brand and rating constraints on category change while applying the new budget. | Passed |
| `test_cheapest_ranking_survives_lenovo_followup` | Retains cheapest-first ranking after a Lenovo follow-up and puts the INR 34,965 match first. | Passed |
| `test_cheapest_request_sorts_by_price` | Orders laptop matches from lowest to highest price for a cheapest request. | Passed |
| `test_cheapest_samsung_and_apple_watches` | Filters to Samsung and Apple watches and orders them by ascending price. | Passed |
| `test_explicit_cheapest_sort_mode` | Applies the explicit cheapest sort mode to matching Dell products. | Passed |
| `test_explicit_rating_sort_mode` | Orders laptop matches by descending rating in rating mode. | Passed |
| `test_laptop_to_mobile_switch` | Switches from laptops to phones, clears the previous budget and returns phone products. | Passed |
| `test_no_match_returns_empty` | Returns an empty match list for Apple laptops below INR 10,000. | Passed |
| `test_watch_query_clears_stale_samsung_brand` | Clears a stale Samsung preference when switching to watches without a brand. | Passed |

### `save_preference` / `get_preferences`

| Test case | Verification | Result |
|---|---|---|
| `test_multi_turn_memory` | Retains laptop context when Dell is supplied in a later turn. | Passed |
| `test_reset_clears_multi_brand_and_ranking` | Clears saved brands and cheapest ranking on reset while applying the next budget. | Passed |

### `respond` / `format_response`

| Test case | Verification | Result |
|---|---|---|
| `test_explicit_brand_survives_category_switch` | The response honors Sony when switching from Dell laptops to Sony headphones. | Passed |
| `test_invalid_rating_is_rejected` | Returns the supported-range validation message for a rating threshold of 50. | Passed |
| `test_negative_budget_is_rejected` | Returns the validation message for a negative budget. | Passed |
| `test_ram_request_warns_it_cannot_be_filtered` | A request that mentions RAM still returns laptop results and adds a note that RAM cannot be filtered; requests without RAM get no note. | Passed |

### `load_catalogue`

| Test case | Verification | Result |
|---|---|---|
| `test_catalogue_has_one_thousand_additions` | Confirms the catalogue contains exactly 1,012 products. | Passed |

### `self_test`

| Test case | Verification | Result |
|---|---|---|
| `test_smoke_run_is_repeatable` | Confirms two smoke runs produce identical output with five functional and three edge cases. | Passed |

## Functions Without Dedicated Tests

`run_cli` has no dedicated unit test. `init_database` runs during test setup, and `record_turn` is exercised indirectly through `respond`, but neither has a dedicated assertion for its full behavior. The Streamlit page's styling and layout are not covered by this suite.
