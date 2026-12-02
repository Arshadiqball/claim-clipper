---
name: claim-clipper
description: Cuts a transcript into clips that each carry one sourced claim, a timestamp, a new first sentence, and a caption. Use when clipping a podcast, a YouTube video, or a transcript. A sentence with no source span never enters the clip.
license: MIT
---

# Claim clipper

The script is the gate. A sentence with no source span never enters the clip. Do not upload the clip.

## Ask for these inputs

A transcript as segments. Each segment needs `start`, `text`, and `end` when the user has it. Timestamps may be `HH:MM:SS`, `MM:SS`, or seconds.

Do not invent a line that is not in the transcript. Do not invent a number.

## Draft this JSON

```json
{
  "transcript": [
    {"start": "00:00:40", "end": "00:00:48", "text": "the spoken line"}
  ],
  "clips": [
    {
      "start": "00:00:40",
      "end": "00:00:48",
      "claim": "one sentence carried by the clip",
      "source": "a verbatim span from one transcript segment",
      "first_sentence": "a new first line, not a copy of the claim",
      "caption": "the caption"
    }
  ]
}
```

`source` is copied from one segment. `claim` is that sentence or a close paraphrase: at least half of its content words are in the source, and every number in the claim, the first sentence, and the caption is already in the source. The clip's start and end must cover that segment.

## Check

From this skill directory:

```bash
python scripts/clipper.py check clips.json
```

Ship only the objects in `clips`. Those have `supported: true`. Anything in `rejected` does not ship. If `pass` is false, fix the draft and run the script again.

## Show this, then stop

For each kept clip:

```markdown
00:00:40–00:00:48
First line: ...
Claim: ...
Source: ...
Caption: ...
```

Ask: Ship it, or change it?

Do not upload, schedule, or post the clip.
