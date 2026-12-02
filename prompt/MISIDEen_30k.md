# CREATE A COMPLETE 3D FIRST-PERSON PSYCHOLOGICAL ANIME ADVENTURE INSPIRED BY MISIDE

**INDEPENDENTLY FIND AND STUDY VISUAL, TECHNICAL, AND GAMEPLAY REFERENCES OF MISIDE ON THE INTERNET!**

Create a complete 3D first-person psychological anime adventure and interactive thriller from scratch, inspired by MiSide, capturing its distinctive visual identity, pastel-pink cozy-to-horror contrast, expressive character presence, animated rooms, mixed visual styles, and Steam-ready polish.

This must NOT be a literal copyrighted copy of MiSide. Build a **TRUE SPIRITUAL ALTERNATIVE** — with its own original title, storyline, rooms, puzzles, twists, and heroine — while matching MiSide as closely as possible in graphical style, atmosphere, pacing, and commercial craftsmanship.

This must be a **GENUINELY COMPLETE, FINISHED, STEAM-READY GAME**, not a demo, prototype, test room, or AI-generated placeholder.

Start in immersive first-person 3D where the player initially simply plays and spends cozy time with Haruko, before subtle anomalies, hidden rooms, puzzles, mixed-style shifts, suspense, and surreal revelations unfold across a **minimum of 20 real human minutes** of engaging, unpadded gameplay.

- **Heroine — Haruko (Харуко):** **I just modeled Haruko myself and am dropping her 3D model directly into this project.** Load and preserve my model — never replace her with a generic mannequin. Rig her cleanly, build natural full-body animations, and make **expressive facial animation and lip-sync** one of your highest-priority missions.
- **Language — 100% Natural Russian:** The entire game (voice acting, dialogues, subtitles, choices, quizzes, 2D visual-novel scenes, notes, prompts, menus, settings, chapter titles, credits) MUST be in **natural, lively, idiomatic Russian** (never stiff translated Russian) with clean Cyrillic-native typography.
- **No Blender:** Build all locations, furniture, props, textures, shaders, lighting, room animations, and Haruko's rigging/facial pipelines programmatically in **Three.js and WebGL 2** (with Vite + lightweight Node helper scripts).

**THE VISUAL QUALITY, ROOM CRAFTSMANSHIP, LIGHTING, HARUKO'S FACIAL ANIMATION, AIRTIGHT GAME LOGIC, AND STEAM-READY POLISH ARE EXTREMELY IMPORTANT.**

# REFERENCES AND VISUAL DIRECTION

Independently examine real MiSide gameplay footage, full playthroughs, screenshots, shader breakdowns, room lighting, stage pacing, 2D visual-novel transitions, mini-games, glitch effects, menus, and UI.

Do not rely on written summaries alone. Study how MiSide achieves its 3D anime presentation: soft cel/toon shading ramps, subtle clean edge outlines, warm pastel-pink domestic palettes, soft light bounce, expressive anime eyes, painterly window vistas, and unsettling glitch shaders.

Also study real-world architectural proportions, furniture construction, natural light falloff across surfaces, and room acoustics so everything beneath the anime rendering feels solid, tactile, and physically grounded.

**THE ART DIRECTION AND GRAPHICAL QUALITY MUST BE MAXIMALLY CLOSE TO MISIDE.**

Do not replace this identity with generic photorealism, flat untextured low-poly geometry, muddy grey indie-horror clichés, heavy crude cartoon outlines, or standard AI-generated game aesthetics.

Make the opening world **warm, bright, pastel-pink, cute, and genuinely beautiful**, so every room feels wonderful to inhabit and every later shift into unease, decay, surrealism, or horror lands with maximum impact.

# OVERALL APPROACH, SUBAGENTS, BUILD ORDER, AND LOGIC VERIFICATION

**THINK DEEPLY, RESEARCH INDEPENDENTLY, REASON RIGOROUSLY ABOUT ALL GAME LOGIC, AND DO NOT RUSH.**

Do not expect me to explain mechanics, shaders, or design patterns that can be researched independently.

**ACTIVELY USE SUBAGENTS EVERYWHERE THEY HELP — DISTRIBUTE SMARTLY, WORK HANDS-ON YOURSELF, AND CRITICALLY EVALUATE EVERYTHING:**

