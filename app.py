import argparse
import json
import re
import sqlite3
import tempfile
import os
import uuid
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
# Hosted Linux environments may not allow writes beside the application files.
DB_PATH = (
    Path(tempfile.gettempdir()) / "cnvai_shopping.db"
    if os.name != "nt"
    else BASE_DIR / "shopping.db"
)
CATALOG_PATH = BASE_DIR / "catalogue.json"

CURRENCY = r"(?:rs\.?\s*|inr\s*|\u20b9\s*)?"
NUMBER = r"(-?[0-9][0-9,]*(?:\.\d+)?)"
RATING_PATTERN = r"(?:ratings?|rated)(?:\s+(?:of|is|at least|above|over|minimum|min|greater than|more than))*\s*([0-9]+(?:\.\d+)?)"
# The product phrase ends where a price, rating or other constraint begins.
CONSTRAINT_START = r"\b(?:under|below|above|over|less|more|budget|priced?|cost|ratings?|rated|with|within|between|around|upto|at|from|for|that|which|having)\b|[0-9\u20b9]"
IGNORED_WORDS = frozenset("""
    hi hello hey thanks thank ok okay yes no please can could would should you i i'm i'd i'll me my we us
    show find search get buy want need looking look give list suggest recommend prefer like love choose pick
    only just also actually instead a an the some any good great nice best better cheap cheaper cheapest
    lowest least expensive top highest new option options product products item items one ones result
    results something anything other another more similar alternative alternatives available is are be it
    them that this those these to of in on and or but so then now again back go make change switch update
    set keep stay not than brand brands category price cost budget rating stars star ram gb how what
    what's about do does did have has got where when why who let's don't can't it's that's start over
    reset clear everything all
""".split())


class UnsupportedRequestError(ValueError):
    """Raised when a request names a product the catalogue does not contain."""


