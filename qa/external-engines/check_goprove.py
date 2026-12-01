"""Positive fixture findings and source acceptance have different contracts."""
import re
import sys
from pathlib import Path

def accepted(arm, code, text):
    expected = {"fixture": (1, "2", "3"), "source": (0, "0", "0")}.get(arm)
    summaries = re.findall(r"^ Summary: (\d+) bugs, (\d+) warnings\.$", text, re.MULTILINE)
    return expected is not None and code == expected[0] and summaries == [expected[1:]]

if __name__ == "__main__":
    arm, code, path = sys.argv[1:]
    if not accepted(arm, int(code), Path(path).read_text()):
        raise SystemExit(f"GoProve {arm}: unexpected exit or findings")
    print(f"GoProve {arm}: expected outcome verified")
