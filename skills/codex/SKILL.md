---
name: video-to-tasks
description: Convert a user-recorded walkthrough video into requirements, implementation tasks, QA notes, and validation artifacts. Use when the user provides a screen recording or recorded explanation of desired app, product, UI, bug, or workflow changes and wants Codex to turn it into actionable work.
---

# Video To Tasks

Use this skill to follow the `video-to-tasks` workflow. The workflow is transcript-first and evidence-driven.

## Workflow

1. Locate the workflow repo or project root.
   - Prefer the current repo if it contains `docs/video-to-tasks/`.
   - Otherwise create local workflow folders with `scripts/video_to_tasks.py init`.

2. Intake the recording.
   - If the user gives an accessible local path, run `scripts/video_to_tasks.py import --source <path>` to copy it into `docs/video-to-tasks/input/`.
   - If the path is not accessible, run `scripts/video_to_tasks.py init` and ask the user to place videos under `docs/video-to-tasks/input/`.
   - Prefer focused recordings where the user points, marks, and speaks through desired changes.

3. Prepare transcript.
   - Run `scripts/video_to_tasks.py check`.
   - Run `scripts/video_to_tasks.py prepare` to extract local audio.
   - If a local Whisper command or command template is already configured, use `scripts/video_to_tasks.py transcribe-local --video <video-file-name> --provider whisper`; the default VTT output preserves timestamps for frame planning.
   - If OpenAI transcription is needed and `.env` is missing, run `scripts/video_to_tasks.py setup-env` and ask the user to add `OPENAI_API_KEY` to `.env`.
   - Continue only when a transcript exists, or when the user explicitly approves OpenAI transcription.
   - Do not install Whisper from this workflow; use only an externally configured local command.
   - Do not use API transcription without explicit approval.
   - If no transcript exists and neither local Whisper nor an OpenAI key is ready, ask the user to choose:

```text
I did not find a transcript or a ready transcription tool. How do you want to proceed?

1. Install/configure local Whisper outside this repo, then I will rerun `check` and use `transcribe-local`.
2. Use OpenAI API transcription. I will run `setup-env` if needed, you add `OPENAI_API_KEY` to `.env`, then I will ask for approval before transcribing.
3. Provide a manual transcript file beside the video.
```

4. Build evidence.
   - Run `frame-plan` for the target video.
   - Run `extract-frames` to capture targeted frames around transcript-important moments.
   - Inspect selected frames and connect them to transcript lines.

5. Produce artifacts.
   - Write requirements, tasks, QA, and validation notes under `docs/video-to-tasks/output/`.
   - Use `templates/` as the output shape.
   - Keep tasks scoped and tied to transcript/frame evidence.

6. Archive source media only after outputs are saved.
   - Use `scripts/video_to_tasks.py archive --video <video-file-name>`.

## Command Sequence

```bash
python3 scripts/video_to_tasks.py import --source <path>
python3 scripts/video_to_tasks.py check
python3 scripts/video_to_tasks.py prepare
python3 scripts/video_to_tasks.py transcribe-local --video <video-file-name> --provider whisper
python3 scripts/video_to_tasks.py frame-plan --video <video-file-name>
python3 scripts/video_to_tasks.py extract-frames --video <video-file-name>
```

If local Whisper is unavailable, use an existing transcript or request explicit approval before OpenAI transcription:

```bash
python3 scripts/video_to_tasks.py setup-env
python3 scripts/video_to_tasks.py transcribe-openai --video <video-file-name> --confirm-openai
```

## Guardrails

- Do not commit videos, extracted audio, generated transcripts, frame dumps, `.env`, or API keys.
- Do not infer UI details from transcript alone when the user points or says "this/here"; inspect frames.
- Do not create external issue cards automatically unless the user explicitly asks. Issue-card drafts can map to tools like Jira, GitHub Issues, Linear, GitLab Issues, or similar task trackers.
- Attribute the video-inspection pattern to `bradautomates/claude-video` when discussing source inspiration.
