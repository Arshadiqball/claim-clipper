# claim-clipper

A transcript becomes clips. Each clip carries one claim, the source line, a timestamp, a new first sentence, and a caption.

The script is the gate. A sentence with no source span never enters the list.

## Hard rule

A sentence with no source span never enters the clip. Every number in the claim, the first line, and the caption has to be in the source.

## Install

```bash
npx skills add Arshadiqball/claim-clipper
```

Manual:

```bash
cp -r skills/claim-clipper ~/.claude/skills/claim-clipper
```

## Command

```bash
python skills/claim-clipper/scripts/clipper.py check skills/claim-clipper/examples/clips.json
```

Ship the `clips` array. Those objects have `supported: true`. `rejected` does not ship. The clip's start and end must cover the transcript segment that contains the source.

## Test

```bash
python -m unittest discover -s tests -v
```

Python 3.11 or newer. The standard library is enough.

## What it does not do

It does not download video, call a transcript API, or upload a clip.
