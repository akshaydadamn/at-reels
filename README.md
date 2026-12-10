# at-reels

Auto-generated Instagram reels for **@tradar_akshay** (AT Trading / algoattrading.com).
Videos in `reels/` are served by GitHub Pages at
`https://akshaydadamn.github.io/at-reels/reels/<file>.mp4`, and Instagram fetches them from there.

## Daily plan (IST)
| Slot | Type | 
|---|---|
| 9 AM | `promo`: AT Trading AI Agent / algoattrading.com |
| 2 PM | `trading`: Gold SMC/ICT concept |
| 7 PM | `trading`: Gold SMC/ICT concept / market habit / risk rule |

Language: on-screen text is a Marathi + Hindi mix, and the voiceover is Hindi (AI voice, Devanagari text).

## How a run works
0. **Akshay's voice (required):** attach the PRIVATE repo `akshaydadamn/at-voice` (add_repo, read access) and clone it NEXT TO this repo (`../at-voice`).
   Then run `sh engine/setup_voice.sh` (5-10 min, installs Chatterbox) and `export` the two lines it prints
   (`REEL_CLONE_PY`, `REEL_VOICE_REF`). The engine prints `voice: owner clone` when the clone is used; if it prints
   `CLONE FAILED` it falls back to the stock AI voice. Fix the setup and render again before posting. Rendering with the clone takes about 6 minutes.
   Never copy anything from at-voice into this public repo.
1. `pip install --break-system-packages -q piper-tts` (stock fallback voice; the model downloads to `.voices/` on first use)
2. Write `specs/<YYYY-MM-DD>-<slot>.json`, choosing a topic NOT already in `posted.json`
3. `python3 engine/engine.py specs/<id>.json reels/<id>.mp4`
4. Commit and push. Wait about 90 seconds for Pages to deploy, then post with Windsor `create_video_post` (`is_ai_generated: true`)
4b. Upload the same URL to YouTube as a Short with Windsor `upload_video` (connector `youtube`, account `177575`, public, `made_for_kids: false`, category `27`, title ending in `#Shorts`)
5. Add the entry to `posted.json` (with `media_id` and `youtube_id`). Delete reels older than 7 days from `reels/`.

## Spec format
```json
{"id":"2026-12-10-pm2","kind":"trading","topic":"short unique topic","tag":"XAUUSD  •  SMC",
 "scenes":[
  {"type":"hook","lines":["Marathi line","second line"],"sub":"Hinglish line","voice":"हिंदी वॉइस लाइन"},
  {"type":"chart","pattern":"sweep_up","title":"...","sub":"...","note":"short pill text","labels":{"level":"Equal Lows"},"voice":"..."},
  {"type":"points","title":"Rules","points":["...","...","..."],"voice":"..."},
  {"type":"signal","title":"...","card":{"symbol":"XAUUSD","side":"BUY","rows":[["Entry","..."],["SL","..."],["TP","..."]]},"voice":"..."},
  {"type":"cta","line1":"Follow @tradar_akshay","line2":"...","line3":"AI Agent signals: algoattrading.com","button":"FOLLOW करा","voice":"..."}
 ]}
```
Chart patterns: `sweep_up/down`, `fvg_up/down`, `ob_up/down`, `bos_up/down`, `breakout_up/down`.
Label keys: `level, sweep, choch, fvg, ob, tap, bos, range, retest`.
Write voice lines in Devanagari Hindi, and spell English terms phonetically (स्टॉप लॉस, एंट्री).
Keep each voice line under about 6 seconds.

## Content rules
- Educational only. No profit or return promises, no "guaranteed", no fake results or P&L.
- Signal cards show a sample format only ("Sample format - not a trade call").
- Caption must end with: `Educational only. Not financial advice.`
