# Shakuhachi Kana Arranger

Turn melodies from numbered notation, staff notation, audio, humming, or a spoken description into **playable shakuhachi kana scores (かな譜)** with note-by-note numbered-notation comparisons and print-ready A4 HTML layouts.

This is an open **Agent Skill** built around the portable `SKILL.md` format. It is not tied to a specific AI product. Any agent that can read local files, inspect images, run scripts, and create HTML can use it.

## Features

- **Four input modes**: numbered notation, staff notation, recorded or hummed audio, and spoken melody descriptions
- **Kinko-ryu kana notation**: `ロ ツ レ チ リ`, red strikethrough for semitone positions, and `ヒ` for the octave of `リ`
- **Range and transposition analysis**: compares pipe lengths, readings, registers, and chromatic-note burden
- **Offline listening transcriber**: record through a microphone or upload audio, then export pitch data as JSON
- **A4 print layouts**: content-weighted measures, phrase-aware line breaks, automatic font fitting, and one- or two-page output
- **Bundled tests and references**: mapping contract tests plus detailed notation rules

## Requirements

The skill itself is platform-independent. Some workflows need optional capabilities:

| Capability | Needed for |
|---|---|
| Image inspection | Numbered-notation or staff-notation images |
| Terminal access | Running the Python, Node, and layout scripts |
| Web access | Finding public scores |
| Microphone or audio upload | Live listening and audio transcription |

The generated scores are standalone HTML files. No hosted service, API key, or proprietary runtime is required to view or print them.

## Installation

Clone or download this repository, then make the `shakuhachi-kana-arranger` directory available to your agent using its skill-discovery mechanism.

```bash
git clone https://github.com/Kismadeofdust/shakuhachi-kana-arranger.git
```

The repository root is the skill directory and contains `SKILL.md`. Depending on the agent, copy or symlink it into a user-level or project-level skills directory. Common locations include:

| Agent / environment | Typical skill location |
|---|---|
| Claude Code | `~/.claude/skills/` or `.claude/skills/` |
| OpenAI Codex | `~/.agents/skills/` or `.agents/skills/` |
| Cursor | `.cursor/skills/` |
| Gemini CLI | `.gemini/skills/` |
| Generic / custom agents | Any directory configured for skill discovery |

For an agent without automatic skill discovery, provide the path to `SKILL.md` and ask it to follow that file. All resource paths in the skill are relative, so the folder can be moved without editing code.

## Usage

Ask your agent:

- "Turn this song into a shakuhachi kana score" and attach a notation image
- "Make a Kinko-ryu shakuhachi score for this melody in landscape A4"
- "Use the tsuchion-cho 5 reading"
- "I will hum a phrase; turn it into a shakuhachi score"
- "Compare the 1.8-shaku and 2.0-shaku options and recommend the easier arrangement"

For audio or humming, ask the agent to open `assets/listen-recorder.html`. Export the JSON and return it to the agent for score generation.

Listening transcription establishes pitch and order only. **Always verify rhythm and bar lines against the original recording.**

## Defaults

- **Pipe**: 1.8 shaku, standard D, fundamental `ロ = D4`
- **School**: Kinko-ryu
- **Output**: numbered notation + kana notation in landscape A4 HTML
- **Performance marks**: `メリ`, `カリ`, `アタリ`, and `ゆり` where appropriate

Specify another pipe, school, orientation, or page count to override these defaults.

## Notation Conventions

- Semitone positions use a red strikethrough: `<s>ツ</s>`, `<s>レ</s>`, `<s>リ</s>`
- The character `半` is not written
- Octave marks use a small superscript `甲`
- The octave of `リ` is written `ヒ`, never `リ甲`
- `〇` = breath mark, `⌒` = tie, `—` = prolongation
- Undefined chromatic spellings are never invented

The detailed reference documents retain Chinese technical terminology so that established shakuhachi terms remain precise:

- [`references/notation-rules.md`](references/notation-rules.md)
- [`references/shakuhachi-basics.md`](references/shakuhachi-basics.md)

## Repository Structure

```text
.
├── SKILL.md                        Portable agent instructions
├── README.md                       Overview and installation
├── SHARING.md                      Sharing notes
├── LICENSE                         MIT License
├── references/
│   ├── notation-rules.md           Authoritative notation rules
│   └── shakuhachi-basics.md        Kana notation and instrument basics
├── assets/
│   ├── listen-recorder.html        Offline listening transcriber
│   └── score-template.html         Screen-reading score template
└── scripts/
    ├── listen_to_score.py          Audio JSON to score draft
    ├── pdf_to_png.py               Image-only PDF renderer
    ├── a4_fit_engine.py            A4 generation and layout engine
    ├── a4_fit.py                   Layout measurement helper
    ├── a4_shot.js                  Playwright measurement helper
    ├── kana_map_test.js            Mapping contract tests
    └── make_vertical.py            Vertical variant (per-cell 90° rotation)
```

## Testing the Listening Transcriber Mapping

With Node.js installed:

```bash
node scripts/kana_map_test.js
```

The test defaults to the bundled `assets/listen-recorder.html`, so no external installation or user-specific path is required.

## License

The skill code is released under the [MIT License](LICENSE). Generated arrangements are for personal study and performance only. Rights to the underlying musical works remain with their respective copyright holders. **Do not use generated arrangements commercially.**
