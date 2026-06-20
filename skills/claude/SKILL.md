---
name: video-to-tasks
description: Convert a user-recorded walkthrough video into requirements, implementation tasks, QA notes, and validation artifacts. Use when the user provides a screen recording or recorded explanation of desired app, product, UI, bug, or workflow changes and wants Claude to turn it into actionable work.
---

# Video To Tasks

Follow the repository workflow in `README.md`, `docs/workflow.md`, and `docs/transcription.md`.

## Process

1. Confirm the recording is under `docs/video-to-tasks/input/`.
2. Run `scripts/video_to_tasks.py check`.
3. Ensure a transcript exists.
4. If no transcript exists, ask the user for a manual transcript or request explicit approval before OpenAI transcription.
5. Run `frame-plan` and `extract-frames`.
6. Inspect transcript and selected frames together.
7. Write requirements, tasks, QA, and validation notes under `docs/video-to-tasks/output/`.

## Rules

- Treat the transcript as the user intent source.
- Treat frames as visual evidence for spoken references like "this" and "here".
- Never use transcription APIs without explicit user approval.
- Never commit source videos, audio, transcript files, frame dumps, `.env`, or API keys.
