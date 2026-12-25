"""Build docs/data/words.json, the spell-check dictionary for the web app.

Words are listed most common first, so a word's position is its rank.
Source 1: pyspellchecker's English list (the one CapCode.py uses).
Source 2: Australian and British spellings from the npm package
wordlist-english (SCOWL), because source 1 lacks "colour", "metre", "kerb"...

Usage: python tools/build_words.py EN_JSON_GZ WORDLIST_ENGLISH_DIR
"""
import gzip
import json
import re
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "docs" / "data" / "words.json"

# How a British/Australian spelling maps back to the American one.
TO_AMERICAN = [
    (r"our", "or"), (r"re(s?)$", r"er\1"), (r"red$", "ered"),
    (r"is(e|ed|es|er|ers|ing|ation|ations)$", r"iz\1"),
    (r"ys(e|ed|es|er|ers|ing)$", r"yz\1"), (r"ll(ed|er|ers|ing)$", r"l\1"),
    (r"ogue", "og"), (r"amme", "am"), (r"ae|oe", "e"), (r"ence(s?)$", r"ense\1"),
    (r"minium", "minum"), (r"grey", "gray"), (r"tyre", "tire"), (r"kerb", "curb"),
]
BASE = 400  # frequency for an added word with no American twin


def main(en_path, scowl_dir):
    freq = json.load(gzip.open(en_path))
    added = {}
    for path in sorted(Path(scowl_dir).glob("*-words-*.json")):
        if path.name.split("-")[0] not in ("australian", "british"):
            continue
        for word in json.loads(path.read_text("utf-8")):
            if not re.fullmatch(r"[a-z]+(?:'[a-z]+)?", word) or word in freq:
                continue
            twins = [re.sub(a, b, word) for a, b in TO_AMERICAN]
            best = max((freq.get(t, 0) for t in twins if t != word), default=0)
            # Rank just above the American twin, so "colur" suggests "colour".
            added[word] = best + 1 if best else BASE
    freq.update(added)
    words = sorted(freq, key=lambda w: (-freq[w], w))
    OUT.write_text("[\n" + ",\n".join(json.dumps(w, ensure_ascii=False) for w in words) + "\n]\n", "utf-8")
    print(f"{len(words)} words, {len(added)} added")


if __name__ == "__main__":
    main(*sys.argv[1:])
