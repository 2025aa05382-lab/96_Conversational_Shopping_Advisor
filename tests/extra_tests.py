"""Run the additional negative, regression and tool-failure checks and print raw output.

Usage (from the package root): python tests/extra_tests.py > evidence/transcripts_extra.txt
A temporary database is used, so shopping.db is not touched. Nothing is asserted;
the printed output is the evidence recorded in the report.
"""
import json
import pathlib
import sqlite3
import statistics
import sys
import tempfile
import time
import uuid

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))
import app

sys.stdout.reconfigure(encoding="utf-8")
app.DB_PATH = pathlib.Path(tempfile.gettempdir()) / "cnvai_extra_tests.db"
app.init_database()
RESET = {"category": None, "max_price": None, "min_price": None, "brand": None,
         "brands": None, "min_rating": None, "ranking_mode": "rating"}


def run(test_id, title, turns, reset_before=None):
    session_id = test_id.lower() + "-" + uuid.uuid4().hex[:8]
    print("=== " + test_id + " " + title)
    for index, text in enumerate(turns):
        if reset_before == index:
            app.save_preference(session_id, RESET)  # same call as the Start over button
            print("[Start over: saved preferences cleared]")
        print("You: " + text)
        try:
            print(app.respond(session_id, text))
        except Exception as error:  # record crashes instead of hiding them
            print("EXCEPTION " + type(error).__name__ + ": " + str(error))
    print()
    return session_id


print("EXTRA TESTS (python tests/extra_tests.py)")
print()
run("R1", "mobile alias", ["Find laptops under 60000", "Find cheapest mobile"])
run("R2", "multi-brand watches then reset",
    ["Find the cheapest Samsung and Apple watches", "Under 60000"], reset_before=1)
run("R3", "ranking across turns", ["Find the cheapest laptop", "I prefer Lenovo"])
run("E4", "unsupported product", ["Find a refrigerator under 60000"])
run("E5", "misspelled category", ["Find a lapptop under 60000"])
run("F1", "price written as 50k", ["Find a laptop under 50k"])
run("F2", "price range with between", ["Find a laptop between 30000 and 50000"])
run("F3", "negated brand", ["Find a laptop under 60000", "Not Dell"])
run("F4", "cheap without cheapest", ["Show me cheap phones"])

print("=== L5 memory evidence: preferences row after each S1-S3 turn")
memory_session = "memory-" + uuid.uuid4().hex[:8]
for text in ["Find a laptop under 60000", "I prefer Dell", "Only options with rating at least 4.5"]:
    app.respond(memory_session, text)
    print("After: " + text)
    print("  " + json.dumps(app.get_preferences(memory_session)))
conn = sqlite3.connect(app.DB_PATH)
print("conversations rows for this session:")
for role, message in conn.execute(
        "SELECT role, substr(message, 1, 60) FROM conversations WHERE session_id = ? ORDER BY id", (memory_session,)):
    print("  " + role + ": " + message.replace("\n", " | "))
conn.close()
print()

print("=== Latency: 200 turns of respond() on this machine")
timing_session = "timing-" + uuid.uuid4().hex[:8]
durations = []
for _ in range(200):
    start = time.perf_counter()
    app.respond(timing_session, "Find a laptop under 60000")
    durations.append((time.perf_counter() - start) * 1000)
durations.sort()
print("mean %.1f ms, median %.1f ms, p95 %.1f ms, max %.1f ms" % (
    statistics.mean(durations), statistics.median(durations), durations[189], durations[-1]))
print()

app.CATALOG_PATH = pathlib.Path("missing_catalogue.json")
run("F5", "catalogue file missing (tool failure)", ["Find a laptop under 60000"])