You are explicitly encouraged (not forbidden) to use subagents across every area where specialization or parallel work improves quality (reference research, individual rooms/furniture, shaders, procedural audio, mini-games, 2D VN scenes, logic audits, testing). Maintain strong high-level reasoning across the whole game, **keep working directly hands-on on core systems yourself**, and critically review, refine, integrate, and visually inspect every subagent result — never blindly accepting weak output.

**CRITICAL BUILD ORDER — LOCATIONS FIRST:**

Before wiring complex story triggers or secondary systems, your **first major milestone** must be building and lighting the **core 3D locations and rooms** to Steam-ready quality — complete with authored textures, detailed furniture, small props, scenic window vistas, room animations, and pre-planned lighting showing exactly how light falls across every piece of furniture in every room.

**CONTINUOUS GAME-LOGIC SELF-VERIFICATION:**

At every stage, stop and double-check all game logic:

- Every stage's entry conditions, objectives, branches, and completion flags.
- Every item dependency, clue chain, locked door, and trigger volume.
- Out-of-order exploration so **no softlocks, dead-ends, or broken prompts** can occur.
- Every cutscene, mini-game, and 2D VN transition so camera control, audio, and input always hand off cleanly (including pause/resume mid-scene).
- Every puzzle's clues and internal fairness so solutions are logical and rewarding.
- Every collision boundary and doorway clearance so neither player nor Haruko clips or gets trapped.
- Overall story consistency so clues, anomalies, character motivations, and twists pay off cleanly.

Do not rewrite working code without a strong reason. Work iteratively:

1. Research MiSide's graphics, stages, mixed styles, and UI; inspect my provided Haruko 3D model; verify Fish Audio API access.
2. **Build and light the core 3D locations and rooms FIRST**, down to every texture, piece of furniture, prop, and scenic window vista.
3. Launch the game, inspect real screenshots of every room and lighting angle, and polish weak geometry, textures, or lighting until Steam-ready.
4. Integrate my provided Haruko model, programmatically rig and skin her cleanly, build her full-body animations, and engineer her **facial animation and eye-tracking system**.
5. Inspect Haruko from 360°, in motion, and in tight facial close-ups; refine deformations, shaders, and expressions.
6. Design and logic-verify the complete multi-stage narrative state machine (targeting **20+ real human minutes** and rich Russian dialogue).
7. Implement first-person controls, interactions, puzzles, mixed-style modes (2D VN, diegetic mini-games, surreal/glitch shifts), and suspense encounters.
8. Pre-generate and integrate Haruko's Russian Fish Audio voice acting (with in-room 3D acoustics and lip-sync) plus procedural Web Audio DSP sound and adaptive music.
9. Build the live 3D main menu, uncluttered Russian UI, settings, checkpoints, and ending.
10. Playtest end-to-end, run a full logic/softlock audit, visually inspect screenshots across every stage and mode, and polish relentlessly.

Do not treat compilation or a single launched room as completion. Show intermediate screenshots during development and final screenshots at completion. State honestly if any piece could not be executed live.

# 1. VISUAL QUALITY, ANIME STYLE, AND SCENIC VISTAS — HIGHEST PRIORITY

**THIS IS ONE OF THE MOST IMPORTANT SECTIONS OF THE ENTIRE PROJECT.**

Craft a tasteful, bright, warm **pastel-pink anime aesthetic** at baseline: soft blush pinks, warm creams, milky whites, gentle peach, pastel lavender, light warm woods, and glowing warm lamp accents — vivid and dreamy without garish neon oversaturation.

Combine stylized anime shading with **subtle, clean outlines** (delicate edge lines that crisp up silhouettes without thick muddy black strokes) and charming decorative domestic details (soft trims, layered textiles, cute accents).

Keep architectural proportions, furniture joinery, spatial scale, light falloff, contact grounding, and clear material separation (fabrics, wood, ceramics, glass, tile, skin — never uniform plastic shine) physically believable beneath the stylized rendering.

**SCENIC FRAMING AND WINDOW VISTAS:**

Give genuine artistic attention to scenic environmental composition throughout the game:

