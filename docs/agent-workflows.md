# Agent Workflows

`video-to-tasks` includes agent-facing entrypoints for Codex and Claude Code. These entrypoints are workflow adapters; they do not install Whisper, configure provider credentials, or create external issue cards automatically.

## Codex

- Skill adapter: `skills/codex/SKILL.md`
- UI metadata: `skills/codex/agents/openai.yaml`

Use the Codex skill when a user provides a recorded walkthrough and wants requirements, tasks, QA notes, validation notes, or issue-card drafts. The skill follows the repository workflow:

```bash
python3 scripts/video_to_tasks.py import --source <path>
python3 scripts/video_to_tasks.py check
python3 scripts/video_to_tasks.py preferences show
python3 scripts/video_to_tasks.py prepare
python3 scripts/video_to_tasks.py transcribe-local --video <video-file-name> --provider whisper
python3 scripts/video_to_tasks.py frame-plan --video <video-file-name>
python3 scripts/video_to_tasks.py extract-frames --video <video-file-name>
```

If local Whisper is unavailable, use an existing manual transcript or ask for explicit approval before using OpenAI transcription.

If no transcript exists and no transcription path is ready, agents should stop and offer the user a concrete choice instead of guessing:

```text
I did not find a transcript or a ready transcription tool. How do you want to proceed?

1. Install/configure local Whisper outside this repo, then I will rerun `check` and use `transcribe-local`.
2. Use OpenAI API transcription. I will run `setup-env` if needed, you add `OPENAI_API_KEY` to `.env`, and you should not paste the key into chat. Then I will ask for approval before transcribing.
3. Provide a manual transcript file beside the video.
```

## Claude Code

- Project skill: `.claude/skills/video-to-tasks/SKILL.md`
- Project slash command: `.claude/commands/video-to-tasks.md`
- Portable adapter: `skills/claude/SKILL.md`

In Claude Code, invoke the workflow with:

```text
/video-to-tasks <path-or-request>
```

The command imports accessible local recordings, reads non-secret preferences when present, prepares audio, uses local Whisper when configured, builds a frame plan, extracts evidence frames, and writes task-ready artifacts under `docs/video-to-tasks/output/`.

Read preferences near the start:

```bash
python3 scripts/video_to_tasks.py preferences show
```

Use saved preferences as defaults or recommended choices. Do not store secrets in preferences, and do not let preferences bypass explicit approval for external or destructive actions.

`jira-drafts` can inherit saved Jira, language, and frame-upload defaults when command flags are omitted. `cleanup` can inherit `cleanup.policy` when `--policy` is omitted, but still needs preview and explicit approval before deletion.

Before writing requirements, tasks, QA notes, validation notes, or issue-card drafts, agents should infer the video/transcript language and ask:

```text
Which language should I use for the generated artifacts and external cards?

1. Same language as the video/transcript. Recommended: <detected-language>
2. English
3. Portuguese (pt-BR)
```

If the user does not choose another language, use the same language as the video/transcript.

Before embedding extracted frames directly in the tasks Markdown file, ask:

```text
Do you want me to add extracted frames directly to the task document?

1. Add frame documentation to the tasks Markdown file. Use this when the task list should be self-contained.
2. Keep frames in the separate evidence file only. Use this when you want a lighter task list.
```

Use option 1 only when the user chooses it. Preview first:

```bash
python3 scripts/video_to_tasks.py task-frame-docs --tasks docs/video-to-tasks/output/<name>-tasks.md --frames docs/video-to-tasks/output/<name>-frames.md
```

Apply only after explicit approval:

```bash
python3 scripts/video_to_tasks.py task-frame-docs --tasks docs/video-to-tasks/output/<name>-tasks.md --frames docs/video-to-tasks/output/<name>-frames.md --confirm
```

## External Uploads

After requirements and task artifacts are ready, agents may offer an external upload step:

```text
I can upload the generated tasks to an external tool.

1. Jira

Which tool do you want to use?
```

For Jira:

1. Check whether Atlassian MCP is available in the active client.
2. If MCP is unavailable, point the user to the official Atlassian MCP setup for their client. Do not ask the user to paste API keys into chat.
3. Ask for the Jira project or board, and ask whether the issues should be sent to backlog.
4. Ask whether to attach extracted frame images to the Jira issues:

```text
Do you want me to upload extracted frame images to the Jira issues?

1. Attach relevant extracted frame images to the Jira issues. Use this when Jira tickets should be self-contained.
2. Link frame evidence only; do not upload images. Use this when you want lighter Jira tickets.
```

Use option 1 only when the user chooses it.

5. Generate local drafts:

```bash
python3 scripts/video_to_tasks.py jira-drafts \
  --tasks docs/video-to-tasks/output/<name>-tasks.md \
  --requirements docs/video-to-tasks/output/<name>-requirements.md \
  --frames docs/video-to-tasks/output/<name>-frames.md \
  --video <video-file-name> \
  --project <jira-project-key-or-name> \
  --board <jira-board-name-or-id> \
  --output-language "<selected-language>"
```

If the user chooses frame uploads, add `--attach-frame-images` and optionally `--frame-images-dir <path-to-extracted-frames>`.

6. Show the generated draft titles, bodies, labels, evidence links, and frame attachment decision.
7. Ask for final approval before creating any Jira issues or uploading frame images through MCP.
8. After creation, write a Jira upload report using `templates/jira-upload-report-template.md`.

See [jira-integration.md](jira-integration.md).

## Retention Cleanup

After outputs are confirmed, ask:

```text
How should I handle local processing files for this video?

1. Delete processing files; keep final artifacts only. Keeps requirements, task lists/cards, QA, validation, Jira drafts, and upload reports. Deletes source video, extracted audio, transcripts, frame plan, and extracted frames.
2. Keep transcripts only. Keeps final artifacts and transcript files. Deletes source video, extracted audio, frame plan, and extracted frames.
3. Keep transcripts and extracted audio. Keeps final artifacts, transcript files, and extracted audio. Deletes source video, frame plan, and extracted frames.
4. Keep everything. Leaves source video, extracted audio, transcripts, frame plan, extracted frames, and final artifacts in place.
```

Preview the chosen cleanup policy first:

```bash
python3 scripts/video_to_tasks.py cleanup --video <video-file-name> --policy <final-only|transcripts|transcripts-audio|keep-all>
```

Apply cleanup only after explicit user approval:

```bash
python3 scripts/video_to_tasks.py cleanup --video <video-file-name> --policy <final-only|transcripts|transcripts-audio|keep-all> --confirm
```

## Shared Rules

- Prefer manual or local transcription for sensitive recordings.
- Use OpenAI transcription only with explicit user approval.
- Keep API keys in `.env`; never paste them into chat or generated artifacts.
- If a key is needed, tell the user which local ignored file to edit, such as `.env`, and ask them to point the agent to the file path rather than sharing the key value.
- Do not commit source media, audio, transcripts, frames, `.env`, or provider secrets.
- Do not store API keys, OAuth tokens, passwords, cookies, Jira credentials, or MCP auth data in `.video-to-tasks/preferences.json`.
- External tracker cards are opt-in; produce portable issue-card drafts and create cards only after explicit user approval.
- Never delete local processing files without showing the cleanup preview and receiving explicit approval.
