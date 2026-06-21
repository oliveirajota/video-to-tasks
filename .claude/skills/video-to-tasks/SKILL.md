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
   - Run `python3 scripts/video_to_tasks.py preferences show` and use saved non-secret preferences as defaults or recommended choices.
   - Run `python3 scripts/video_to_tasks.py prepare`.
   - If no transcript exists and local Whisper is available, run `python3 scripts/video_to_tasks.py transcribe-local --video <video-file-name> --provider whisper`.
   - If OpenAI transcription is needed, use it only after explicit user approval and only after the user adds `OPENAI_API_KEY` to `.env`. Tell the user not to paste the key into chat; ask them to point to the saved file path instead.
   - If no transcript exists and neither local Whisper nor an OpenAI key is ready, stop and ask the user:

```text
I did not find a transcript or a ready transcription tool. How do you want to proceed?

1. Install/configure local Whisper outside this repo, then I will rerun `check` and use `transcribe-local`.
2. Use OpenAI API transcription. I will run `setup-env` if needed, you add `OPENAI_API_KEY` to `.env` without pasting it into chat, then I will ask for approval before transcribing.
3. Provide a manual transcript file beside the video.
```

3. Build visual evidence.
   - Run `python3 scripts/video_to_tasks.py frame-plan --video <video-file-name>`.
   - Run `python3 scripts/video_to_tasks.py extract-frames --video <video-file-name>`.
   - Inspect transcript and selected frames together before writing requirements.

4. Produce artifacts.
   - Before writing artifacts, infer the video/transcript language and ask:

```text
Which language should I use for the generated artifacts and external cards?

1. Same language as the video/transcript. Recommended: <detected-language>
2. English
3. Portuguese (pt-BR)
```

   - If the user does not choose another language, use the same language as the video/transcript.
   - Write requirements, tasks, QA, and validation notes under `docs/video-to-tasks/output/`.
   - Use `templates/` for output shape.
   - Create issue-card drafts only when requested; do not create external tracker cards automatically.
   - Ask before embedding extracted frames directly in the tasks Markdown file:

```text
Do you want me to add extracted frames directly to the task document?

1. Add frame documentation to the tasks Markdown file. Use this when the task list should be self-contained.
2. Keep frames in the separate evidence file only. Use this when you want a lighter task list.
```

   - If the user chooses option 1, preview with `python3 scripts/video_to_tasks.py task-frame-docs --tasks <tasks-md> --frames <frames-md>`.
   - Add `--confirm` only after the user approves the preview.

5. Offer external upload only after task artifacts are ready.
   - Ask:

```text
I can upload the generated tasks to an external tool.

1. Jira

Which tool do you want to use?
```

   - For Jira, check whether Atlassian MCP is available in Claude Code.
   - If MCP is unavailable, point the user to the official Atlassian MCP setup; do not ask the user to paste API keys into chat, preferences, generated artifacts, or repo files.
   - Ask which Jira project or board to use, and whether the issues should be sent to backlog.
   - Ask whether frame images should be uploaded:

```text
Do you want me to upload extracted frame images to the Jira issues?

1. Attach relevant extracted frame images to the Jira issues. Use this when Jira tickets should be self-contained.
2. Link frame evidence only; do not upload images. Use this when you want lighter Jira tickets.
```

   - Run `python3 scripts/video_to_tasks.py jira-drafts --tasks <tasks-md> --requirements <requirements-md> --frames <frames-md> --video <video-file-name> --project <project> --board <board> --output-language <selected-language>`.
   - If the user chooses frame uploads, add `--attach-frame-images` and optionally `--frame-images-dir <path-to-extracted-frames>`.
   - Show the generated issue titles, bodies, labels, evidence links, and frame attachment decision.
   - Create Jira issues and upload frame images through MCP only after final user approval.
   - Write a Jira upload report with `templates/jira-upload-report-template.md` after creation.

6. Ask what to keep after outputs are confirmed.
   - Ask:

```text
How should I handle local processing files for this video?

1. Delete processing files; keep final artifacts only. Keeps requirements, task lists/cards, QA, validation, Jira drafts, and upload reports. Deletes source video, extracted audio, transcripts, frame plan, and extracted frames.
2. Keep transcripts only. Keeps final artifacts and transcript files. Deletes source video, extracted audio, frame plan, and extracted frames.
3. Keep transcripts and extracted audio. Keeps final artifacts, transcript files, and extracted audio. Deletes source video, frame plan, and extracted frames.
4. Keep everything. Leaves source video, extracted audio, transcripts, frame plan, extracted frames, and final artifacts in place.
```

   - Preview with `python3 scripts/video_to_tasks.py cleanup --video <video-file-name> --policy <final-only|transcripts|transcripts-audio|keep-all>`.
   - Add `--confirm` only after the user approves the preview.

## Guardrails

- Do not install Whisper from this workflow; use only a locally configured command.
- Do not ask the user to paste API keys into chat.
- If a key or token is needed, tell the user which local ignored file or provider client setup to use, then ask them to point to the file/setup. Never ask them to share the value in chat.
- Do not store secrets in `.video-to-tasks/preferences.json`; preferences are only for non-secret defaults.
- Do not commit source videos, extracted audio, generated transcripts, frame dumps, `.env`, or API keys.
- Do not infer UI details from transcript alone when the user points or says "this" or "here"; inspect frames.
- Do not embed extracted frames in task Markdown until the user chooses that option and approves the preview.
- Do not create Jira issues or other external tracker cards automatically; use local drafts first and wait for explicit approval.
- Do not upload frame images to Jira unless the user explicitly selects frame uploads and approves the final MCP action.
- Do not delete videos, audio, transcripts, frame plans, or extracted frames until the user chooses a cleanup option and approves the preview.