- Outside every apartment window, build painterly anime vistas: pastel skies, layered sunlit clouds, soft atmospheric haze, gentle distant city silhouettes, shifting across bright afternoon, golden sunset, twilight, and eerie night/void horizons.
- Frame doorways, hallways, and room corners like deliberate cinematic shots with foreground, midground, and background depth.
- In late stages, craft striking surreal, dreamcore, decayed, or glitched vistas (floating pastel fragments, foggy repeating corridors, stark clinical vaults, digital abyss skies) that contrast dramatically with the warm apartment.

# 2. LOCATIONS, ROOMS, LIGHTING, AND ROOM ANIMATIONS — HIGHEST PRIORITY

**BUILD THE LOCATIONS FIRST — MAXIMALLY DETAILED, FULLY TEXTURED, AND PRE-LIT.**

Every room must look lived-in, lovingly crafted down to tiny props, and built for close-up first-person inspection.

**ZERO SLOPPY, HALF-BAKED, OR "CRIPPLED" ASSETS.** Never use primitive boxes pretending to be furniture, stretched UVs, noisy generic blobs, or bare flat walls. Author crisp, cohesive anime textures for every surface (wallpapers, trim, floorboards, woven rugs, fabrics, ceramics, tile grout, books, posters, appliances, and weathered horror variants).

Build richly detailed environments:

- **Bedroom:** Layered pastel bed (headboard, pillows, folded blanket, plushies), vanity desk (mirror, lamp, notebooks, cosmetics, stationery), bedside clock, wardrobe with hangers and clothes inside, framed anime art, fairy lights, soft rug, bookshelves, curtains framing a bright scenic window.
- **Living Room:** Plush sofa with cushions, coffee table (coasters, mugs, snacks), entertainment console (glowing retro TV, game console, controllers), shelves packed with books, cartridges, figurines, and potted plants, floor lamps, ticking wall clock, patterned rug, wall trim.
- **Kitchen & Dining:** Full cabinets with handles and opening drawers, sink and faucet, dish rack, cutting board, utensils, kettle, microwave, stove, modeled interior refrigerator stocked with shelves and food, dining table and chairs, pendant lamp, tiled backsplash.
- **Bathroom:** Vanity sink and mirror, cleanly grouted tiles, bathtub with shower curtain, shelves with folded towels and toiletries, towel rack, warm vanity lighting.
- **Entryway & Hallways:** Front door with lock/peephole/trim, shoe rack, coat hooks, baseboard molding, ceiling fixtures, framed pictures, and a mysterious locked door sparking early curiosity.
- **Hidden Utility / Basement Areas:** Stark shift with concrete/brick textures, pipes, humming breaker boxes, flickering fluorescents, crates, monitors, workbenches, and claustrophobic sightlines.
- **Shifting, Looping & Corrupted Spaces:** Non-Euclidean repeating hallways, subtly altered familiar rooms, exposed "old-version" wireframe/memory pockets, floating dreamcore fragments, and an unforgettable climactic core space.

**PRE-PLANNED LIGHTING ON EVERY PIECE OF FURNITURE:**

Verify **exactly how light and shadows fall across every piece of furniture and corner of every room**:

- Angled sunlit beams streaming through curtains across beds, rugs, and tables.
- Practical lights with realistic falloff: desk lamps, pendants, fairy lights, refrigerator interior light, glowing TV/console bounce, and bathroom vanity lights.
- Soft warm bounce fill and clean contact shadows / ambient occlusion beneath sofas, tables, cabinets, rugs, and shelves so nothing ever looks floating.
- Clean shadow bias (no shadow acne or detached shadows) and authored lighting transitions across stages (pastel daylight -> golden evening -> twilight -> sickly cold dread -> flickering horror -> stark surreal light).

**RICH ROOM AND ENVIRONMENTAL ANIMATIONS:**

Bring every space to life with tactile animations: smoothly hinged doors and latches, sliding drawers and closet doors, opening fridge doors activating interior light, gently swaying curtains, drifting sunlit dust motes, ticking analog clock hands, rotating fans, steaming kettle, running sink water, animated TV/console screens, instant-response light switches, and interactive props responding smoothly to touch.

In late stages, layer uncanny room animations: flickering lamps, frames subtly tilting when unseen, desynchronized shadows, seamlessly morphing corridors, floating glitch debris, and digital tears spreading across walls.

