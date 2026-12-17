"""Run:  python eval.py v1   (then v2, v3).  Appends the accuracy to results.csv."""
import csv
import json
import os
import sys
import time
from datetime import datetime

from agent import VERSIONS, ask

version = sys.argv[1] if len(sys.argv) > 1 else "v3"
if version not in VERSIONS:
    sys.exit(f"Unknown version {version}. Choose from {list(VERSIONS)}")
if not os.environ.get("GEMINI_API_KEY"):
    sys.exit("GEMINI_API_KEY missing (put it in .env)")

data = json.load(open("eval_set.json", encoding="utf-8"))
correct = 0
for i, item in enumerate(data, 1):
    try:
        answer, _ = ask(item["q"], version)
    except Exception as e:
        answer = f"ERROR: {e}"
    text = answer.lower().replace("\u2019", "'")
    ok = any(k.lower() in text for k in item["any"]) and not any(k.lower() in text for k in item.get("none", []))
    correct += ok
    print(f"{i:2}. {'PASS' if ok else 'FAIL'} | {item['q']}")
    if not ok:
        print("      answer:", answer[:200].replace("\n", " "))
    time.sleep(8)  # stay under free-tier rate limit

accuracy = 100 * correct / len(data)
print(f"\n{version}: {correct}/{len(data)} = {accuracy:.0f}%")

new_file = not os.path.exists("results.csv")
with open("results.csv", "a", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    if new_file:
        w.writerow(["timestamp", "version", "top_k", "prompt", "correct", "total", "accuracy_percent"])
    cfg = VERSIONS[version]
    w.writerow([datetime.now().strftime("%Y-%m-%d %H:%M"), version, cfg["top_k"], cfg["prompt"], correct, len(data), f"{accuracy:.0f}"])
