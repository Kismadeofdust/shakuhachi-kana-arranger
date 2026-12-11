---
name: shakuhachi-kana-arranger
description: Turn melodies from numbered notation, staff notation, audio, humming, or a spoken description into playable shakuhachi kana scores with printable A4 HTML layouts. This skill should be used when a user asks for a shakuhachi score, kana notation, a numbered-notation comparison, or help adapting a melody for a 1.8-shaku D pipe in the Kinko-ryu tradition.
---

# Shakuhachi Kana Arranger

Convert a melody into a playable shakuhachi score by solving the instrument range, mapping pitches to fingerings, and adding shakuhachi-specific performance marks. The deliverable is a note-by-note numbered-notation + kana-notation comparison in print-ready A4 HTML.

## Portability Contract

- Treat this file as the entry point and resolve every bundled resource relative to this skill directory.
- Use whichever capabilities the host agent provides: image inspection, web search, terminal execution, file creation, and preview. Never assume a vendor-specific tool name.
- If a capability is unavailable, use a reasonable fallback or ask the user for the missing input. Do not invent transcription, pitches, fingerings, or verification results.
- Keep the Chinese technical terminology in `references/` intact. It is authoritative domain material, not a platform dependency.

## 1. Confirm the Instrument and Output

Use these defaults unless the user specifies otherwise:

- Pipe: 1.8 shaku, standard D, fundamental `ロ = D4`
- School: Kinko-ryu; use `ロ ツ レ チ リ`, never Tozan-ryu `ハ`
- Output: landscape A4 HTML, one page when readable and two pages when necessary. If the user asks for a "vertical score", "vertical layout", "rotate the text 90 degrees", or circles individual note cells in a screenshot, produce the vertical variant instead (see "Vertical Score Variant" below).
- Performance marks: include `メリ`, `カリ`, `アタリ`, and `ゆり` where musically appropriate

For another pipe length or school, read `references/shakuhachi-basics.md` and adapt the mapping explicitly.

## 2. Obtain a Reliable Melody

Do not reconstruct a tune from memory when a source can be obtained. Use this order:

1. Use a user-provided numbered-notation or staff-notation image. Inspect it at sufficient resolution and transcribe every pitch, octave dot, duration mark, tie, breath, repeat, dynamic, and tempo indication.
2. Use a publicly available text score when the host provides web access.
3. For an image-only PDF, render pages with `scripts/pdf_to_png.py` and inspect the resulting images.
4. Cross-check the core motif against an independent source when possible. State any unresolved differences and ask the user to compare them with the original recording.

### Audio, Humming, or Live Listening

Use `assets/listen-recorder.html` when the user supplies audio or wants to hum or play a phrase:

1. Open or share the HTML file and explain its three steps: listen, verify, export.
2. Let the user record through the microphone or upload an audio file.
3. Receive either the exported JSON file or the pasted JSON text.
4. Convert it with:

   ```bash
   python3 scripts/listen_to_score.py <recording.json>
   cat recording.json | python3 scripts/listen_to_score.py -
   ```

5. Use the generated summary as a draft. Useful options include `--key G`, `--tube 1.8`, `--bpm 80`, `--meter 4/4`, `--per-bar 4`, `--rows 4,3,2`, `--pickup`, `--json-out`, and `--no-html`.

The listening transcriber establishes pitch and order only. Polyphony, accompaniment, and noisy input can cause errors. Rhythm and bar lines must be checked against the original before delivery.

### Critical Notation Checks

- A dot below a numbered-notation digit is an octave dot.
- A short line below a digit is an eighth-note beam, not an octave dot.
- Enlarge ambiguous symbols and compare them with confirmed examples.
- When the user supplies an explicit degree-to-kana mapping, follow it exactly. Do not replace it with a theoretically derived mapping.

## 3. Solve the Reading and Transposition

The target scale must fit the available pitches. For the default 1.8-shaku D pipe, the otso-note set is `{C, D, E, F, F♯, G, A, B}` plus the corresponding octave. The five-note core is `ロ ツ レ チ リ = D F G A C`.