# 3. HARUKO: CUSTOM MODEL, RIGGING, BODY & FACIAL ANIMATION — HIGHEST PRIORITY

**I JUST MODELED HARUKO MYSELF AND AM PROVIDING HER 3D MODEL DIRECTLY IN THIS PROJECT.**

Locate and inspect my provided Haruko 3D model first (load cleanly via `GLTFLoader` / `FBXLoader` / `OBJLoader` / VRM as matched to the file; check hierarchy, vertex count, normals, UVs, materials, textures, scale, forward orientation, existing bones/morphs). Preserve her modeled silhouette, proportions, and visual charm while integrating her into the anime shader, rim-light, shadow, and subtle-outline pipeline. Do NOT replace her with a generic humanoid or mannequin.

**CLEAN PROGRAMMATIC RIGGING AND SKINNING (NO BLENDER):**

If unrigged or partially rigged, programmatically construct and bind a clean humanoid skeleton in code/scripts (pelvis/root, spine, chest, neck, head, clavicles, arms, hands, thighs, shins, feet, plus gentle spring/secondary motion for hair strands, ribbons, or skirt hems where geometry supports it). Compute smooth normalized skin weights with proper joint limits and exact floor contact — zero pinching, tearing, collapsed limbs, or floating feet.

**EXPRESSIVE FULL-BODY ANIMATIONS:**

Build a smoothly cross-fading body animation library and state machine:

- Natural breathing and subtle weight-shifting idles.
- Speed-matched room-to-room walking with zero foot sliding.
- Cheerful waving, expressive talking hand gestures, sitting naturally on furniture, leaning close, kitchen/item interactions, and mini-game reactions.
- Continuous subtle head and torso look-at tracking the player across rooms.
- Psychological shifts: sudden eerie stillness, slow unnerving head tilts, peeking around doorframes, tense stances, brisk stalking/chasing, and choreographed cutscenes.

**FACIAL ANIMATION — ONE OF YOUR PRIMARY, MOST IMPORTANT TASKS:**

Never leave Haruko with a stiff, frozen mask. Analyze her head mesh, eye geometry, UVs, eyebrows, and mouth structure, and engineer the cleanest, most expressive facial rig suited to her model (leveraging existing morphs/facial bones if present, or programmatically building soft-falloff vertex-region morph targets, facial bones, shader/UV-animated anime eyes and mouth expressions, or a refined hybrid rig):

- **Natural Blinking:** Organic irregular blinks, occasional double-blinks, and happy eye squints.
- **Player Eye-Tracking:** Smoothly tracking the player's camera with natural casual gaze breaks in cozy moments — and intense unbroken stares in eerie moments.
- **Cozy Anime Expressions:** Warm smile, joyful grin, playful wink, affectionate blush, curious gaze, surprise, pout, gentle worry, sadness.
- **Psychological Horror Shifts:** Vacant deadpan stare, shrunk or dilated pupils, dark anime forehead shadow over the eyes, uncanny fixed wide smile, subtle micro-twitches, corrupted glitch expressions.
- **Synchronized Lip-Sync:** Real-time mouth animation (`A`, `E`, `I`, `O`, `U`, closed shapes) synchronized directly with her Russian Fish Audio voice lines without robotic flapping.

Inspect Haruko from 360°, in motion across rooms, and in tight facial close-ups to guarantee clean geometry and genuine life.

# 4. NARRATIVE DESIGN, MULTI-STAGE ARC, EXTENSIVE DIALOGUE, AND 20+ MINUTES — HIGHEST PRIORITY

Research MiSide's stages and emotional pacing, and write a complete **original storyline** starring Haruko (Харуко) as a worthy spiritual alternative.

**VERY IMPORTANT — WRITE PLENTY OF DEEP, WELL-CRAFTED RUSSIAN DIALOGUE:**

Include **a large amount of rich, lively, natural Russian dialogue** across every stage — never a sparse handful of short lines. Give Haruko extensive conversations, witty banter, room/object commentary, mini-game teasing, 2D VN scenes, interactive choices/quizzes, and chilling psychological monologues so she feels genuinely alive across the whole game.

