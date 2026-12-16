# Commands — saari list (Roman Urdu)

Bolo ya GUI mein likho, dono chalte hain. Roman Urdu aur English dono
samajh aate hain. "Halat" wala khana sach batata hai: **Chal raha hai**
= aaj kaam karta hai, **Macro** = GUI button se bhi chalta hai,
**Plan** = abhi nahi bana, aage ka kaam hai (jhooti list nahi).

## 1. App kholna

| Bolo | Kya hoga | Halat |
|---|---|---|
| `chrome kholo` / `open chrome` | Chrome khulega | Chal raha hai |
| `notepad kholo` | Notepad | Chal raha hai |
| `calculator kholo` | Calculator | Chal raha hai |
| `file explorer kholo` / `files kholo` | File Explorer | Chal raha hai |
| `word kholo` / `excel kholo` / `powerpoint kholo` | Office apps | Chal raha hai |
| `paint kholo` | Paint | Chal raha hai |
| `cmd kholo` / `command prompt kholo` | Command Prompt | Chal raha hai |
| `task manager kholo` | Task Manager | Chal raha hai |
| `settings kholo` | Windows Settings | Chal raha hai |
| `whatsapp kholo` / `telegram kholo` | WhatsApp / Telegram app | Chal raha hai |
| `open <koi bhi app ka naam>` | Naam se app chalane ki koshish | Chal raha hai |

## 2. Browser / internet

| Bolo | Kya hoga | Halat |
|---|---|---|
| `youtube kholo` / `gmail kholo` / `facebook kholo` | Site browser mein | Chal raha hai |
| `github kholo` / `chatgpt kholo` / `gemini kholo` | Site browser mein | Chal raha hai |
| `open akkhanenterprises.store` | Koi bhi website naam se | Chal raha hai |
| `youtube par imou camera search karo` | YouTube search | Chal raha hai |
| `google par dji mini search karo` / `search dji mini` | Google search | Chal raha hai |
| `new tab` | Naya tab (Ctrl+T) | Chal raha hai |
| `close tab` | Tab band (Ctrl+W) | Chal raha hai |
| `refresh` | Page dobara load (F5) | Chal raha hai |
| `find` | Page mein dhoondo (Ctrl+F) | Chal raha hai |

## 3. Likhna aur click

| Bolo | Kya hoga | Halat |
|---|---|---|
| `likho Assalam o Alaikum` / `type hello` | Wahi alfaaz likh dega | Chal raha hai |
| `send par click karo` / `click login` | Naam wala button dhoond kar click (UIA, phir OCR) | Chal raha hai |
| `enter` / `escape` / `tab` / `space` | Wahi key | Chal raha hai |
| `copy` / `paste` / `cut` / `undo` / `save` / `select all` | Ctrl wale shortcut | Chal raha hai |
| `backspace` / `delete` | Mitana | Chal raha hai |
| `neeche scroll karo` / `upar scroll karo` | Scroll (number bolo to zyada: `neeche 3 scroll`) | Chal raha hai |

## 4. File

| Bolo | Kya hoga | Halat |
|---|---|---|
| `files kholo` / `file explorer kholo` | File Explorer khulega | Chal raha hai |
| `downloads folder kholo` | Seedha folder | Plan |
| `meri file dhoondo <naam>` | File search | Plan |
| `ye file kholo <naam>` | Naam se file kholna | Plan |

## 5. Window

| Bolo | Kya hoga | Halat |
|---|---|---|
| `window band karo` / `close window` / `close` | Window band (Alt+F4) | Chal raha hai |
| `minimize` / `chhota karo` | Window chhoti | Chal raha hai |
| `maximize` / `bara karo` | Window bari | Chal raha hai |
| `pc lock karo` / `screen lock karo` | PC lock (Win+L) | Chal raha hai |
| `doosri window par jao` | Alt+Tab se badalna | Plan |

## 6. Media / awaz

| Bolo | Kya hoga | Halat |
|---|---|---|
| `volume up` / `awaz barhao` | Awaz zyada | Chal raha hai |
| `volume down` / `awaz kam karo` | Awaz kam | Chal raha hai |
| `mute` / `awaz band karo` | Awaz band/chalu | Chal raha hai |
| `video roko` / `play karo` | Play/pause | Plan |
| `agla gana` / `pichla gana` | Next/previous | Plan |

## 7. System

| Bolo | Kya hoga | Halat |
|---|---|---|
| `screenshot` | Tasveer Pictures folder mein save | Chal raha hai |
| `ruko` / `ruk jao` / `stop` / `cancel` | Jay ruk jayega | Chal raha hai |
| Emergency: mouse screen ke top-left kone par | Failsafe, sab ruk jata hai | Chal raha hai |
| `pc band karo` / `restart karo` | Shutdown/restart (tasdeeq ke saath) | Plan |

## 8. Macros (GUI button — bolna bhi chalta hai)

GUI control panel (`python -m jay_tez.gui`) par ye button hain; har
button wahi command chalata hai jo bol kar bhi keh sakte ho:

Chrome kholo · YouTube kholo · WhatsApp kholo · Notepad kholo ·
Files kholo · Screenshot · Awaz barhao · Awaz kam karo · Mute ·
Naya tab · Refresh · Window band karo

Apne macros jodne hain to `jay_tez/gui.py` ki `MACROS` list mein ek
line jod do: `("Button ka naam", "bolne wala command")`.

## 9. Reminder / timer

| Bolo | Kya hoga | Halat |
|---|---|---|
| `10 minute baad yaad dilao ke paani peena hai` | 10 minute baad yaad dilayega | Chal raha hai |
| `das minute baad meeting yaad dilana` | Urdu number bhi chalte hain | Chal raha hai |
| `aadha ghanta baad yaad dilao` | 30 minute baad | Chal raha hai |
| `2 ghante baad yaad dilao ke call karni hai` | 2 ghante baad | Chal raha hai |
| `roz subah 9 baje yaad dilao dawaai` | Har roz 9 baje | Chal raha hai |
| `raat 10:30 baje yaad dilao` | Aaj (ya kal) raat 10:30 | Chal raha hai |
| `remind me in 2 hours to call ali` | English bhi chalta hai | Chal raha hai |

Reminder `schedule.json` mein save rehta hai, PC band honay ke baad bhi
yaad rehta hai.

## 10. Plugin commands (khud banao)

`plugins/` folder mein apni .py file daal kar nayi command sikha sakte
ho. Saath wali example file se ye chalta hai:

| Bolo | Kya hoga | Halat |
|---|---|---|
| `salaam` / `assalam o alaikum` / `hello jay` | Jawab: "Wa alaikum assalam! Bolo, kya karna hai?" | Chal raha hai (example plugin) |
| `mera naam Naimat hai` | "Khush aamdeed Naimat! Yaad rakh liya." | Chal raha hai (example plugin) |

Apni command banane ka tareeqa: `plugins/example_plugin.py` kholo,
copy karo, pattern aur jawab badal do.

## Samajh na aaye to?

Jay bol kar kehta hai: **"Samajh nahi aaya, zara phir se bolo"** —
aur kuch ulta seedha nahi chalata. Aage chal kar mushkil kaam cloud
vision fallback ko jayega (plan hai, abhi nahi).
