"""Small dependency-free WER evaluator for Whisper reference transcripts."""
import argparse
import json
import re
import unicodedata
from pathlib import Path

CHAR_MAP = str.maketrans({"ي": "ی", "ى": "ی", "ك": "ک", "ۀ": "ه", "ة": "ه"})

def normalize_text(text: str) -> list[str]:
    text = unicodedata.normalize("NFKC", text or "").translate(CHAR_MAP).lower()
    # Keep letters and digits from Persian, Kurdish and Latin; normalize punctuation to spaces.
    chars = []
    for char in text:
        category = unicodedata.category(char)
        chars.append(char if category[0] in {"L", "N"} else " ")
    return " ".join("".join(chars).split()).split()

def word_error_rate(reference: str, hypothesis: str) -> dict:
    ref, hyp = normalize_text(reference), normalize_text(hypothesis)
    if not ref:
        raise ValueError("Reference transcript must contain at least one word.")
    previous = list(range(len(hyp) + 1))
    for i, ref_word in enumerate(ref, 1):
        current = [i]
        for j, hyp_word in enumerate(hyp, 1):
            current.append(min(
                current[-1] + 1,
                previous[j] + 1,
                previous[j - 1] + (ref_word != hyp_word),
            ))
        previous = current
    errors = previous[-1]
    return {
        "wer": errors / len(ref),
        "errors": errors,
        "reference_words": len(ref),
        "hypothesis_words": len(hyp),
    }

def main():
    parser = argparse.ArgumentParser(description="Calculate Whisper WER from reference/hypothesis text files.")
    parser.add_argument("reference", type=Path)
    parser.add_argument("hypothesis", type=Path)
    args = parser.parse_args()
    result = word_error_rate(args.reference.read_text(encoding="utf-8"),
                             args.hypothesis.read_text(encoding="utf-8"))
    print(json.dumps(result, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