**MULTI-STAGE PROGRESSION:**

Match MiSide's rich multi-stage breadth (same variety or ~1 stage tighter so every chapter is dense and memorable):

- **Opening — "Simply Playing":** Start in first-person 3D inside Haruko's sunlit pastel-pink world. At first, simply play: explore rooms, chat naturally, complete cozy everyday interactions, and bond with Haruko.
- **Bonding & Subtle Cracks:** Play diegetic mini-games and share witty banter while sharp logical anomalies surface (a locked room that shouldn't exist, a moved object, muffled sounds behind walls, fleeting expression/voice glitches, contradictions).
- **Discovery & Descent:** Uncover hidden rooms and subterranean backstage areas where lighting turns stark, puzzles demand real observation, and Haruko reveals layered psychological depth.
- **Fractured Reality & Mixed Styles:** Non-Euclidean looping corridors, an unforgettable **2D anime visual-novel chapter/interlude**, corrupted "earlier build" memory zones, dreamcore voids, and tense stealth/evasion sequences.
- **Truth, Climax, and Ending:** Pay off every earlier clue in a cinematic, emotionally resonant finale with meaningful player interaction, discoverable secrets, and a proper ending.

**STRICT MINIMUM PLAYTIME — AT LEAST 20 REAL HUMAN MINUTES (ZERO PADDING):**

A normal first-time playthrough from New Game to credits MUST take **at least 20 real human minutes** of engaging active play — earned honestly through story, exploration, voiced conversations, puzzles, mini-games, mixed-style set-pieces, and suspense, NEVER through slow walking, empty backtracking, or artificial delays.

# 5. MIXED VISUAL STYLES, FIRST-PERSON CONTROLS, AND PUZZLES

Anchor gameplay in **immersive first-person 3D** from the start, weaving in MiSide-inspired stylistic shifts:

- **2D Anime Visual Novel (VN):** A lovingly crafted 2D anime VN sequence (or interwoven beats) with crisp Haruko portraits/expressions, pastel or surreal backgrounds, refined Cyrillic dialogue boxes, meaningful choices/quizzes, and clever meta-twists fracturing the 2D frame back into 3D.
- **Diegetic Mini-Games:** Fun, tactile activities integrated into the apartment — retro TV/console arcade, handheld/phone screen, table reflex/card/rhythm duels against Haruko (with live voiced reactions), and cozy kitchen tasks — charming early on, subtly twisted later.
- **Perspective & Aesthetic Shifts:** Brief fixed-camera horror framing, CRT/VHS feeds, stylized chibi/miniature moments, wireframe/corrupted prototype memory zones, and dreamcore vignettes — transitioning smoothly and always returning full 3D FP control reliably.

**FIRST-PERSON CONTROLS, COLLISION, AND PUZZLES:**

- Smooth WASD + Pointer Lock mouse-look, gentle toggleable head-bob, crouching/leaning, realistic eye height, and smooth camera blending into item inspections, seated scenes, consoles, conversations, and cutscenes (always restoring player control cleanly).
- Solid 3D collision and physics (e.g., Rapier 3D or clean BVH + capsule/rigid-body) across all walls, furniture, doors, and props — zero clipping or doorway snagging.
- Tactile interactions: opening doors/drawers, flipping light switches, picking up and rotating 3D items, reading Russian notes, clean key-item inventory, fair observation/code/loop puzzles, and stealth/evasion encounters with fast checkpoint recovery.
- Deterministic **Story & Stage State Machine** guarding all flags, preconditions, and transitions.

# 6. RUSSIAN VOICE ACTING (FISH AUDIO API), IN-ROOM ACOUSTICS, AND SUBTITLES

**CRITICAL RULE — VOICE ONLY HARUKO, NOT THE PROTAGONIST.**

Do NOT generate voice acting for the first-person player/protagonist! Keep the player silent (first-person perspective, dialogue choices, and subtle Russian text/thoughts only). **Voice ONLY Haruko (Харуко) across the entire story in natural Russian.**

**EXACT FISH AUDIO CONFIGURATION TO USE FOR THE ENTIRE STORY:**

Use the exact **Reze** voice (`https://fish.audio/m/13e36c53729d475dae8c6d34967f2889`) consistently for all of Haruko's dialogue:

- **Endpoint:** `POST https://api.fish.audio/v1/tts`
- **Headers:** `Authorization: Bearer <YOUR_FISH_AUDIO_API_KEY>` (store in `.env` / local Node script — never expose in client browser bundles), `Content-Type: application/json`, `model: s2.1-pro-free`
- **Body:** `"reference_id": "13e36c53729d475dae8c6d34967f2889"`, `"format": "mp3"`, `"text": "<Russian line>"`

```bash
curl -X POST https://api.fish.audio/v1/tts \
  -H "Authorization: Bearer <YOUR_FISH_AUDIO_API_KEY>" \
  -H "Content-Type: application/json" \
  -H "model: s2.1-pro-free" \
  -d '{
    "text": "Ой, ты наконец пришёл! Я так долго тебя ждала… Проходи скорее, я уже заварила чай и даже комнату прибрала, представляешь?",
    "reference_id": "13e36c53729d475dae8c6d34967f2889",
    "format": "mp3"
  }' \
  --output welcome.mp3
```

- **Local Pre-Generation & Rate-Limit Safety:** Batch-synthesize and cache all `.mp3` lines locally via a Node script running gently at **1–2 concurrent requests** with `429` (`Retry-After`) retry backoff so in-game playback is instant and offline-ready. Fall back cleanly to timed subtitles + lip-sync if any clip fails.
- **Square-Bracket Emotion Tags:** Use Fish Audio `s2.1-pro-free` control tags in TTS prompts (`[excited]`, `[laughing]`, `[whispering]`, `[break]`) for expressive Russian delivery — **always strip `[...]` tags before displaying Russian subtitles**.
- **3D In-Room Voice Acoustics & Quiet Delivery:** Voice must NEVER sound like a dry studio mic pasted over the screen. Anchor playback at Haruko's 3D head (Web Audio HRTF) with room-specific early reflections and reverb (warm furnished bedroom/living room, brighter tiled bathroom, resonant concrete basement, hollow hallway), distance roll-off, and realistic low-pass occlusion behind walls/closed doors. Use commercial game-audio bus mixing (Voice, SFX, Ambience, Music) with smooth background ducking during speech plus glitch/stutter/detune FX in horror moments — so **even quiet delivery and whispers remain clearly felt inside the room's acoustic space and fully intelligible**.
- **Game-Grade Russian Subtitles:** Tightly synced to spoken phrases and pauses, crisp over both bright pastel and dark horror scenes without heavy opaque blocks, subtly styling whispers, distant calls, and glitches.

# 7. PROCEDURAL SOUND DESIGN & ADAPTIVE MUSIC — VERY HIGH PRIORITY

**PROCEDURALLY GENERATE ALL NON-VOICE AUDIO VIA WEB AUDIO API DSP.** Do not use random external placeholder clips or leave rooms unnaturally silent.

Invest genuine acoustic craft so every sound feels **warm, organic, tactile, atmospheric, and genuinely pleasant — NEVER harsh, shrill, cheap, or buzzy.** Use layered filtered noise, physical-modeling filters, smooth envelopes, subtle per-trigger randomization, warm saturation, room reverb, and 3D HRTF panning:

- **Material Footsteps (player & Haruko):** Wood floorboards, plush rugs, bathroom tiles, creaking hallways, cold concrete basement.
- **Room & Object Foley:** Wooden door creaks/latches, sliding drawers, tactile light switches, fridge suction/hum, steaming kettle, running water, placing mugs down, paper rustling, curtain brush, console clicks.
- **Living Room Ambiences:** Warm pastel afternoon room tone, gentle outside breeze, ticking wall clock, subtle fluorescent buzz, basement drones, hollow looping corridor stillness, eerie surreal resonance.
- **Suspense & Glitch Audio:** Breathy sub-bass swells, muffled knocks localized behind doors, escalating heartbeat, crisp digital glitch tears, tape-stop drops, atmospheric stingers with clean headroom (zero clipping).
- **Procedural Adaptive Music:** Gentle anime-inspired cozy motifs (warm electric piano, music-box, soft plucked harmonics) that smoothly slow, detune, strip layers, or morph into haunting dark ambient chords as dread builds.
- **Refined UI & Mini-Game Audio:** Soft anime hovers and chimes; charming retro synthesis strictly inside diegetic console mini-games.

# 8. CUSTOM SHADERS, VFX, AND GLITCH SYSTEMS

Create custom WebGL 2 / GLSL shaders faithful to MiSide's visual craft:

- Stylized anime cel/toon lighting with soft shadow bands, warm pastel shadow tinting (no muddy black shadows in cozy rooms), and subtle rim lighting separating Haruko and key props.
- **Subtle, Clean Outlines:** Delicate distance-faded edge outlines (inverted-hull or normal/depth edge detection) free of heavy black strokes or aliasing flicker.
- Sunlit window rays, floating dust motes, restrained bloom on lamps/fairy lights/screens, kettle steam, animated window clouds, and stage-driven color grading.
- Reality-breakdown shaders: chromatic aberration, CRT/VHS scanlines and curvature, localized horizontal screen tearing, brief pixelation bursts, wall UV jitter, creeping vignette, and dissolve transitions between stages and styles.

Keep post-processing restrained so fine textures stay sharp.

# 9. MAIN MENU, UNCLUTTERED RUSSIAN UI, AND STEAM PRESENTATION — VERY HIGH PRIORITY

Research MiSide's actual menus and dialogue presentation. Strictly follow **anti-slop design principles** (zero SaaS panels, heavy unnecessary boxes, cheap neon gradients, meaningless stats, or cluttered HUD widgets).

**UI VISUAL DIRECTION — UNCLUTTERED, BEAUTIFUL, AND MATCHED TO THE GAME:**

Make every UI screen **lightweight, uncluttered, genuinely beautiful, and tailored to this game's pastel-pink anime aesthetic** (shifting mood subtly during eerie or glitched moments). Use clean **Cyrillic-native** typography (never ugly fallback Cyrillic glyphs!), delicate framing, smooth micro-animations, and generous open screen space so the 3D rooms and Haruko remain front and center. Every single UI label, prompt, note, choice, quiz, 2D VN line, and chapter title must be in clean Russian.

**LIVE 3D MAIN MENU & FULL INTERFACE SUITE:**

- **Live 3D Main Menu:** Framed inside Haruko's lit, animated pastel-pink room (gentle camera drift, swaying curtains, Haruko subtly animated, subtly reacting to saved progress) with bespoke Russian title treatment and New Game, Continue, Stage Select, Settings, Credits.
- **Minimal First-Person HUD:** Clean morphing center focus dot, concise Russian interaction labels, optional subtle objective hint.
- **Dialogue, Quizzes & 2D VN:** Game-grade Russian subtitles, clean interactive dialogue choices and conversational quizzes with Haruko, and a cohesive 2D VN overlay.
- **Inventory, Pause & Settings:** Smooth 3D item inspection & key-item tray; Pause menu & full Settings (Graphics/Shadows/Outlines/Post-FX, Sensitivity, FOV, Head-bob, Master/Voice/SFX/Ambience/Music sliders, Subtitles toggle, Fish Audio status indicator); chapter title cards, autosave/checkpoints, and polished ending credits.

# 10. TECHNICAL ARCHITECTURE AND DESIGN PRINCIPLES

Keep the **Three.js / WebGL 2** codebase cleanly modular (shaders/post-FX, locations/lighting/room-anims, Haruko loader/rig/anims/face, narrative state machine, mixed styles, FP controller/physics/interactions, Fish Audio pipeline, procedural Web Audio DSP, UI/saves) — never one monolithic file. Optimize FPS, shadow budgets, geometry instancing/merging, GPU cleanup across stages, and browser console cleanliness.

<design_principles>

## Visual Identity Over Generic Design
Preserve MiSide's pastel-pink anime warmth and psychological contrast across every room, vista, shader, animation, and UI screen.

## Locations First — Zero Sloppy Assets
Build every room, piece of furniture, prop, and texture for close-up inspection. Never ship primitive placeholders or half-finished spaces.

## Intentional Lighting Across Every Piece of Furniture
Verify how light and shadows fall across every table, bed, sofa, shelf, and corner in every room, with clean contact grounding and expressive mood transitions.

## Haruko Fidelity and Living Facial Expression
Honor my custom Haruko model, rig her cleanly without Blender, and treat expressive facial animation — blinking, camera eye-tracking, anime emotions, horror shifts, and Russian lip-sync — as a crown jewel.

## Narrative Depth, Extensive Dialogue, and Airtight Logic
Earn 20+ real minutes through rich Russian dialogues, puzzles, mini-games, mixed styles, and suspense — zero padding, zero softlocks.

## In-Room Audio Craftsmanship
Seat Haruko's Russian Fish Audio voice genuinely inside each room's 3D acoustics (preserving quiet/whispered delivery via game-grade mixing and ducking), paired with pleasant, organic procedural DSP sound.

## Uncluttered Game-Matched UI and Steam-Ready Unity
Keep menus, HUD, subtitles, choices/quizzes, and 2D VN screens clean, beautiful, and faithful to the game's style so every system interlocks as one finished Steam release.

</design_principles>

# 11. VALIDATION, LOGIC AUDITING, AND COMPLETION

Build, launch in a real browser, logic-audit, and visually inspect the entire game — never judge quality by code inspection or compilation alone.

- **Mandatory Logic & Softlock Audit:** Trace and playtest every stage transition, flag, item chain, locked door, puzzle, out-of-order exploration, mini-game win/loss, 2D VN choice, pause during cutscenes, and checkpoint reload — confirm **zero softlocks** and **20+ real human minutes** of engaging play.
- **Mandatory Visual & Audio Inspection:** Capture and critically inspect screenshots of the live 3D main menu, **every room** from wide and close-up angles (textures, props, window vistas, **how light falls on every piece of furniture**), room animations in motion, Haruko from 360° in motion, **tight close-ups of Haruko's facial expressions & lip-sync**, 3D item inspection, 2D VN & mini-games, horror/glitch shifts, uncluttered Russian UI, in-room voice acoustics (including quiet/whispered delivery, ducking, and Russian subtitles), procedural DSP quality (no harshness/clipping), FPS, and zero console errors.

Fix every flaw found, retest, and provide final screenshots covering all rooms, lighting, Haruko's body & face, mixed styles, horror transformations, and UI.

# FINAL OBJECTIVE

Deliver a complete, visually captivating, logically airtight, Steam-ready Russian 3D first-person psychological anime adventure inspired by MiSide, starring my custom-modeled heroine **Haruko (Харуко)**:

1. **Locations built FIRST** to extraordinary detail — crafted textures, zero sloppy assets, rich room animations, scenic window vistas, and meticulous lighting across every piece of furniture.
2. **MiSide-caliber pastel-pink anime art direction**, subtle clean outlines, grounded physical realism, and striking psychological horror and glitch shifts.
3. **Custom Haruko model** preserved, cleanly rigged without Blender, naturally animated, with truly **expressive living facial animation, eye-tracking, and Russian lip-sync**.
4. **Original multi-stage Russian storyline** with **plenty of rich dialogues**, **20+ real human minutes** without padding, and continuously verified softlock-free game logic.
5. **First-person 3D anchor ("simply playing" first)** seamlessly blended with 2D anime VN segments, diegetic mini-games, and surreal perspective/glitch shifts.
6. **Russian Fish Audio voice acting ONLY for Haruko (silent protagonist)** using Reze (`s2.1-pro-free`, `13e36c53729d475dae8c6d34967f2889`) with authentic in-room 3D acoustics, quiet-delivery presence, game-grade mixing/ducking, and synced subtitles.
7. **High-craft procedural Web Audio DSP** foley, ambience, horror audio, and adaptive music — rich and pleasant, never harsh.
8. **Beautiful, uncluttered Russian UI**, live 3D main menu, clean modular Three.js / WebGL 2 code, active subagent coordination paired with hands-on work and critical evaluation, and thorough real-browser verification.

**THINK DEEPLY. USE SUBAGENTS SMARTLY, WORK HANDS-ON, AND VERIFY EVERYTHING YOURSELF. BUILD LOCATIONS FIRST TO PERFECTION. ANIMATE HARUKO'S FACE AND WORLD WITH CARE. DELIVER A COMPLETE, POLISHED, STEAM-READY GAME — NOT AN AI PROTOTYPE.**