def init_database():
    """Create the preferences and conversation tables, and upgrade older schemas.

    Each preference row is keyed by a session ID; conversation rows record
    individual user or assistant messages for the CLI and smoke runner.
    """
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS preferences (
            session_id TEXT PRIMARY KEY,
            category TEXT,
            max_price REAL,
            min_price REAL,
            brand TEXT,
            brands TEXT,
            min_rating REAL,
            ranking_mode TEXT DEFAULT 'rating',
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS conversations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT NOT NULL,
            role TEXT NOT NULL,
            message TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
    """)
    # Keep databases created by earlier versions usable when new fields are added.
    preference_columns = {row[1] for row in conn.execute("PRAGMA table_info(preferences)")}
    if "min_price" not in preference_columns:
        conn.execute("ALTER TABLE preferences ADD COLUMN min_price REAL")
    if "brands" not in preference_columns:
        conn.execute("ALTER TABLE preferences ADD COLUMN brands TEXT")
    if "ranking_mode" not in preference_columns:
        conn.execute("ALTER TABLE preferences ADD COLUMN ranking_mode TEXT DEFAULT 'rating'")
    conn.commit()
    conn.close()


def load_catalogue():
    """Read and return the product records from the local JSON catalogue."""
    with CATALOG_PATH.open("r", encoding="utf-8") as file:
        return json.load(file)


def save_preference(session_id, updates):
    """Merge a session's updates into SQLite, creating its preference row if needed.

    Omitted fields keep their previous values; an explicit None clears a field.
    Multiple brands are stored as JSON so they can be restored as a list.
    """
    conn = sqlite3.connect(DB_PATH)
    current = conn.execute("SELECT * FROM preferences WHERE session_id = ?", (session_id,)).fetchone()
    if current:
        fields = dict(zip([column[1] for column in conn.execute("PRAGMA table_info(preferences)")], current))
        for key, value in updates.items():
            fields[key] = value
    else:
        fields = {"session_id": session_id, "category": None, "max_price": None, "min_price": None,
                  "brand": None, "brands": None, "min_rating": None, "ranking_mode": "rating"}
        fields.update(updates)
    conn.execute("""
        INSERT INTO preferences(session_id, category, max_price, min_price, brand, brands, min_rating, ranking_mode)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(session_id) DO UPDATE SET
            category=excluded.category,
            max_price=excluded.max_price,
            min_price=excluded.min_price,
            brand=excluded.brand,
            brands=excluded.brands,
            min_rating=excluded.min_rating,
            ranking_mode=excluded.ranking_mode,
            updated_at=CURRENT_TIMESTAMP
    """, (session_id, fields["category"], fields["max_price"], fields["min_price"], fields["brand"], json.dumps(fields.get("brands")) if fields.get("brands") is not None else None, fields["min_rating"], fields.get("ranking_mode", "rating")))
    conn.commit()
    conn.close()


def get_preferences(session_id):
    """Return saved constraints and ranking mode, or defaults for a new session.

    The returned brands field is a list when multiple brands were saved.
    """
    conn = sqlite3.connect(DB_PATH)
    row = conn.execute("SELECT category, max_price, min_price, brand, brands, min_rating, ranking_mode FROM preferences WHERE session_id = ?", (session_id,)).fetchone()
    conn.close()
    if not row:
        return {"category": None, "max_price": None, "min_price": None, "brand": None, "brands": None, "min_rating": None, "ranking_mode": "rating"}
    preferences = dict(zip(["category", "max_price", "min_price", "brand", "brands", "min_rating", "ranking_mode"], row))
    preferences["brands"] = json.loads(preferences["brands"]) if preferences["brands"] else None
    return preferences


def record_turn(session_id, role, message):
    """Append one CLI or smoke-runner message to the session's SQLite history."""
    conn = sqlite3.connect(DB_PATH)
    conn.execute("INSERT INTO conversations(session_id, role, message) VALUES (?, ?, ?)", (session_id, role, message))
    conn.commit()
    conn.close()


def parse_request(text):
    """Extract supported category, brand, price, and minimum-rating constraints.

    Categories and brands come from the catalogue. Recognized negative prices
    or ratings outside 1 to 5 raise ValueError, and a product name that is not
    a catalogue category raises UnsupportedRequestError before anything is saved.
    """
    text_lower = text.lower()
    updates = {}
    categories = sorted({product["category"] for product in load_catalogue()}, key=len, reverse=True)
    for category in categories:
        aliases = {
            category,
            category + "s",
            category + "es",
            category.replace("-", " "),
            category.replace("-", " ") + "s",
            category.replace("-", " ") + "es",
        }
        if category.endswith("watch"):
            aliases.update({"watches", "watchs"})
        if category == "phone":
            aliases.update({"mobile", "mobiles", "smartphone", "smartphones", "cellphone", "cellphones"})
        if any(re.search(r"\b" + re.escape(alias) + r"\b", text_lower) for alias in aliases):
            updates["category"] = category
            break
    brands = sorted({product["brand"] for product in load_catalogue()}, key=len, reverse=True)
    brand_matches = [brand for brand in brands if re.search(r"\b" + re.escape(brand) + r"\b", text_lower)]
    if "category" not in updates:
        phrase = re.split(CONSTRAINT_START, text_lower, maxsplit=1)[0]
        for brand in brands:
            phrase = re.sub(r"\b" + re.escape(brand) + r"\b", " ", phrase)
        unknown = [word for word in re.findall(r"[a-z]+(?:'[a-z]+)?", phrase) if word not in IGNORED_WORDS]
        if unknown:
            raise UnsupportedRequestError(
                "Sorry, I can't search for \"" + " ".join(unknown) + "\" because it is not in the catalogue. "
                "Supported categories: " + ", ".join(sorted(categories)) + ". Your saved preferences were not changed."
            )
    rating_match = re.search(RATING_PATTERN, text_lower)
    price_text = text_lower
    if rating_match:
        # Keep the rating value from being read as a price.
        price_text = text_lower[:rating_match.start()] + " " + text_lower[rating_match.end():]
    max_price_match = re.search(r"(?:under|below|less than|budget)\s*" + CURRENCY + NUMBER, price_text)
    if max_price_match:
        max_price = float(max_price_match.group(1).replace(',', ''))
        if max_price < 0:
            raise ValueError("budget cannot be negative")
        updates["max_price"] = max_price
    min_price_match = re.search(r"(?:above|over)\s*" + CURRENCY + NUMBER, price_text)
    if not min_price_match:
        min_price_match = re.search(r"(?:price|priced|cost)\s+(?:at least|above|over)\s*" + CURRENCY + NUMBER, price_text)
    if min_price_match:
        min_price = float(min_price_match.group(1).replace(',', ''))
        if min_price < 0:
            raise ValueError("price cannot be negative")
        updates["min_price"] = min_price
    if len(brand_matches) == 1:
        updates["brand"] = brand_matches[0]
        updates["brands"] = None
    elif len(brand_matches) > 1:
        updates["brand"] = None
        updates["brands"] = brand_matches
    if rating_match:
        min_rating = float(rating_match.group(1))
        if not 1 <= min_rating <= 5:
            raise ValueError("rating must be between 1 and 5")
        updates["min_rating"] = min_rating
    return updates


def filter_catalogue(text, session_id, sort_mode=None):
    """Update session preferences and return them with up to five matches.

    Product constraints are applied together. A cheapest request ranks by
    ascending price; otherwise matches default to descending rating. The
    optional sort_mode can request cheapest-first ordering.
    """
    updates = parse_request(text)
    category = updates.get("category")
    if category and category != get_preferences(session_id)["category"]:
        for key in ("brand", "brands", "max_price", "min_price", "min_rating"):
            if key not in updates:
                updates[key] = None
    cheapest_requested = re.search(r"\b(cheapest|lowest[- ]priced|least expensive)\b", text.lower())
    rating_requested = re.search(r"\b(best|top[- ]rated|highest[- ]rated)\b", text.lower())
    if cheapest_requested:
        updates["ranking_mode"] = "cheapest"
    elif rating_requested:
        updates["ranking_mode"] = "rating"
    save_preference(session_id, updates)
    preferences = get_preferences(session_id)
    if updates.get("brands"):
        preferences["brands"] = updates["brands"]
    products = load_catalogue()
    matches = []
    for product in products:
        if preferences["category"] and product["category"] != preferences["category"]:
            continue
        if preferences.get("brands"):
            if product["brand"] not in preferences["brands"]:
                continue
        elif preferences["brand"] and product["brand"] != preferences["brand"]:
            continue
        if preferences["max_price"] is not None and product["price"] > preferences["max_price"]:
            continue
        if preferences["min_price"] is not None and product["price"] < preferences["min_price"]:
            continue
        if preferences["min_rating"] is not None and product["rating"] < preferences["min_rating"]:
            continue
        matches.append(product)
    # Use rating as the default order, with price as the tie-breaker.
    if sort_mode == "cheapest" or preferences.get("ranking_mode") == "cheapest":
        matches.sort(key=lambda item: (item["price"], -item["rating"]))
    else:
        matches.sort(key=lambda item: (item["rating"], -item["price"]), reverse=True)
    return preferences, matches[:5]


def format_response(preferences, matches):
    """Summarize active constraints and products, or explain that none matched."""
    parts = []
    active = []
    if preferences["category"]:
        active.append("category " + preferences["category"])
    if preferences.get("brands"):
        active.append("brands " + " and ".join(preferences["brands"]))
    elif preferences["brand"]:
        active.append("brand " + preferences["brand"])
    if preferences["max_price"] is not None:
        active.append("budget <= INR " + f'{preferences["max_price"]:,.0f}')
    if preferences["min_price"] is not None:
        active.append("price >= INR " + f'{preferences["min_price"]:,.0f}')
    if preferences["min_rating"] is not None:
        active.append("rating >= " + str(preferences["min_rating"]))
    if active:
        parts.append("Preferences: " + ", ".join(active) + ".")
    if not matches:
        parts.append("No catalogue items match all constraints.")
    else:
        parts.append("Top matches:")
        for index, product in enumerate(matches, 1):
            parts.append(f'{index}. {product["brand"]} {product["name"]} - INR {product["price"]:,}; rating {product["rating"]}; {product["details"]}')
    return "\n".join(parts)


def error_response(error):
    """Return the user-facing text for a rejected request."""
    if isinstance(error, UnsupportedRequestError):
        return str(error)
    return "Invalid constraint: " + str(error) + ". Please correct it and try again."


def unsupported_note(text):
    """Return a warning when the request asks for RAM, which the catalogue cannot filter."""
    # Catalogue details are free text, so RAM cannot be matched reliably.
    if re.search(r"\bram\b", text.lower()):
        return "Note: RAM cannot be filtered because the catalogue has no structured RAM data; results ignore the RAM request."
    return None


def respond(session_id, text):
    """Process and log one CLI turn, returning a formatted response or validation error.

    Both the user message and the assistant response are saved in SQLite.
    The Streamlit interface calls the filter and formatter directly instead.
    """
    record_turn(session_id, "user", text)
    try:
        preferences, matches = filter_catalogue(text, session_id)
        response = format_response(preferences, matches)
        note = unsupported_note(text)
        if note:
            response += "\n" + note
    except ValueError as error:
        response = error_response(error)
    record_turn(session_id, "assistant", response)
    return response


def run_cli():
    """Start an interactive conversation with a fresh session until exit or quit."""
    print("Conversational Shopping Advisor (P11)")
    print("Type 'exit' to quit. Example: 'Find a laptop under 60000'.")
    session_id = "cli-" + uuid.uuid4().hex
    while True:
        text = input("You: ").strip()
        if text.lower() in {"exit", "quit"}:
            break
        if text:
            print("Assistant:")
            print(respond(session_id, text))


def self_test():
    """Print expected conditions and actual responses for eight smoke scenarios.

    This function reports output for inspection; it does not assert pass/fail.
    """
    # Keep the first three turns together and give other scenarios fresh sessions.
    run_id = uuid.uuid4().hex
    cases = [
        ("S1 budget search", "Find a laptop under 60000", "all products are laptops priced at or below INR 60,000", "functional"),
        ("S2 preference memory", "I prefer Dell", "the laptop and budget context remains active and results are Dell", "functional"),
        ("S3 rating refinement", "Only options with rating at least 4.5", "results meet the stored laptop, Dell, budget and rating constraints", "functional"),
        ("S4 cheapest ranking", "Find the cheapest laptop under 60000", "the first product is the lowest-priced matching laptop", "functional"),
        ("S5 explicit brand on category switch", "Actually, find Sony headphones below 5000", "category and explicit Sony brand are both applied", "functional"),
        ("E1 no match", "Find Apple laptops below 10000", "no product is returned", "edge"),
        ("E2 invalid rating", "Find laptops with rating at least 50", "a rating range validation message is returned", "edge"),
        ("E3 negative budget", "Find headphones under -500", "a negative budget validation message is returned", "edge"),
    ]
    sessions = {"S1": "smoke-main-" + run_id, "S4": "smoke-cheapest-" + run_id,
                "S5": "smoke-switch-" + run_id, "E1": "smoke-no-match-" + run_id,
                "E2": "smoke-rating-" + run_id, "E3": "smoke-budget-" + run_id}
    for label, text, expected, kind in cases:
        session_id = sessions.get(label[:2], sessions["S1"])
        if label == "S5 explicit brand on category switch":
            respond(session_id, "Find a laptop under 60000")
            respond(session_id, "I prefer Dell")
        actual = respond(session_id, text)
        print(json.dumps({"id": label, "type": kind, "input": text, "expected": expected, "actual": actual}, ensure_ascii=False))


if __name__ == "__main__":
    init_database()
    parser = argparse.ArgumentParser()
    parser.add_argument("--test", action="store_true", help="Run deterministic scenario smoke tests")
    args = parser.parse_args()
    if args.test:
        init_database()
    if args.test:
        self_test()
    else:
        run_cli()
