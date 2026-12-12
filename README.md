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

## Look and voice (Akshay's choice, 2026-12-12)
- **Style:** every AT Trading reel spec sets `"style": "glass"` (soft moving colour blobs, coral accent). Other styles in the engine: `gold`, `neon`, `market`.
- **Voice:** Akshay's own cloned voice (see step 0). The stock voice is only a fallback. When the clone fails, write the exact
  error (last lines of the `CLONE FAILED` output, or the add_repo/clone/setup error) into the posted.json entry as `voice_error`.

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

## KaamKit reels (@kaamkit_in, kaamkit.in)
A second brand uses the same engine. Instagram account: `kaamkit_in` (Windsor account `17841413573374989`). Slots: 9 AM and 8 PM IST.
- Specs: `specs/kaamkit/<YYYY-MM-DD>-am.json` / `-pm.json`. History: `specs/kaamkit/posted.json` (never repeat a topic).
- Videos: `reels/kk-<YYYY-MM-DD>-am.mp4` → `https://akshaydadamn.github.io/at-reels/reels/kk-....mp4`
- Every KaamKit spec MUST set: `"brand":"KAAMKIT"`, `"tag":"kaamkit.in  •  Digital Kits"`, `"footer":"kaamkit.in • UPI payment • Email वर download"`, `"theme":{"bg":[14,30,52],"accent":[255,183,3],"panel":[28,50,80]}`.
- Extra scene type `product`: `{"type":"product","title":"...","image":"assets/kaamkit/<file>.png","price":"₹99","mrp":"₹299","bullets":["..",".."],"url":"kaamkit.in","voice":"..."}`
- Products (image file, price, MRP): Job Ready Kit (`job-ready-kit.png`, ₹99, ₹299) — 10 resume templates + 100 interview Q&A; दुकान हिशोब Excel Kit (`excel-kit.png`, ₹199, ₹499) — GST bill, stock, udhari, daily hisab, monthly report; Business AI Prompt Pack (`prompt-pack.png`, ₹149, ₹399) — 300 prompts; Starter Bundle (`starter-bundle.png`, ₹349, ₹447) — all three.
- Content: a real problem of the buyer (job seeker, shopkeeper, small business owner) → 2-4 quick useful tips (value first) → product scene → cta (kaamkit.in, Follow @kaamkit_in). No fake reviews, fake sales counts or income promises. Prices must match the list above.
