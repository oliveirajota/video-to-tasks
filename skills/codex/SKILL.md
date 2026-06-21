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
   - Run `scripts/video_to_tasks.py preferences show` and use saved non-secret preferences as defaults or recommended choices.
   - Run `scripts/video_to_tasks.py prepare` to extract local audio.
   - If a local Whisper command or command template is already configured, use `scripts/video_to_tasks.py transcribe-local --video <video-file-name> --provider whisper`; the default VTT output preserves timestamps for frame planning.
   - If OpenAI transcription is needed and `.env` is missing, run `scripts/video_to_tasks.py setup-env` and ask the user to add `OPENAI_API_KEY` to `.env`. Tell the user not to paste the key into chat; ask them to point to the saved file path instead.
   - Continue only when a transcript exists, or when the user explicitly approves OpenAI transcription.
   - Do not install Whisper from this workflow; use only an externally configured local command.
   - Do not use API transcription without explicit approval.
   - If no transcript exists and neither local Whisper nor an OpenAI key is ready, ask the user to choose:

```text
I did not find a transcript or a ready transcription tool. How do you want to proceed?

1. Install/configure local Whisper outside this repo, then I will rerun `check` and use `transcribe-local`.
2. Use OpenAI API transcription. I will run `setup-env` if needed, you add `OPENAI_API_KEY` to `.env` without pasting it into chat, then I will ask for approval before transcribing.
3. Provide a manual transcript file beside the video.
```

4. Build evidence.
   - Run `frame-plan` for the target video.
   - Run `extract-frames` to capture targeted frames around transcript-important moments.
   - Inspect selected frames and connect them to transcript lines.

5. Produce artifacts.
   - Before writing artifacts, infer the video/transcript language and ask:

```text
Which language should I use for the generated artifacts and external cards?

1. Same language as the video/transcript. Recommended: <detected-language>
2. English
3. Portuguese (pt-BR)
```

   - If the user does not choose another language, use the same language as the video/transcript.
   - Write requirements, tasks, QA, and validation notes under `docs/video-to-tasks/output/`.
   - Use `templates/` as the output shape.
   - Keep tasks scoped and tied to transcript/frame evidence.
   - Ask before embedding extracted frames directly in the tasks Markdown file:

```text
Do you want me to add extracted frames directly to the task document?

1. Add frame documentation to the tasks Markdown file. Use this when the task list should be self-contained.
2. Keep frames in the separate evidence file only. Use this when you want a lighter task list.
```

   - If the user chooses option 1, preview with `scripts/video_to_tasks.py task-frame-docs --tasks <tasks-md> --frames <frames-md>`.
   - Add `--confirm` only after the user approves the preview.

6. Offer external upload only after task artifacts are ready.
   - Ask the user:

```text
I can upload the generated tasks to an external tool.

1. Jira

Which tool do you want to use?
```

   - For Jira, check whether Atlassian MCP is available in the active client.
   - If MCP is unavailable, point the user to the official Atlassian MCP setup for their client; do not collect or store Jira API keys in this repo, preferences, generated artifacts, or chat.
   - Ask which Jira project or board to use, and whether the issues should be sent to backlog.
   - Ask whether frame images should be uploaded:

```text
Do you want me to upload extracted frame images to the Jira issues?

1. Attach relevant extracted frame images to the Jira issues. Use this when Jira tickets should be self-contained.
2. Link frame evidence only; do not upload images. Use this when you want lighter Jira tickets.
```

   - Generate local drafts with `scripts/video_to_tasks.py jira-drafts --tasks <tasks-md> --requirements <requirements-md> --frames <frames-md> --video <video-file-name> --project <project> --board <board> --output-language <selected-language>`.
   - If the user chooses frame uploads, add `--attach-frame-images` and optionally `--frame-images-dir <path-to-extracted-frames>`.
   - Show the generated issue titles, bodies, labels, evidence links, and frame attachment decision.
   - Create Jira issues and upload frame images through MCP only after the user gives final approval.
   - Write a Jira upload report with `templates/jira-upload-report-template.md` after creation.

7. Ask what to keep after outputs are confirmed.
   - Ask:

```text
How should I handle local processing files for this video?

1. Delete processing files; keep final artifacts only. Keeps requirements, task lists/cards, QA, validation, Jira drafts, and upload reports. Deletes source video, extracted audio, transcripts, frame plan, and extracted frames.
2. Keep transcripts only. Keeps final artifacts and transcript files. Deletes source video, extracted audio, frame plan, and extracted frames.
3. Keep transcripts and extracted audio. Keeps final artifacts, transcript files, and extracted audio. Deletes source video, frame plan, and extracted frames.
4. Keep everything. Leaves source video, extracted audio, transcripts, frame plan, extracted frames, and final artifacts in place.
```

   - Preview with `scripts/video_to_tasks.py cleanup --video <video-file-name> --policy <final-only|transcripts|transcripts-audio|keep-all>`.
   - Add `--confirm` only after the user approves the preview.

## Command Sequence

```bash
python3 scripts/video_to_tasks.py import --source <path>
python3 scripts/video_to_tasks.py check
python3 scripts/video_to_tasks.py preferences show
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
- Do not ask the user to paste keys, tokens, cookies, passwords, Jira credentials, or MCP auth data into chat. Tell the user which local ignored file or client setup to use, then ask them to point to that file/setup.
- Do not store secrets in `.video-to-tasks/preferences.json`; preferences are only for non-secret defaults.
- Do not infer UI details from transcript alone when the user points or says "this/here"; inspect frames.
- Do not embed extracted frames in task Markdown until the user chooses that option and approves the preview.
- Do not create external issue cards automatically. Jira drafts are local previews; Jira creation requires explicit approval and should use the user's configured MCP client.
- Do not upload frame images to Jira unless the user explicitly selects frame uploads and approves the final MCP action.
- Do not delete videos, audio, transcripts, frame plans, or extracted frames until the user chooses a cleanup option and approves the preview.
- Attribute the video-inspection pattern to `bradautomates/claude-video` when discussing source inspiration.
