---
name: video-to-tasks
description: Convert a recorded walkthrough video into requirements, implementation tasks, QA notes, validation artifacts, and optional issue-card drafts. Use when a user provides a screen recording or recorded explanation of desired app, product, UI, bug, or workflow changes.
---

# Video To Tasks

Follow this repository's transcript-first workflow. Prefer the local files and scripts in this repo over ad hoc processing.

## Workflow

1. Intake the recording.
   - If the user gives an accessible local path, run `python3 scripts/video_to_tasks.py import --source <path>`.
   - If not, run `python3 scripts/video_to_tasks.py init` and ask the user to place recordings in `docs/video-to-tasks/input/`.

2. Prepare transcript evidence.
   - Run `python3 scripts/video_to_tasks.py check`.
   - Run `python3 scripts/video_to_tasks.py prepare`.
   - If no transcript exists and local Whisper is available, run `python3 scripts/video_to_tasks.py transcribe-local --video <video-file-name> --provider whisper`.
   - If OpenAI transcription is needed, use it only after explicit user approval and only after the user adds `OPENAI_API_KEY` to `.env`.
   - If no transcript exists and neither local Whisper nor an OpenAI key is ready, stop and ask the user:

```text
I did not find a transcript or a ready transcription tool. How do you want to proceed?

1. Install/configure local Whisper outside this repo, then I will rerun `check` and use `transcribe-local`.
2. Use OpenAI API transcription. I will run `setup-env` if needed, you add `OPENAI_API_KEY` to `.env`, then I will ask for approval before transcribing.
3. Provide a manual transcript file beside the video.
```

3. Build visual evidence.
   - Run `python3 scripts/video_to_tasks.py frame-plan --video <video-file-name>`.
   - Run `python3 scripts/video_to_tasks.py extract-frames --video <video-file-name>`.
   - Inspect transcript and selected frames together before writing requirements.

4. Produce artifacts.
   - Write requirements, tasks, QA, and validation notes under `docs/video-to-tasks/output/`.
   - Use `templates/` for output shape.
   - Create issue-card drafts only when requested; do not create external tracker cards automatically.

5. Archive only when the user asks or after outputs are confirmed.
   - Run `python3 scripts/video_to_tasks.py archive --video <video-file-name>`.

## Guardrails

- Do not install Whisper from this workflow; use only a locally configured command.
- Do not ask the user to paste API keys into chat.
- Do not commit source videos, extracted audio, generated transcripts, frame dumps, `.env`, or API keys.
- Do not infer UI details from transcript alone when the user points or says "this" or "here"; inspect frames.
