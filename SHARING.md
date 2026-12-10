# Sharing Shakuhachi Kana Arranger

`shakuhachi-kana-arranger` is a portable Agent Skill that converts melodies into Kinko-ryu shakuhachi kana scores. It works with any agent that supports local `SKILL.md` instructions or can be given the skill path directly.

## What Is Included

- Note-by-note numbered-notation and kana-notation comparison
- Offline microphone and audio-file listening transcriber
- A4 HTML scores with one- or two-page layouts
- Detailed notation references and mapping tests

## How to Share

Share this repository or distribute `shakuhachi-kana-arranger.zip`. The recipient should keep the entire `shakuhachi-kana-arranger` folder together because the skill references bundled files by relative path.

Place the folder in the recipient agent's configured skill directory, or provide the path to `SKILL.md` directly. No account, API key, or hosted service is required.

## Example Requests

- "Turn this melody into a shakuhachi kana score."
- "Make a printable A4 shakuhachi score from this numbered notation."
- "Use tsuchion-cho 5 for this melody."
- "I will hum a phrase; transcribe it and create a shakuhachi score."

## Important Limitation

Audio transcription determines pitch and order only. Rhythm and bar lines must be verified against the original performance.

## License

The skill code is MIT-licensed. Generated arrangements are for personal study and performance only and must not be used commercially. Underlying musical works remain the property of their respective copyright holders.
