#!/usr/bin/env python3
"""מדידת סגנון כתיבה בעברית. ספרייה תקנית בלבד, בלי רשת.

שימוש:
  python measure_he.py CORPUS.txt              פרופיל של הכותב
  python measure_he.py CORPUS.txt SAMPLE.txt   + במה הדוגמה שונה ממנו

הרעיון לקוח מ-github.com/xatuke/mimic (רישיון MIT); הקוד נכתב מחדש לעברית.
"""
import re
import sys
from collections import Counter

NIKUD = re.compile(r"[֑-ׇֽֿׁׂׅׄ]")
# מילה עברית או לועזית, כולל גרש וגרשיים בתוך המילה (רמב"ם, ג'מיני)
WORD = re.compile(r"[א-תA-Za-z]+(?:[\"'׳״][א-תA-Za-z]+)*['׳]?")
SENT_END = re.compile(r"(?:[.!?]+(?=\s|$))|\n+")

FUNCTION_WORDS = """של את על אל עם מן אם או כי גם רק כל לא כן אין יש זה זו זאת אלה הוא היא הם הן אני אתה
אנחנו אתם מה מי איך למה כמו אבל אך אז כבר עוד מאוד קצת ממש פשוט בעצם כאילו אולי כנראה לגבי בגלל כדי
אחרי לפני בלי בין עד שוב פה שם כאן עכשיו היה יהיה צריך אפשר יכול רוצה לי לך לו לה לנו להם שלי שלך
ב"ה בס"ד בעז"ה אי"ה""".split()

OPENERS = {"אבל", "אז", "גם", "רק", "כי", "אלא", "ואז", "וגם", "אגב", "בקיצור", "דרך", "אם", "אך", "ואם", "ולכן", "לכן"}

PUNCT = [",", ".", "!", "?", ":", ";", "...", "(", "-", "–", "—", "\n\n"]


def clean(text):
    return NIKUD.sub("", text.replace("\r\n", "\n")).replace("־", "-")


def words(text):
    return [w.lower() for w in WORD.findall(text)]


def profile(text):
    text = clean(text)
    all_words = words(text)
    n = max(1, len(all_words))
    counts = Counter(all_words)
    sentences = [words(s) for s in SENT_END.split(text)]
    sentences = [s for s in sentences if s]
    lengths = [len(s) for s in sentences] or [0]
    mean = sum(lengths) / len(lengths)
    std = (sum((x - mean) ** 2 for x in lengths) / len(lengths)) ** 0.5
    openers = Counter(s[0] for s in sentences)
    connective = sum(c for w, c in openers.items() if w in OPENERS or (w.startswith("ו") and len(w) > 2))
    return {
        "n_words": len(all_words),
        "mean": mean,
        "std": std,
        # עושר אוצר מילים בחלונות של 100 מילים, כדי שאפשר להשוות טקסטים באורך שונה
        "richness": richness(all_words),
        "fw": {w: counts[w] / n * 100 for w in FUNCTION_WORDS},
        "prefix": {p: sum(c for w, c in counts.items() if w.startswith(p) and len(w) > 3) / n * 100
                   for p in ("ו", "ש", "כש")},
        "punct": {p: text.count(p) / n * 100 for p in PUNCT},
        "openers": openers,
        "connective": connective / max(1, len(sentences)) * 100,
    }


def richness(all_words, size=100):
    chunks = [all_words[i:i + size] for i in range(0, len(all_words) - size + 1, size)] or [all_words]
    return sum(len(set(c)) / max(1, len(c)) for c in chunks) / len(chunks)


def label(p):
    return "שורה ריקה" if p == "\n\n" else p


def show(name, p):
    top = sorted(p["fw"].items(), key=lambda kv: -kv[1])[:15]
    print(f"[{name}] מילים: {p['n_words']}")
    print(f"  אורך משפט: ממוצע {p['mean']:.1f}, פיזור {p['std']:.1f}")
    print(f"  גיוון מילים (לכל 100): {p['richness']:.2f}")
    print("  מילות תפקיד (ל-100 מילים): " + "  ".join(f"{k}={v:.1f}" for k, v in top if v))
    print("  מילים שמתחילות ב (ל-100, קירוב): " + "  ".join(f"{k}={v:.1f}" for k, v in p["prefix"].items()))
    print("  פיסוק (ל-100 מילים): " + "  ".join(f"{label(k)} = {v:.1f};" for k, v in p["punct"].items() if v))
    print("  פתיחות משפט: " + "  ".join(f"{k}={v}" for k, v in p["openers"].most_common(10)))
    print(f"  משפטים שנפתחים בחיבור: {p['connective']:.0f}%")


def compare(author, sample):
    print("\n=== מה לשנות בדוגמה ===")
    diff = author["mean"] - sample["mean"]
    verdict = "לקצר" if diff < -1.5 else "להאריך" if diff > 1.5 else "תקין"
    print(f"  אורך משפט: {sample['mean']:.1f} מול יעד {author['mean']:.1f} - {verdict}")
    gaps = sorted(((author["fw"][w] - sample["fw"][w], w) for w in FUNCTION_WORDS), key=lambda x: -abs(x[0]))
    print("  להשתמש יותר: " + ", ".join([w for d, w in gaps if d > 0.5][:8]))
    print("  להשתמש פחות: " + ", ".join([w for d, w in gaps if d < -0.5][:8]))
    for p in PUNCT:
        d = author["punct"][p] - sample["punct"][p]
        if abs(d) > 1:
            print(f"  {label(p)} : {'יותר' if d > 0 else 'פחות'} (יעד {author['punct'][p]:.1f}, יש {sample['punct'][p]:.1f})")


def read(path):
    with open(path, encoding="utf-8-sig") as f:
        return f.read()


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 1
    author = profile(read(argv[1]))
    if not author["n_words"]:
        print("לא נמצאו מילים בקובץ.")
        return 1
    show("הכותב", author)
    if author["n_words"] < 2000:
        print(f"  אזהרה: רק {author['n_words']} מילים. מתחת ל-2000 המספרים לא יציבים.")
    if len(argv) > 2:
        sample = profile(read(argv[2]))
        print()
        show("הדוגמה", sample)
        compare(author, sample)
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv))
