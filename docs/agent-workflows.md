# Agent Workflows

`video-to-tasks` includes agent-facing entrypoints for Codex and Claude Code. These entrypoints are workflow adapters; they do not install Whisper, configure provider credentials, or create external issue cards automatically.

## Codex

- Skill adapter: `skills/codex/SKILL.md`
- UI metadata: `skills/codex/agents/openai.yaml`

Use the Codex skill when a user provides a recorded walkthrough and wants requirements, tasks, QA notes, validation notes, or issue-card drafts. The skill follows the repository workflow:

```bash
python3 scripts/video_to_tasks.py import --source <path>
python3 scripts/video_to_tasks.py check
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
2. Use OpenAI API transcription. I will run `setup-env` if needed, you add `OPENAI_API_KEY` to `.env`, then I will ask for approval before transcribing.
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

The command imports accessible local recordings, prepares audio, uses local Whisper when configured, builds a frame plan, extracts evidence frames, and writes task-ready artifacts under `docs/video-to-tasks/output/`.

## Shared Rules

- Prefer manual or local transcription for sensitive recordings.
- Use OpenAI transcription only with explicit user approval.
- Keep API keys in `.env`; never paste them into chat or generated artifacts.
- Do not commit source media, audio, transcripts, frames, `.env`, or provider secrets.
- External tracker cards are opt-in; produce portable issue-card drafts unless the user explicitly requests integration with a tracker.
