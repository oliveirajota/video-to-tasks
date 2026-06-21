---
name: video-to-tasks
description: Convert a user-recorded walkthrough video into requirements, implementation tasks, QA notes, and validation artifacts. Use when the user provides a screen recording or recorded explanation of desired app, product, UI, bug, or workflow changes and wants Claude to turn it into actionable work.
---

# Video To Tasks

Follow the repository workflow in `README.md`, `docs/workflow.md`, and `docs/transcription.md`.

## Process

1. If the user gives an accessible local path, run `scripts/video_to_tasks.py import --source <path>`.
2. If the path is not accessible, run `scripts/video_to_tasks.py init` and ask the user to place videos under `docs/video-to-tasks/input/`.
3. Run `scripts/video_to_tasks.py check`.
4. Ensure a transcript exists.
5. If no transcript exists and local Whisper is already configured, run `scripts/video_to_tasks.py transcribe-local --video <video-file-name> --provider whisper`; the default VTT output preserves timestamps for frame planning.
6. If no transcript exists, ask the user for a manual transcript or request explicit approval before OpenAI transcription.
7. If OpenAI transcription is needed and `.env` is missing, run `scripts/video_to_tasks.py setup-env` and ask the user to add `OPENAI_API_KEY` to `.env`.
8. Run `frame-plan` and `extract-frames`.
9. Inspect transcript and selected frames together.
10. Write requirements, tasks, QA, and validation notes under `docs/video-to-tasks/output/`.

## Rules

- Treat the transcript as the user intent source.
- Treat frames as visual evidence for spoken references like "this" and "here".
- Do not ask the user to paste API keys into chat; use `.env`.
- Do not install Whisper from this workflow; use only an externally configured local command.
- Never use transcription APIs without explicit user approval.
- Never commit source videos, audio, transcript files, frame dumps, `.env`, or API keys.
