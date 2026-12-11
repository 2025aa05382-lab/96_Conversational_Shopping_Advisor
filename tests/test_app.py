import io
import json
import tempfile
import unittest
import uuid
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock
import sys

SRC_DIR = Path(__file__).resolve().parent.parent / "src"
sys.path.insert(0, str(SRC_DIR))

import app

try:
    from streamlit.testing.v1 import AppTest
except ImportError:  # Streamlit is only needed for the web interface tests.
    AppTest = None

DEFAULT_PREFERENCES = {
    "category": None, "max_price": None, "min_price": None, "brand": None,
    "brands": None, "min_rating": None, "ranking_mode": "rating",
}


def unique_session(name):
    return "unit-" + name + "-" + uuid.uuid4().hex


class ShoppingAdvisorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original_db_path = app.DB_PATH
        cls.temp_db_directory = tempfile.TemporaryDirectory()
        app.DB_PATH = Path(cls.temp_db_directory.name) / "shopping.db"
        app.init_database()

    @classmethod
    def tearDownClass(cls):
        app.DB_PATH = cls.original_db_path
        cls.temp_db_directory.cleanup()

    def test_budget_filter(self):
        preferences, matches = app.filter_catalogue("Find a laptop under 60000", "unit-budget")
        self.assertEqual(preferences["category"], "laptop")
        self.assertLessEqual(preferences["max_price"], 60000)
        self.assertTrue(all(product["price"] <= 60000 for product in matches))

    def test_brand_filter(self):
        preferences, matches = app.filter_catalogue("I prefer Dell", "unit-brand")
        self.assertEqual(preferences["brand"], "dell")
        self.assertTrue(all(product["brand"] == "dell" for product in matches))

    def test_reset_clears_multi_brand_and_ranking(self):
        app.respond("unit-r2-reset", "Find the cheapest Samsung and Apple watches")
        app.save_preference("unit-r2-reset", {
            "category": None,
            "max_price": None,
            "brand": None,
            "brands": None,
            "min_price": None,
            "min_rating": None,
            "ranking_mode": "rating",
        })
        preferences, matches = app.filter_catalogue("Under 60000", "unit-r2-reset")
        self.assertIsNone(preferences["brands"])
        self.assertIsNone(preferences["brand"])
        self.assertEqual(preferences["ranking_mode"], "rating")
        self.assertTrue(all(product["price"] <= 60000 for product in matches))

    def test_cheapest_ranking_survives_lenovo_followup(self):
        app.respond("unit-r3-ranking", "Find the cheapest laptop")
        preferences, matches = app.filter_catalogue("I prefer Lenovo", "unit-r3-ranking")
        self.assertEqual(preferences["ranking_mode"], "cheapest")
        self.assertEqual(preferences["brand"], "lenovo")
        prices = [product["price"] for product in matches]
        self.assertEqual(prices, sorted(prices))
        self.assertEqual(matches[0]["price"], 34965)

    def test_watch_query_clears_stale_samsung_brand(self):
        app.respond("unit-stale-watch-brand", "I prefer Samsung")
        preferences, matches = app.filter_catalogue("Find watches", "unit-stale-watch-brand")
        self.assertEqual(preferences["category"], "watch")
        self.assertIsNone(preferences["brand"])
        self.assertTrue(all(product["category"] == "watch" for product in matches))

    def test_cheapest_samsung_and_apple_watches(self):
        preferences, matches = app.filter_catalogue("Find the cheapest Samsung and Apple watches", "unit-multi-brand-watches")
        self.assertEqual(preferences["category"], "watch")
        self.assertEqual(set(preferences["brands"]), {"samsung", "apple"})
        self.assertTrue(all(product["category"] == "watch" for product in matches))
        self.assertTrue(all(product["brand"] in {"samsung", "apple"} for product in matches))
        prices = [product["price"] for product in matches]
        self.assertEqual(prices, sorted(prices))

    def test_minimum_price_filter(self):
        preferences, matches = app.filter_catalogue("Find a laptop above 30000", "unit-min-price")
        self.assertEqual(preferences["min_price"], 30000)
        self.assertTrue(all(product["category"] == "laptop" for product in matches))
        self.assertTrue(all(product["price"] >= 30000 for product in matches))

    def test_price_above_filter(self):
        preferences, matches = app.filter_catalogue("Find phones above 30000", "unit-phone-above")
        self.assertEqual(preferences["min_price"], 30000)
        self.assertTrue(all(product["category"] == "phone" for product in matches))
        self.assertTrue(all(product["price"] >= 30000 for product in matches))

    def test_price_at_least_filter(self):
        preferences, matches = app.filter_catalogue("Show phones priced at least 30000", "unit-price-at-least")
        self.assertEqual(preferences["min_price"], 30000)

    def test_plural_category_filter(self):
        preferences, matches = app.filter_catalogue("Find the best headphones", "unit-plural-category")
        self.assertEqual(preferences["category"], "headphones")
        self.assertTrue(all(product["category"] == "headphones" for product in matches))

    def test_explicit_rating_sort_mode(self):
        preferences, matches = app.filter_catalogue("Find laptops", "unit-rating-mode", "rating")
        ratings = [product["rating"] for product in matches]
        self.assertEqual(ratings, sorted(ratings, reverse=True))

    def test_rating_at_least_does_not_create_minimum_price(self):
        preferences, matches = app.filter_catalogue("Show rating at least 4.5", "unit-rating-no-price")
        self.assertIsNone(preferences["min_price"])
        self.assertEqual(preferences["min_rating"], 4.5)

    def test_rating_filter(self):
        preferences, matches = app.filter_catalogue("Show rating at least 4.5", "unit-rating")
        self.assertEqual(preferences["min_rating"], 4.5)
        self.assertTrue(all(product["rating"] >= 4.5 for product in matches))

    def test_multi_turn_memory(self):
        app.save_preference("unit-memory", {"category": "laptop", "max_price": 60000})
        preferences, matches = app.filter_catalogue("I prefer Dell", "unit-memory")
        self.assertEqual(preferences["category"], "laptop")
        self.assertEqual(preferences["brand"], "dell")
        self.assertTrue(all(product["category"] == "laptop" for product in matches))

    def test_same_category_followup_preserves_constraints(self):
        session_id = "unit-same-category-followup"
        app.respond(session_id, "Find a laptop under 60000")
        app.respond(session_id, "I prefer Dell")
        preferences, matches = app.filter_catalogue(
            "Show laptops with rating at least 4.5", session_id
        )
        self.assertEqual(preferences["category"], "laptop")
        self.assertEqual(preferences["brand"], "dell")
        self.assertEqual(preferences["max_price"], 60000)
        self.assertEqual(preferences["min_rating"], 4.5)
        self.assertTrue(matches)
        self.assertTrue(all(product["category"] == "laptop" for product in matches))
        self.assertTrue(all(product["brand"] == "dell" for product in matches))
        self.assertTrue(all(product["price"] <= 60000 for product in matches))
        self.assertTrue(all(product["rating"] >= 4.5 for product in matches))

    def test_laptop_to_mobile_switch(self):
        app.respond("unit-laptop-mobile", "Find laptops under 60000")
        preferences, matches = app.filter_catalogue("Find cheapest mobile", "unit-laptop-mobile")
        self.assertEqual(preferences["category"], "phone")
        self.assertIsNone(preferences["max_price"])
        self.assertTrue(all(product["category"] == "phone" for product in matches))

    def test_category_change_clears_old_constraints(self):
        app.respond("unit-category-reset", "Find laptops under 60000")
        app.respond("unit-category-reset", "I prefer Dell")
        app.respond("unit-category-reset", "Only options rated at least 4.5")
        preferences, matches = app.filter_catalogue("Find headphones below 5000", "unit-category-reset")
        self.assertEqual(preferences["category"], "headphones")
        self.assertIsNone(preferences["brand"])
        self.assertIsNone(preferences["min_rating"])
        self.assertEqual(preferences["max_price"], 5000)

    def test_category_change(self):
        preferences, matches = app.filter_catalogue("Find headphones below 5000", "unit-change")
        self.assertEqual(preferences["category"], "headphones")
        self.assertTrue(all(product["category"] == "headphones" for product in matches))

    def test_no_match_returns_empty(self):
        preferences, matches = app.filter_catalogue("Find Apple laptops below 10000", "unit-none")
        self.assertEqual(matches, [])

    def test_explicit_brand_survives_category_switch(self):
        app.respond("unit-brand-switch", "Find a laptop under 60000")
        app.respond("unit-brand-switch", "I prefer Dell")
        response = app.respond("unit-brand-switch", "Find Sony headphones under 5000")
        self.assertIn("brand sony", response)
        self.assertIn("sony WH-CH520", response)
        self.assertNotIn("boAt", response)

    def test_cheapest_request_sorts_by_price(self):
        preferences, matches = app.filter_catalogue("Find the cheapest laptop under 60000", "unit-cheapest")
        prices = [product["price"] for product in matches]
        self.assertEqual(prices, sorted(prices))

    def test_explicit_cheapest_sort_mode(self):
        preferences, matches = app.filter_catalogue("I prefer Dell", "unit-cheapest-mode", "cheapest")
        prices = [product["price"] for product in matches]
        self.assertEqual(prices, sorted(prices))

    def test_catalogue_has_one_thousand_additions(self):
        catalogue = app.load_catalogue()
        self.assertEqual(len(catalogue), 1012)

    def test_invalid_rating_is_rejected(self):
        response = app.respond("unit-invalid-rating", "Find laptops with rating at least 50")
        self.assertIn("rating must be between 1 and 5", response)

    def test_unsupported_category_keeps_saved_preferences(self):
        session_id = unique_session("unsupported-saved")
        app.respond(session_id, "Find Apple earbuds under 30000")
        saved = app.get_preferences(session_id)
        response = app.respond(session_id, "find water bottle under 60000")
        self.assertIn('can\'t search for "water bottle"', response)
        self.assertNotIn("Top matches", response)
        self.assertEqual(app.get_preferences(session_id), saved)
        self.assertEqual(saved["category"], "earbuds")
        self.assertEqual(saved["brand"], "apple")
        self.assertEqual(saved["max_price"], 30000)

    def test_unsupported_category_fresh_session(self):
        session_id = unique_session("unsupported-fresh")
        response = app.respond(session_id, "find water bottle under 60000")
        self.assertIn('can\'t search for "water bottle"', response)
        self.assertNotIn("Top matches", response)
        self.assertEqual(app.get_preferences(session_id), DEFAULT_PREFERENCES)

    def test_follow_up_wording_is_not_rejected_as_unsupported(self):
        for text in ("I prefer Dell", "Only options rated at least 4.5", "under 50000",
                     "Show me cheaper ones", "What about Samsung?", "Start over"):
            with self.subTest(text=text):
                app.parse_request(text)

    def test_rupee_symbol_and_rs_budgets_are_parsed(self):
        for text in ("Find a laptop under \u20b960,000", "Find a laptop under Rs 60000",
                     "Find a laptop below INR 60,000"):
            with self.subTest(text=text):
                preferences, matches = app.filter_catalogue(text, unique_session("rupee"))
                self.assertEqual(preferences["max_price"], 60000)
                self.assertTrue(matches)
                self.assertTrue(all(product["price"] <= 60000 for product in matches))

    def test_rating_above_does_not_create_minimum_price(self):
        preferences, matches = app.filter_catalogue("Find laptops with rating above 4.5", unique_session("rating-above"))
        self.assertEqual(preferences["category"], "laptop")
        self.assertEqual(preferences["min_rating"], 4.5)
        self.assertIsNone(preferences["min_price"])
        self.assertTrue(matches)
        self.assertTrue(all(product["rating"] >= 4.5 for product in matches))

    def test_top_rated_with_budget_is_not_read_as_a_rating(self):
        self.assertEqual(app.parse_request("Show top rated laptops under 60000"),
                         {"category": "laptop", "max_price": 60000.0})

    def test_ram_request_warns_it_cannot_be_filtered(self):
        response = app.respond("unit-ram-warning", "Find a laptop with 16 GB RAM under 60000")
        self.assertIn("RAM cannot be filtered", response)
        self.assertIn("category laptop", response)
        self.assertIsNone(app.unsupported_note("Find a laptop under 60000"))

    def test_negative_budget_is_rejected(self):
        response = app.respond("unit-negative-budget", "Find headphones under -500")
        self.assertIn("budget cannot be negative", response)

    def test_smoke_run_is_repeatable(self):
        output_runs = []
        for _ in range(2):
            output = io.StringIO()
            with redirect_stdout(output):
                app.self_test()
            output_runs.append(output.getvalue())
        self.assertEqual(output_runs[0], output_runs[1])
        rows = [json.loads(line) for line in output_runs[0].splitlines()]
        self.assertEqual(len(rows), 8)
        self.assertEqual(sum(row["type"] == "functional" for row in rows), 5)
        self.assertEqual(sum(row["type"] == "edge" for row in rows), 3)
        self.assertIn("laptop", rows[3]["actual"])
        self.assertIn("sony WH-CH520", rows[4]["actual"])
        self.assertIn("No catalogue items", rows[5]["actual"])


