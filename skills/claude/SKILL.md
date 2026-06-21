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
4. Run `scripts/video_to_tasks.py preferences show` and use saved non-secret preferences as defaults or recommended choices.
5. Ensure a transcript exists.
6. If no transcript exists and local Whisper is already configured, run `scripts/video_to_tasks.py transcribe-local --video <video-file-name> --provider whisper`; the default VTT output preserves timestamps for frame planning.
7. If no transcript exists, ask the user for a manual transcript or request explicit approval before OpenAI transcription.
8. If OpenAI transcription is needed and `.env` is missing, run `scripts/video_to_tasks.py setup-env` and ask the user to add `OPENAI_API_KEY` to `.env`. Tell the user not to paste the key into chat; ask them to point to the saved file path instead.
9. If no transcript exists and neither local Whisper nor an OpenAI key is ready, ask the user to choose:

```text
I did not find a transcript or a ready transcription tool. How do you want to proceed?

1. Install/configure local Whisper outside this repo, then I will rerun `check` and use `transcribe-local`.
2. Use OpenAI API transcription. I will run `setup-env` if needed, you add `OPENAI_API_KEY` to `.env` without pasting it into chat, then I will ask for approval before transcribing.
3. Provide a manual transcript file beside the video.
```

10. Run `frame-plan` and `extract-frames`.
11. Inspect transcript and selected frames together.
12. Infer the video/transcript language and ask which language to use for generated artifacts and external cards:

```text
Which language should I use for the generated artifacts and external cards?

1. Same language as the video/transcript. Recommended: <detected-language>
2. English
3. Portuguese (pt-BR)
```

13. If the user does not choose another language, use the same language as the video/transcript.
14. Write requirements, tasks, QA, and validation notes under `docs/video-to-tasks/output/`.
15. Ask whether extracted frames should be embedded directly in the tasks Markdown file:

```text
Do you want me to add extracted frames directly to the task document?

1. Add frame documentation to the tasks Markdown file. Use this when the task list should be self-contained.
2. Keep frames in the separate evidence file only. Use this when you want a lighter task list.
```

16. If the user chooses option 1, preview with `scripts/video_to_tasks.py task-frame-docs --tasks <tasks-md> --frames <frames-md>`.
17. Add `--confirm` only after the user approves the preview.
18. Ask whether the user wants to upload generated tasks to an external tool:

```text
I can upload the generated tasks to an external tool.

1. Jira

Which tool do you want to use?
```

19. For Jira, check whether Atlassian MCP is available. If it is not, point the user to the official Atlassian MCP setup for their client and do not ask for API keys in chat, preferences, generated artifacts, or repo files.
20. Ask which Jira project or board to use, and whether issues should be sent to backlog.
21. Ask whether frame images should be uploaded:

```text
Do you want me to upload extracted frame images to the Jira issues?

1. Attach relevant extracted frame images to the Jira issues. Use this when Jira tickets should be self-contained.
2. Link frame evidence only; do not upload images. Use this when you want lighter Jira tickets.
```

22. Run `scripts/video_to_tasks.py jira-drafts --tasks <tasks-md> --requirements <requirements-md> --frames <frames-md> --video <video-file-name> --project <project> --board <board> --output-language <selected-language>`.
23. If the user chooses frame uploads, add `--attach-frame-images` and optionally `--frame-images-dir <path-to-extracted-frames>`.
24. Show the generated issue titles, bodies, labels, evidence links, and frame attachment decision. Create Jira issues and upload frame images through MCP only after final user approval.
25. After creation, write a Jira upload report with `templates/jira-upload-report-template.md`.
26. Ask how to handle local processing files:

```text
How should I handle local processing files for this video?

1. Delete processing files; keep final artifacts only. Keeps requirements, task lists/cards, QA, validation, Jira drafts, and upload reports. Deletes source video, extracted audio, transcripts, frame plan, and extracted frames.
2. Keep transcripts only. Keeps final artifacts and transcript files. Deletes source video, extracted audio, frame plan, and extracted frames.
3. Keep transcripts and extracted audio. Keeps final artifacts, transcript files, and extracted audio. Deletes source video, frame plan, and extracted frames.
4. Keep everything. Leaves source video, extracted audio, transcripts, frame plan, extracted frames, and final artifacts in place.
```

27. Preview with `scripts/video_to_tasks.py cleanup --video <video-file-name> --policy <final-only|transcripts|transcripts-audio|keep-all>`.
28. Add `--confirm` only after the user approves the preview.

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

## Rules

- Treat the transcript as the user intent source.
- Treat frames as visual evidence for spoken references like "this" and "here".
- Do not ask the user to paste API keys into chat; use `.env`.
- If a key or token is needed, tell the user which local ignored file or provider client setup to use, then ask them to point to the file/setup. Never ask them to share the value in chat.
- Do not store secrets in `.video-to-tasks/preferences.json`; preferences are only for non-secret defaults.
- Do not install Whisper from this workflow; use only an externally configured local command.
- Never use transcription APIs without explicit user approval.
- Never commit source videos, audio, transcript files, frame dumps, `.env`, or API keys.
- Never embed extracted frames in task Markdown until the user chooses that option and approves the preview.
- Never create Jira issues or other external tracker cards automatically; use local drafts first and wait for explicit approval.
- Never upload frame images to Jira unless the user explicitly selects frame uploads and approves the final MCP action.
- Never delete videos, audio, transcripts, frame plans, or extracted frames until the user chooses a cleanup option and approves the preview.
