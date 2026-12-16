#!/usr/bin/env python3
"""JAY PC TEZ v1.0 — bara full voice PC control system.

Skydive (OpenAI) / Freefall jaisa kaam, lekin design tez hai: aawaz aur
command dono LOCAL chalte hain, screenshot-cloud loop nahi hai. Bilkul free,
koi 10-minute limit nahi, koi API key nahi.

Usage:
  python main.py --gui                          # control panel
  python main.py --listen                       # voice mode (Vosk model chahiye)
  python main.py --text "chrome kholo"          # ek command
  python main.py --text "chrome kholo phir youtube kholo"   # multi-step plan
  python main.py --plan "chrome kholo phir gmail kholo"     # sirf plan dikhao
  python main.py --macros                       # macros ki list
  python main.py --info                         # PC ka haal
  python main.py --bench                        # speed test
  python main.py --text "..." --dry-run         # kuch asal mein nahi hoga
"""
import argparse

from jay_tez.parser import parse
from jay_tez.executor import Executor


def run_text(text: str, ex: Executor, speak: bool = False) -> str:
    """Ek jumla chalao: safety -> plan (multi-step) -> executor -> memory."""
    from jay_tez.safety import needs_confirmation, classify
    from jay_tez.planner import make_plan

    if needs_confirmation(text):
        q = classify(text).confirmation_question(text)
        return f"CONFIRM chahiye — {q} (asal mein kuch nahi kiya)"

    plan = make_plan(text)
    results = []
    for step in plan.steps:
        results.append(ex.run(step.action))
    out = " | ".join(results)

    try:
        from jay_tez.memory import CommandMemory
        CommandMemory().record(text, plan.steps[0].action.kind if plan.steps else "",
                               success=bool(plan.steps) and plan.all_known)
    except Exception:
        pass
    if speak:
        try:
            from jay_tez.tts import speak as tts_speak
            tts_speak(out)
        except Exception:
            pass
    return out


def main():
    ap = argparse.ArgumentParser(description="JAY PC TEZ — bolne se PC chalao")
    ap.add_argument("--text", help="ek command (multi-step bhi chalega)")
    ap.add_argument("--plan", help="command ka plan dikhao, chalao mat")
    ap.add_argument("--listen", action="store_true", help="voice mode")
    ap.add_argument("--gui", action="store_true", help="control panel kholo")
    ap.add_argument("--macros", action="store_true", help="macros ki list")
    ap.add_argument("--info", action="store_true", help="PC ka haal")
    ap.add_argument("--bench", action="store_true", help="speed test")
    ap.add_argument("--dry-run", action="store_true", help="asal mein kuch mat karo")
    ap.add_argument("--speak", action="store_true", help="jawab bol kar bhi do")
    args = ap.parse_args()
    ex = Executor(dry_run=args.dry_run)

    if args.gui:
        from jay_tez.gui import main as gui_main
        gui_main()
        return
    if args.macros:
        from jay_tez.macros import MacroStore
        store = MacroStore()
        for name in store.list_names():
            print(f"- {name}: {store.describe(name)}")
        return
    if args.info:
        from jay_tez.system_info import report_roman_urdu
        print(report_roman_urdu())
        return
    if args.bench:
        from jay_tez.bench import main as bench_main
        bench_main()
        return
    if args.plan:
        from jay_tez.planner import make_plan
        print(make_plan(args.plan).preview())
        return
    if args.text:
        print(run_text(args.text, ex, speak=args.speak))
        return
    if args.listen:
        from jay_tez.voice import listen
        from jay_tez.scheduler import Scheduler

        def on_due(reminder):
            print("⏰", reminder.text)
            try:
                from jay_tez.tts import speak
                speak(reminder.text)
            except Exception:
                pass

        Scheduler().start(on_due)

        def on_cmd(text):
            print("suna:", text)
            print(run_text(text, ex, speak=args.speak))

        listen(on_cmd)
        return
    ap.print_help()


if __name__ == "__main__":
    main()