Changing the `tsuchion-cho N` reading does not change the physical fingering or the number of semitone-position notes for a fixed melody and pipe. It changes only the degree interpretation.

Classify chromatic positions by kana, not by absolute pitch:

| Class | Kana | Optimization treatment |
|---|---|---|
| Regular semitone position | `<s>ツ</s>`, `<s>リ</s>` | Do not count as burden |
| Non-regular semitone position | `<s>レ</s>`, `<s>チ</s>` | Minimize where musically possible |

If the user reports too many semitones, ask which class they mean. Evaluate every candidate pipe or transposition using non-regular semitone positions as the primary metric, then check range, register, breath demand, and melodic integrity.

Use these remedies in order when notes do not fit:

1. Change pipe length only after comparing the full range and both semitone classes.
2. Transpose the entire melody while preserving its interval structure.
3. Propose simplified notes or melodic substitutions only with the user's approval; never silently alter the melody.

The normal practical range is `ロ (D4)` through `ヒ (C6)`. Fold notes below the range by octave only when the resulting reading remains coherent, and disclose the fold.

## 4. Map Pitches to Kana

Read `references/notation-rules.md` before generating a score. It is the highest-priority mapping authority.

| Pitch | Kana | Note |
|---|---|---|
| D4 | ロ | Fundamental |
| E4 | <s>ツ</s> | Regular semitone position |
| F4 | ツ | Core |
| F♯4 | <s>レ</s> | Non-regular semitone position |
| G4 | レ | Core |
| A4 | チ | Core |
| B4 | <s>リ</s> | Regular semitone position |
| C5 | リ | Core; thumb hole closed |
| D5 | ロ<sup>甲</sup> | Upper octave |
| E5 | <s>ツ</s><sup>甲</sup> | Upper octave |
| F5 | ツ<sup>甲</sup> | Upper octave |
| F♯5 | <s>レ</s><sup>甲</sup> | Upper octave |
| G5 | レ<sup>甲</sup> | Upper octave |
| A5 | チ<sup>甲</sup> | Upper octave |
| B5 | <s>ヒ</s> | Lowered upper-octave `リ` |
| C6 | ヒ | Upper-octave `リ`; never write `リ甲` |

Apply these conventions exactly:

- Mark a semitone position with a red strikethrough through the kana body. Do not write `半`.
- Keep the octave marker outside the strikethrough: `<s>ツ</s><sup>甲</sup>`.
- Write the octave of `リ` as `ヒ`, not `リ甲`.
- Use small superscript `甲` for octave marks.
- Use `メリ` and `カリ` only for expressive slides, not for pitch-position semitones.
- If a chromatic spelling is undefined, ask the user. Never invent a symbol.

## 5. Add Performance Marks

Annotate each phrase with appropriate shakuhachi articulation:

| Mark | Function | Typical use |
|---|---|---|
| メリ | Pitch fall | Sighing, leading tones, phrase endings |
| カリ | Pitch rise | Long-note ascent, intonation correction, climaxes |
| アタリ | Tongued attack | Phrase starts and repeated notes |
| ゆり | Finger vibrato | Sustained notes |
| 息づかい | Breath shaping | Phrase contour and emphasis |

Add a short performance note covering character, breathing, register, difficult passages, and practice priorities.

## 6. Generate the A4 Score

Use `scripts/a4_fit_engine.py` as the reusable layout engine. The default deliverable is one independent A4 HTML file; use two pages for dense or long melodies.

Include:

- Title, subtitle, pipe, reading, key, original key, transposition, meter, tempo, and bar count
- A degree-to-kana reference strip and a legend for breath marks and strikethrough
- Numbered notation above kana notation in measure cards
- Measure numbers and phrase-aware line breaks
- A chip legend for every kana used
- Performance and transposition notes
- A print button that is hidden in print output

Layout rules:

- Use `@page { size: A4 portrait; margin: 0 }` and a `.page` of `210mm × 297mm`.
- Distribute measure widths by content weight rather than shrinking every measure to a fixed width.
- Treat one page as the default and split at phrase boundaries when needed.
- Fit type with the largest size that passes width, spacing, and vertical-overflow checks.
- Use a headless browser or Playwright for final measurement when available. Otherwise use the built-in fitting logic and disclose that browser-level visual verification was unavailable.
- Check each flexible row independently for overflow.
- Keep decorative patterns behind text and remove them when requested.

Use `assets/score-template.html` only when an additional screen-reading version with fuller lyrics or commentary is requested.

### Vertical Score Variant (only on explicit user request)

Trigger: the user asks for a "vertical score", "vertical layout", "text rotated 90 degrees", "per-cell rotation", or circles individual note cells in a screenshot.

Default method — apply this, do not substitute a whole-page rotation:

1. Start from the finished landscape A4 HTML.
2. Insert these two rules before the first `</style>`:

   ```css
   .n{transform:rotate(-90deg);transform-origin:center center}   /* each note cell rotates 90° counter-clockwise in place */
   .n.dash{transform:none}                                       /* sustain dashes are rhythm marks and stay horizontal */
   ```

3. Or run `python scripts/make_vertical.py <landscape.html> [output.html]` (appends `_vertical` when output is omitted; refuses to re-convert an already-vertical file).

Contract: the paper (`A4 portrait`, `.page` 210×297), measure cards, cell positions, title, header, reference strip, chips, and performance notes all stay exactly as in the landscape version — `transform` does not change layout boxes, so nothing moves. Only the number+kana group inside each `.n` cell stands up, reading upward-left, with the `甲` superscript following the kana. The sustain dashes (`.n.dash`, `–` / `—`) must stay horizontal; otherwise the rhythm is unreadable.

Verify with a headless screenshot: (a) header/legend/notes remain horizontal, (b) note cells stand up, (c) sustain dashes stay horizontal, (d) no cells collide or overflow.

Pitfall: rotating the whole `.page` with `transform: rotate(-90deg)` rotates the title and all notes too — this is NOT the vertical variant and should not be used. If the user circles a single note cell, rotate per-cell; only consider whole-page rotation if the user explicitly circles the entire page.

## 7. Deliver and Verify

Save the primary file as:

```text
<song>_尺八假名谱_筒音作N_A4.html
```

Return the file path or a preview link using the host agent's supported mechanism. Do not depend on a platform-specific presentation tool.

Before delivery, verify:

1. Kana are limited to `ロ ツ レ チ リ ヒ` plus approved octave and performance marks; no `ハ` or `リ甲`.
2. The `リ` fingering description says the thumb hole is closed.
3. Semitone positions use strikethrough, never the character `半`.
4. Every pitch, octave, and duration matches the source or is explicitly marked as a draft.
5. The range, transposition, regular semitones, and non-regular semitones have been checked.
6. Audio-derived rhythm and bar lines are marked as provisional until verified.
7. Undefined chromatic spellings are left unresolved and reported, not invented.
8. The HTML opens without external platform scripts and prints without clipping.

## Bundled Resources

- `references/notation-rules.md`: authoritative notation and degree-to-kana mappings
- `references/shakuhachi-basics.md`: kana-notation principles, pitch tables, fingerings, and range handling
- `assets/listen-recorder.html`: offline microphone/audio listening transcriber
- `assets/score-template.html`: optional screen-reading comparison template
- `scripts/listen_to_score.py`: listening JSON to summary, normalized data, and A4 draft
- `scripts/a4_fit_engine.py`: A4 generation and layout engine
- `scripts/a4_fit.py`: layout measurement helper
- `scripts/make_vertical.py`: build the vertical variant from a landscape score (per-cell 90° rotation, sustain dashes stay horizontal)
- `scripts/a4_shot.js`: optional Playwright screenshot and measurement helper
- `scripts/pdf_to_png.py`: image-only PDF renderer
- `scripts/kana_map_test.js`: mapping contract tests
