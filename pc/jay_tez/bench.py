"""Speed bench — JAY PC TEZ kitna tez hai, naap kar dikhao.

Teen cheezein naapi jati hain (sab local, is machine par asal naap):
  1. Parser: boli hui baat -> Action kitni dair mein
  2. Plan:   Action -> chalane ke steps ki list kitni dair mein
  3. Fuzzy:  ghalat likha app naam ("chrme") sahi app se milana

Skydive jaisay cloud-vision loop se muqabla ANDAAZA hai — woh number
naapa nahi gaya, sirf samjhane ke liye hai ke screenshot bhej kar cloud
jawab ka intezaar seconds mein hota hai, local parser microseconds mein.
Table mein ye saaf likha aata hai.

Chalao:  python -m jay_tez.bench [--iterations 20000] [--json]
Sirf stdlib.
"""
from __future__ import annotations

import argparse
import difflib
import json
import statistics
import time
from typing import Dict, List, Sequence

SAMPLE_COMMANDS = [
    "chrome kholo",
    "youtube par imou camera search karo",
    "send par click karo",
    "likho assalam o alaikum",
    "neeche scroll karo",
    "volume up",
    "enter",
    "ruko",
    "whatsapp kholo",
    "screenshot",
]
SAMPLE_TYPOS = ["chrme", "notpad", "calculater", "whatsap", "exploror", "youtub"]


# ---------------------------------------------------------------------------
# Naapne ke auzaar
# ---------------------------------------------------------------------------

def _stats(samples_us: List[float]) -> Dict[str, float]:
    ordered = sorted(samples_us)
    return {
        "mean_us": statistics.fmean(ordered),
        "median_us": statistics.median(ordered),
        "p95_us": ordered[min(len(ordered) - 1, int(len(ordered) * 0.95))],
        "min_us": ordered[0],
    }


def _time_batches(fn, items: Sequence, iterations: int) -> Dict[str, float]:
    """fn ko items par baari baari chalao; har batch ka per-call waqt naapo."""
    batches = 10
    per_batch = max(1, iterations // batches)
    samples: List[float] = []
    for _ in range(batches):
        start = time.perf_counter()
        for i in range(per_batch):
            fn(items[i % len(items)])
        elapsed = time.perf_counter() - start
        samples.append(elapsed / per_batch * 1e6)  # microseconds per call
    return _stats(samples)


# ---------------------------------------------------------------------------
# 1) Parser  2) Plan  3) Fuzzy app match
# ---------------------------------------------------------------------------

def time_parser(commands: Sequence[str] = SAMPLE_COMMANDS,
                iterations: int = 20000) -> Dict[str, float]:
    from .parser import parse  # lazy: bench import halka rahe
    for cmd in commands:  # warm-up (pehli dafa ka kharcha naap se bahar)
        parse(cmd)
    return _time_batches(parse, list(commands), iterations)


def build_plan(action) -> List[str]:
    """Action -> chalane ke steps. Executor jo karega us ka naksha;
    bench isay naapta hai taake 'plan banana' ka kharcha bhi saamne ho."""
    kind, target = action.kind, action.target
    plans = {
        "open_app": [f"app chalao: {target}"],
        "open_url": [f"browser mein kholo: {target}"],
        "search": [f"search kholo: {target}"],
        "click_text": [f"UIA se '{target}' dhoondo", "invoke/click karo",
                       "na mile to OCR fallback"],
        "type": [f"likho: {target}"],
        "key": [f"key dabao: {target}"],
        "scroll": [f"scroll {target}"],
        "system": [f"system: {target}"],
        "stop": ["ruk jao"],
        "unknown": ["vision fallback ko bhejo"],
    }
    return plans.get(kind, [f"{kind}: {target}"])


def time_plan(commands: Sequence[str] = SAMPLE_COMMANDS,
              iterations: int = 20000) -> Dict[str, float]:
    """Parse + plan dono mila kar (bolne ke baad faisla tayyar honay tak)."""
    from .parser import parse
    for cmd in commands:
        build_plan(parse(cmd))
    return _time_batches(lambda c: build_plan(parse(c)),
                         list(commands), iterations)


def fuzzy_match(name: str, candidates: Sequence[str]) -> str:
    """Ghalat likha naam sab se qareebi sahi naam se milao (difflib)."""
    found = difflib.get_close_matches(name.lower(), list(candidates),
                                      n=1, cutoff=0.5)
    return found[0] if found else name


def time_fuzzy(typos: Sequence[str] = SAMPLE_TYPOS,
               iterations: int = 5000) -> Dict[str, float]:
    try:
        from .parser import APPS
        candidates = list(APPS)
    except Exception:
        candidates = ["chrome", "notepad", "calculator", "whatsapp",
                      "explorer", "youtube"]
    for typo in typos:
        fuzzy_match(typo, candidates)
    return _time_batches(lambda t: fuzzy_match(t, candidates),
                         list(typos), iterations)


# ---------------------------------------------------------------------------
# Muqabla table (cloud wala hissa ANDAAZA hai)
# ---------------------------------------------------------------------------

# ANDAAZA: cloud-vision loop ke aam hisse. Ye number is machine par NAAPE
# NAHI gaye — sirf tartib (seconds banam microseconds) samjhane ke liye hain.
CLOUD_ESTIMATE = [
    ("Screenshot lena + bhejna", "0.2 - 1 sec"),
    ("Cloud vision model ka jawab", "1 - 5 sec"),
    ("Har click ke liye yehi loop dobara", "har step par seconds"),
]


def run_bench(iterations: int = 20000) -> Dict[str, Dict[str, float]]:
    return {
        "parser": time_parser(iterations=iterations),
        "parse+plan": time_plan(iterations=iterations),
        "fuzzy_app_match": time_fuzzy(iterations=max(1000, iterations // 4)),
    }


def format_table(results: Dict[str, Dict[str, float]]) -> str:
    lines = [
        "JAY PC TEZ — speed bench (is machine par asal naap)",
        "=" * 64,
        f"{'Kaam':<28}{'mean':>12}{'median':>12}{'p95':>12}",
        "-" * 64,
    ]
    labels = {
        "parser": "Command samajhna (parser)",
        "parse+plan": "Parse + plan banana",
        "fuzzy_app_match": "App naam fuzzy match",
    }
    for key, stats in results.items():
        lines.append(
            f"{labels.get(key, key):<28}"
            f"{stats['mean_us']:>9.1f} us"
            f"{stats['median_us']:>9.1f} us"
            f"{stats['p95_us']:>9.1f} us")
    lines += [
        "",
        "Skydive jaisa cloud-vision loop — ANDAAZA (naapa nahi gaya):",
        "-" * 64,
    ]
    for step, guess in CLOUD_ESTIMATE:
        lines.append(f"{step:<44}{guess:>20}")
    lines += [
        "-" * 64,
        "Matlab: roz ke known commands mein faisla microseconds mein local",
        "ho jata hai; cloud loop mein har step par screenshot + network +",
        "model ka intezaar hota hai (andaaza seconds). Mushkil/naye screen",
        "kaam mein cloud vision ab bhi taqatwar hai — wahan ye system",
        "fallback use karega. Upar ke cloud number andaaza hain, waada nahi.",
    ]
    return "\n".join(lines)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="JAY PC TEZ speed bench")
    ap.add_argument("--iterations", type=int, default=20000)
    ap.add_argument("--json", action="store_true", help="natija JSON mein do")
    args = ap.parse_args(argv)
    results = run_bench(iterations=args.iterations)
    if args.json:
        print(json.dumps(results, indent=2))
    else:
        print(format_table(results))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
