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
4. Run `python3 scripts/video_to_tasks.py preferences show` and use saved non-secret preferences as defaults or recommended choices.
5. Run `python3 scripts/video_to_tasks.py prepare`.
6. If no transcript exists and local Whisper is available, run `python3 scripts/video_to_tasks.py transcribe-local --video <video-file-name> --provider whisper`.
7. If OpenAI transcription is needed, ask for explicit approval first and use `.env`; never ask for keys in chat. Tell the user not to paste the key into chat, to add it to `.env`, and to point to the saved file path instead.
8. If no transcript exists and neither local Whisper nor an OpenAI key is ready, ask:

```text
I did not find a transcript or a ready transcription tool. How do you want to proceed?

1. Install/configure local Whisper outside this repo, then I will rerun `check` and use `transcribe-local`.
2. Use OpenAI API transcription. I will run `setup-env` if needed, you add `OPENAI_API_KEY` to `.env` without pasting it into chat, then I will ask for approval before transcribing.
3. Provide a manual transcript file beside the video.
```

9. Run `frame-plan` and `extract-frames`.
10. Inspect transcripts and selected frames together.
11. Infer the video/transcript language and ask which language to use for generated artifacts and external cards:

```text
Which language should I use for the generated artifacts and external cards?

1. Same language as the video/transcript. Recommended: <detected-language>
2. English
3. Portuguese (pt-BR)
```

12. If the user does not choose another language, use the same language as the video/transcript.
13. Write requirements, tasks, QA, and validation notes under `docs/video-to-tasks/output/`.
14. Ask whether extracted frames should be embedded directly in the tasks Markdown file:

```text
Do you want me to add extracted frames directly to the task document?

1. Add frame documentation to the tasks Markdown file. Use this when the task list should be self-contained.
2. Keep frames in the separate evidence file only. Use this when you want a lighter task list.
```

15. If the user chooses option 1, preview with `python3 scripts/video_to_tasks.py task-frame-docs --tasks <tasks-md> --frames <frames-md>`.
16. Add `--confirm` only after the user approves the preview.
17. Ask whether the user wants to upload generated tasks to an external tool:

```text
I can upload the generated tasks to an external tool.

1. Jira

Which tool do you want to use?
```

18. For Jira, verify Atlassian MCP is available in Claude Code. If not, point the user to official Atlassian MCP setup and do not ask for API keys in chat, preferences, generated artifacts, or repo files.
19. Ask which Jira project or board to use, and whether issues should be sent to backlog.
20. Ask whether frame images should be uploaded:

```text
Do you want me to upload extracted frame images to the Jira issues?

1. Attach relevant extracted frame images to the Jira issues. Use this when Jira tickets should be self-contained.
2. Link frame evidence only; do not upload images. Use this when you want lighter Jira tickets.
```

21. Run `python3 scripts/video_to_tasks.py jira-drafts --tasks <tasks-md> --requirements <requirements-md> --frames <frames-md> --video <video-file-name> --project <project> --board <board> --output-language <selected-language>`.
22. If the user chooses frame uploads, add `--attach-frame-images` and optionally `--frame-images-dir <path-to-extracted-frames>`.
23. Show the generated issue titles, bodies, labels, evidence links, and frame attachment decision. Create Jira issues and upload frame images through MCP only after final user approval.
24. After creation, write a Jira upload report with `templates/jira-upload-report-template.md`.
25. Ask how to handle local processing files:

```text
How should I handle local processing files for this video?

1. Delete processing files; keep final artifacts only. Keeps requirements, task lists/cards, QA, validation, Jira drafts, and upload reports. Deletes source video, extracted audio, transcripts, frame plan, and extracted frames.
2. Keep transcripts only. Keeps final artifacts and transcript files. Deletes source video, extracted audio, frame plan, and extracted frames.
3. Keep transcripts and extracted audio. Keeps final artifacts, transcript files, and extracted audio. Deletes source video, frame plan, and extracted frames.
4. Keep everything. Leaves source video, extracted audio, transcripts, frame plan, extracted frames, and final artifacts in place.
```

26. Preview with `python3 scripts/video_to_tasks.py cleanup --video <video-file-name> --policy <final-only|transcripts|transcripts-audio|keep-all>`.
27. Add `--confirm` only after the user approves the preview.

Keep source media and generated media artifacts out of commits.
