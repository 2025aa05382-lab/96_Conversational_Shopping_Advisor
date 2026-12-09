import re
import uuid

if __package__:
    from ._root_app import app as shared_app
else:
    from _root_app import app as shared_app

load_catalogue = shared_app.load_catalogue
record_turn = shared_app.record_turn
filter_catalogue = shared_app.filter_catalogue
format_response = shared_app.format_response


def parse_request(text):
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
    max_price_match = re.search(r"(?:under|below|less than|budget)\s*(?:rs\.?|inr\s*)?(-?[0-9][0-9,]*(?:\.\d+)?)", text_lower)
    if max_price_match:
        max_price = float(max_price_match.group(1).replace(',', ''))
        if max_price < 0:
            raise ValueError("budget cannot be negative")
        updates["max_price"] = max_price
    min_price_match = re.search(r"(?:above|over)\s*(?:rs\.?|inr\s*)?(-?[0-9][0-9,]*(?:\.\d+)?)", text_lower)
    if not min_price_match:
        min_price_match = re.search(r"(?:price|priced|cost)\s+(?:at least|above|over)\s*(?:rs\.?|inr\s*)?(-?[0-9][0-9,]*(?:\.\d+)?)", text_lower)
    if min_price_match:
        min_price = float(min_price_match.group(1).replace(',', ''))
        if min_price < 0:
            raise ValueError("price cannot be negative")
        updates["min_price"] = min_price
    brands = sorted({product["brand"] for product in load_catalogue()}, key=len, reverse=True)
    brand_matches = [brand for brand in brands if re.search(r"\b" + re.escape(brand) + r"\b", text_lower)]
    if len(brand_matches) == 1:
        updates["brand"] = brand_matches[0]
        updates["brands"] = None
    elif len(brand_matches) > 1:
        updates["brand"] = None
        updates["brands"] = brand_matches
    rating_match = re.search(r"(?:rating|rated).*?(?:at least|above|over)?\s*([0-9]+(?:\.\d+)?)", text_lower)
    if rating_match:
        min_rating = float(rating_match.group(1))
        if not 1 <= min_rating <= 5:
            raise ValueError("rating must be between 1 and 5")
        updates["min_rating"] = min_rating
    return updates

def respond(session_id, text):
    record_turn(session_id, "user", text)
    try:
        preferences, matches = filter_catalogue(text, session_id)
        response = format_response(preferences, matches)
    except ValueError as error:
        response = "Invalid constraint: " + str(error) + ". Please correct it and try again."
    record_turn(session_id, "assistant", response)
    return response

def run_cli():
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


if __name__ == "__main__":
    shared_app.init_database()
    run_cli()