@unittest.skipIf(AppTest is None, "streamlit is not installed")
class StreamlitRejectedInputTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original_db_path = app.DB_PATH
        cls.temp_db_directory = tempfile.TemporaryDirectory()
        app.DB_PATH = Path(cls.temp_db_directory.name) / "ui.db"
        app.init_database()
        # AppTest replays the clicked button on every rerun, so st.rerun() is a no-op here.
        cls.rerun_patch = mock.patch("streamlit.rerun")
        cls.rerun_patch.start()

    @classmethod
    def tearDownClass(cls):
        cls.rerun_patch.stop()
        app.DB_PATH = cls.original_db_path
        cls.temp_db_directory.cleanup()

    def open_app(self):
        at = AppTest.from_file(str(SRC_DIR / "streamlit_app.py"), default_timeout=30)
        at.run()
        return at

    def search(self, at, text):
        at.text_input[0].set_value(text)
        at.button[[button.label for button in at.button].index("Search")].click()
        at.run()
        self.assertFalse(at.exception, [error.value for error in at.exception])

    def check_rejected(self, valid_search, rejected_search, expected_text):
        at = self.open_app()
        self.search(at, rejected_search)
        state = at.session_state
        self.assertIn(expected_text, state["messages"][-1]["content"])
        self.assertNotIn("No catalogue items", state["messages"][-1]["content"])
        self.assertEqual(state["matches"], [])
        self.assertIsNone(state["active_preferences"])
        self.assertEqual(app.get_preferences(state["session_id"]), DEFAULT_PREFERENCES)

        at = self.open_app()
        self.search(at, valid_search)
        state = at.session_state
        cards = list(state["matches"])
        shown_preferences = dict(state["active_preferences"])
        saved_preferences = app.get_preferences(state["session_id"])
        self.assertTrue(cards)
        self.search(at, rejected_search)
        self.assertIn(expected_text, state["messages"][-1]["content"])
        self.assertNotIn("No catalogue items", state["messages"][-1]["content"])
        self.assertEqual(state["matches"], cards)
        self.assertEqual(state["active_preferences"], shown_preferences)
        self.assertEqual(app.get_preferences(state["session_id"]), saved_preferences)

    def test_negative_budget_message_is_shown(self):
        self.check_rejected("Find a laptop under 60000", "Find headphones under -500", "budget cannot be negative")

    def test_invalid_rating_message_is_shown(self):
        self.check_rejected("Find a laptop under 60000", "Find laptops with rating at least 50", "rating must be between 1 and 5")

    def test_unsupported_category_message_is_shown(self):
        self.check_rejected("Find Apple earbuds under 30000", "find water bottle under 60000", "can't search for \"water bottle\"")


if __name__ == "__main__":
    unittest.main(verbosity=2)
