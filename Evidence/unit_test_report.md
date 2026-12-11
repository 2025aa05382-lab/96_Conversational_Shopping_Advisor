# Unit Test Results

## Execution

The submission-local test suite was run from `submission/streamlit-app` against its `app.py` implementation on 2026-12-10.

```powershell
py -m unittest -v test_app
```

**Result:** 25 tests passed, 0 failures, 0 errors (`Ran 25 tests in 3.433s; OK`). Each test below was reported as `ok` by the verbose test run.

## Test Cases

Cases are grouped by the primary application function or behavior they verify. `parse_request` is exercised indirectly through `filter_catalogue` and `respond`; it is not called directly by these tests.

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

### `filter_catalogue`

| Test case | Verification | Result |
|---|---|---|
| `test_category_change` | Applies the headphones category and returns only headphone products. | Passed |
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

### `load_catalogue`

| Test case | Verification | Result |
|---|---|---|
| `test_catalogue_has_one_thousand_additions` | Confirms the catalogue contains exactly 1,012 products. | Passed |

### `self_test`

| Test case | Verification | Result |
|---|---|---|
| `test_smoke_run_is_repeatable` | Confirms two smoke runs produce identical output with five functional and three edge cases. | Passed |

## Functions Without Dedicated Tests

`run_cli` has no dedicated unit test. `init_database` runs during test setup, and `record_turn` is exercised indirectly through `respond`, but neither has a dedicated assertion for its full behavior. The Streamlit UI is not tested by this unit-test suite.
