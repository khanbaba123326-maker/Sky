# JAY PC TEZ v1.0 — bolne se poora PC chalao

OpenAI ke **Skydive** aur **Freefall** jaisa voice PC control — lekin **bara full
system**, **tez design** ke saath, **bilkul free**, Windows par,
**koi 10-minute limit nahi, koi API key nahi, koi paisa nahi.**

> Skydive abhi sirf Mac par hai aur paid Pro plan mangta hai.
> Freefall free mein roz sirf 10 minute deta hai.
> JAY PC TEZ tumhare apne Windows PC par local chalta hai — jitna marzi chalao.

## Tez kyun hai? (asal wajah)

Skydive/Freefall har step par: screen ki tasveer lo → cloud AI ko bhejo →
jawab ka intezaar karo → click karo. Har step par seconds.

JAY PC TEZ ulta karta hai:

1. **Aawaz local** sunta hai (Vosk offline, streaming) — jumla khatam honay ka
   intezaar nahi, known command partial par hi fire ho jata hai.
2. **Command local** samajhta hai — parser **~7 microsecond** mein
   (bench: `python main.py --bench`, asal naap is repo mein hai).
3. **Click seedha** Windows UI Automation se button invoke karta hai —
   screenshot banta hi nahi.
4. Screenshot + OCR sirf fallback hai, jab button naam se na mile.
5. Multi-step plan bhi local banta hai (~9 microsecond).

**Sach wali limit:** bilkul naye/mushkil screen kaam mein cloud vision abhi
taqatwar hai. Wahan ye system fallback use karega. "Har kaam mein Skydive se
tez" ki jhooti guarantee nahi — roz ke known kaamon mein faisla local
microseconds mein hota hai, ye naapa hua sach hai.

## System mein kya kya hai (bara system)

| Hissa | Kaam |
|---|---|
| `jay_tez/voice.py` | Offline streaming aawaz (Vosk), early-fire commands |
| `jay_tez/parser.py` | Roman Urdu + English commands, microseconds mein |
| `jay_tez/planner.py` | Ek jumla = kai steps ("chrome kholo phir gmail kholo") |
| `jay_tez/executor.py` | UIA click → OCR fallback, keys, type, scroll |
| `jay_tez/apps.py` | 130 apps ki list + galat spelling par fuzzy match |
| `jay_tez/browser_ops.py` | Google/YouTube/Daraz/Amazon/Maps search, WhatsApp Web, Gmail compose, translate |
| `jay_tez/files_ops.py` | Folder kholo, file dhoondo, copy/move (confirm ke saath) |
| `jay_tez/windows_mgr.py` | Window switch/snap/desktop/virtual desktop (29 actions) |
| `jay_tez/media.py` | Play/pause, gana next, volume %, brightness, screenshot |
| `jay_tez/system_info.py` | PC ka haal: CPU, RAM, disk, battery, uptime |
| `jay_tez/macros.py` | Tayyar kaam ek command mein (subah-ka-kaam, dukaan-check…) |
| `jay_tez/scheduler.py` | Reminder: "10 minute baad yaad dilao", "roz subah 9 baje" |
| `jay_tez/memory.py` | History, "phir se karo", aksar walay commands seekhna |
| `jay_tez/safety.py` | Khatarnak kaam (delete/shutdown/payment) par pehle confirmation |
| `jay_tez/tts.py` | Bol kar jawab (Windows SAPI, free) |
| `jay_tez/gui.py` | Control panel: bara mic button, macros, history |
| `jay_tez/plugins.py` | Apni commands khud jodo (`plugins/` folder) |
| `jay_tez/config.py` | Settings: language, wake word, speed mode, safety |
| `jay_tez/bench.py` | Speed ka asal naap + cloud loop se muqabla |

125 tests hain (`python -m unittest discover tests`), GitHub Actions par
har push par khud chalte hain.

## PC par chalana (Windows)

1. Python install karo (python.org — "Add to PATH" tick karna).
2. `install-windows.bat` double-click karo (ek dafa; ~40MB free voice model).
3. `run.bat` chalao aur bolo: **"chrome kholo"**
   Ya control panel ke liye: `python main.py --gui`

## Commands (misaalein — poori list `docs/COMMANDS.md`)

- `chrome kholo` · `whatsapp kholo` · `capcut kholo` · `open notepad`
- `chrome kholo phir gmail kholo phir whatsapp kholo` (multi-step)
- `subah-ka-kaam macro chalao` · `dukaan-check macro chalao`
- `youtube par imou camera search karo` · `daraz par shoes search karo`
- `send par click karo` · `likho Assalam o Alaikum` · `enter` · `copy` · `save`
- `downloads kholo` · `report file dhoondo`
- `doosri window` · `window left` · `desktop dikhao`
- `next gana` · `volume 50` · `screenshot`
- `10 minute baad yaad dilao chai` · `roz subah 9 baje yaad dilao dukaan`
- `pc ka haal` · `time kya hai` · `phir se karo` · `ruko`
- Emergency stop: mouse screen ke top-left corner par le jao.

Khatarnak commands (PC band, delete, paisay bhejna) par system pehle
**"Pakka? Haan bolo to kar dun"** poochta hai — bina haan ke kuch nahi hota.

## Test / bench (bina PC control kiye)

```
python main.py --text "chrome kholo phir downloads kholo" --dry-run
python main.py --plan "chrome kholo phir gmail kholo"
python main.py --bench
python -m unittest discover tests
```

## Sach wali halat

- Core system, parser, planner, macros, safety, scheduler, GUI, plugins —
  sab bana hua hai aur 125 tests pass hain (Linux par naapa gaya).
- Windows par asal voice/UIA click ka pehla test tumhare laptop par hoga;
  code Windows guard ke peeche hai. Koi error aaye to fix ho jayega.
- Mushkil/naye screen kaamon ke liye cloud vision fallback agla step hai.
