---
description: Run the video-to-tasks workflow for a recorded walkthrough.
---

Use the project skill at `.claude/skills/video-to-tasks/SKILL.md` and process the user's recorded walkthrough into task-ready artifacts.

User arguments:

```text
$ARGUMENTS
```

Follow this sequence:

1. If `$ARGUMENTS` contains an accessible file or folder path, run `python3 scripts/video_to_tasks.py import --source <path>`.
2. Otherwise run `python3 scripts/video_to_tasks.py init` and ask the user to place videos in `docs/video-to-tasks/input/`.
3. Run `python3 scripts/video_to_tasks.py check`.
4. Run `python3 scripts/video_to_tasks.py prepare`.
5. If no transcript exists and local Whisper is available, run `python3 scripts/video_to_tasks.py transcribe-local --video <video-file-name> --provider whisper`.
6. If OpenAI transcription is needed, ask for explicit approval first and use `.env`; never ask for keys in chat.
7. Run `frame-plan` and `extract-frames`.
8. Inspect transcripts and selected frames together.
9. Write requirements, tasks, QA, and validation notes under `docs/video-to-tasks/output/`.

Keep source media and generated media artifacts out of commits.
