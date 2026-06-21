# video-to-tasks

Turn recorded walkthroughs into structured requirements, implementation tasks, QA notes, and agent-ready workflow artifacts.

`video-to-tasks` is for the common situation where a user can explain the desired change faster by recording a short screenshare than by writing a detailed ticket. The user records the app, page, prototype, or bug state; points at what matters; says what should change; and the workflow turns that recording into usable work artifacts.

## Why This Exists

Generic video inspection tools answer questions like "what is in this video?"

`video-to-tasks` answers a more specific product and engineering question:

```text
What work should be done based on this recorded explanation?
```

The workflow is transcript-first. It extracts or receives the spoken explanation, finds intent-rich moments like "this button", "when I click here", "the problem is here", and "this should become", then extracts frames around those moments. An AI agent reviews the transcript plus the targeted frames to produce requirements, implementation tasks, QA notes, and validation plans.

## Changelog

Release notes live in [CHANGELOG.md](CHANGELOG.md).

## How To Record A Useful Video

Record a short screenshare of the actual thing you want changed:

- Show the current app, page, prototype, bug, design, or workflow.
- Speak naturally and explain what is wrong, what should change, and why it matters.
- Point with the cursor while saying phrases like "this part", "this field", "this button", "after clicking here", "expected result", and "current problem".
- Highlight text, open menus, draw/mark areas, or zoom in when the visual detail matters.
- Show the desired reference state if you have one.
- Keep each recording focused; 2-10 minutes per topic is ideal.
- Record separate videos for unrelated topics, or clearly announce sections.
- Avoid secrets, credentials, private customer data, tokens, passwords, and sensitive dashboards unless they are intentionally sanitized.

If an agent or script can access the recording path, point it at the file or folder and let the workflow organize it:

```bash
python3 scripts/video_to_tasks.py import --source /path/to/recording-or-folder
```

The command copies supported local videos into the managed input folder and also copies matching transcript sidecars when present.

If the path is not accessible, initialize the workflow folders and put recordings manually in:

```text
docs/video-to-tasks/input/
```

## How The Workflow Handles The Video

1. **Prepare the video**
   - Import an accessible recording path into `docs/video-to-tasks/input/`, or create the folder and ask the user to place recordings there.
   - Check local non-secret workflow preferences when present.
   - Extract audio locally with `ffmpeg`.
   - Detect an existing transcript if the user already provided one.

2. **Get a transcript**
   - Use a manually provided transcript when available.
   - Or use a locally configured Whisper-compatible command.
   - Or use OpenAI transcription only when an `OPENAI_API_KEY` exists and the user explicitly approves.
   - If no transcript provider is configured or approved, ask the user to provide a transcript manually.

3. **Find important moments**
   - Scan the transcript for phrases that indicate visual intent, desired behavior, bugs, clicks, buttons, fields, errors, reloads, and expected results.
   - Build a timestamp plan from those transcript moments.

4. **Extract targeted frames**
   - Extract frames around the important timestamps instead of sampling the whole video blindly.
   - Use frames to ground phrases like "this area" in concrete UI evidence.

5. **Create work artifacts**
   - Ask which language to use for requirements, tasks, QA notes, validation notes, and external card drafts.
   - Prefer the same language as the video/transcript unless the user chooses another language.
   - Requirements summary.
   - Task list.
   - QA script.
   - Validation notes.
   - Optional Jira issue drafts that can be reviewed before an agent creates issues through an approved MCP action.

6. **Choose what to keep**
   - Ask whether to keep or delete local processing files after outputs are confirmed.
   - Always keep final work artifacts: requirements, task lists/cards, QA notes, validation notes, Jira drafts, and upload reports.
   - Use the selected retention policy to keep or delete source video, extracted audio, transcripts, frame plans, and extracted frame dumps.

## Relationship To `claude-video`

The video inspection pattern is inspired by [bradautomates/claude-video](https://github.com/bradautomates/claude-video) by Bradley Bonanno, licensed under MIT.

`claude-video` makes video inspectable by agents through downloaded/local video handling, transcript/caption support, and extracted frames.

`video-to-tasks` uses the best parts of that pattern but changes the workflow:

| Area | `claude-video` / watch-video style | `video-to-tasks` |
| --- | --- | --- |
| Main goal | Help an agent watch or summarize a video | Convert a recorded explanation into work |
| Transcript role | Evidence stream alongside frames | Organizing spine of the workflow |
| Frame strategy | Broad frame sampling by duration/fps budget | Targeted frames around transcript-important moments |
| User input | Any video or URL | Intentional walkthrough of desired changes |
| Output | Video report or answer | Requirements, tasks, QA, validation notes |

See [NOTICE.md](NOTICE.md) and [docs/watch-video-attribution.md](docs/watch-video-attribution.md).

## Quick Start

```bash
python3 scripts/video_to_tasks.py init
```

Import an accessible local recording:

```bash
python3 scripts/video_to_tasks.py import --source /path/to/recording-or-folder
```

If the path is not accessible, add a video manually to:

```text
docs/video-to-tasks/input/
```

Then run:

```bash
python3 scripts/video_to_tasks.py check
python3 scripts/video_to_tasks.py preferences show
python3 scripts/video_to_tasks.py prepare
python3 scripts/video_to_tasks.py frame-plan --video <video-file-name>
python3 scripts/video_to_tasks.py extract-frames --video <video-file-name>
```

If a transcript is missing, add a transcript file manually, use a local transcription integration, or use OpenAI transcription after explicit approval.

Use local Whisper when it is already installed or configured outside this repo:

```bash
python3 scripts/video_to_tasks.py transcribe-local --video <video-file-name> --provider whisper
```

Local Whisper defaults to `--output-format vtt`, preserving timestamps for `frame-plan`.

For non-default local setups, including Docker-based Whisper wrappers, provide a command template:

```bash
python3 scripts/video_to_tasks.py transcribe-local --video <video-file-name> --command-template 'whisper {audio} --model {model} --output_dir {output_dir} --output_format {output_format}'
```

This repository only integrates with local transcription commands; it does not install or configure Whisper. Use the upstream [OpenAI Whisper](https://github.com/openai/whisper), [faster-whisper](https://github.com/SYSTRAN/faster-whisper), or [whisper.cpp](https://github.com/ggml-org/whisper.cpp) documentation for installation/runtime setup.

To use OpenAI transcription instead, create a local `.env` file:

```bash
python3 scripts/video_to_tasks.py setup-env
```

Add `OPENAI_API_KEY` to `.env`, then run OpenAI transcription only after approving API use for the video:

```bash
python3 scripts/video_to_tasks.py transcribe-openai --video <video-file-name> --confirm-openai
```

Never paste API keys into chat. Put keys in local ignored files such as `.env`, then point the agent to the file path.

Create local non-secret preferences when you want future runs to remember defaults:

```bash
python3 scripts/video_to_tasks.py preferences init
python3 scripts/video_to_tasks.py preferences set --key artifacts.output_language --value pt-BR
python3 scripts/video_to_tasks.py preferences show
```

Preferences live in `.video-to-tasks/preferences.json`, which is ignored by git. They can store defaults such as output language, Jira project/board, frame handling, and cleanup policy. They must not store API keys, tokens, passwords, cookies, MCP auth data, or Jira credentials. See [docs/preferences.md](docs/preferences.md).

`jira-drafts` uses saved Jira/language/frame-upload defaults when matching command flags are omitted. `cleanup` can use a saved `cleanup.policy` when `--policy` is omitted, but it still previews first and deletes only with `--confirm`.

Create local Jira issue drafts from a generated task checklist:

```bash
python3 scripts/video_to_tasks.py jira-drafts --tasks docs/video-to-tasks/output/<name>-tasks.md --output-language "same as source video/transcript"
```

Jira drafts are preview artifacts. Agents should create Jira issues only after the user chooses Jira, confirms the target project or board, decides whether to send issues to backlog, chooses whether frame images should be attached, reviews the drafts, and explicitly approves MCP creation. See [docs/jira-integration.md](docs/jira-integration.md).

Before embedding frames directly in the task list, ask whether the user wants that:

```text
Do you want me to add extracted frames directly to the task document?

1. Add frame documentation to the tasks Markdown file. Use this when the task list should be self-contained.
2. Keep frames in the separate evidence file only. Use this when you want a lighter task list.
```

Preview the task document update first:

```bash
python3 scripts/video_to_tasks.py task-frame-docs --tasks docs/video-to-tasks/output/<name>-tasks.md --frames docs/video-to-tasks/output/<name>-frames.md
```

Apply it only after approval:

```bash
python3 scripts/video_to_tasks.py task-frame-docs --tasks docs/video-to-tasks/output/<name>-tasks.md --frames docs/video-to-tasks/output/<name>-frames.md --confirm
```

After outputs are confirmed, choose what to keep from local processing files:

```text
How should I handle local processing files for this video?

1. Delete processing files; keep final artifacts only. Keeps requirements, task lists/cards, QA, validation, Jira drafts, and upload reports. Deletes source video, extracted audio, transcripts, frame plan, and extracted frames.
2. Keep transcripts only. Keeps final artifacts and transcript files. Deletes source video, extracted audio, frame plan, and extracted frames.
3. Keep transcripts and extracted audio. Keeps final artifacts, transcript files, and extracted audio. Deletes source video, frame plan, and extracted frames.
4. Keep everything. Leaves source video, extracted audio, transcripts, frame plan, extracted frames, and final artifacts in place.
```

Preview cleanup first:

```bash
python3 scripts/video_to_tasks.py cleanup --video <video-file-name> --policy final-only
```

Apply cleanup only after the user confirms:

```bash
python3 scripts/video_to_tasks.py cleanup --video <video-file-name> --policy final-only --confirm
```

Accepted transcript names include:

```text
<video-stem>.transcript.md
<video-stem>.transcript.txt
<video-stem>.transcript.srt
<video-stem>.transcript.vtt
<video-stem>_transcript.md
<video-stem>_transcript.txt
<video-stem>_transcript.srt
<video-stem>_transcript.vtt
<video-stem>.md
<video-stem>.txt
<video-stem>.srt
<video-stem>.vtt
```

## Repository Contents

- `docs/`: workflow documentation, including the transcription integration roadmap.
- `docs/agent-workflows.md`: Codex and Claude Code workflow entrypoints.
- `docs/integration-roadmap.md`: current and planned integrations for issue/task trackers.
- `docs/jira-integration.md`: Jira draft generation and Atlassian MCP upload workflow.
- `docs/preferences.md`: local non-secret preference storage and secret-handling rules.
- `CHANGELOG.md`: versioned release notes.
- `scripts/`: deterministic helper scripts.
- `templates/`: artifact templates for requirements, tasks, QA, validation, Jira drafts, upload reports, and preferences.
- `skills/`: portable Codex and Claude adapter skills.
- `.claude/`: project-level Claude Code skill and `/video-to-tasks` command.
- `vendor/claude-video/`: attribution and upstream license for the originating video-inspection pattern.

## Agent Workflows

Codex and Claude Code can run the same workflow through repository-provided adapters:

- Codex skill adapter: `skills/codex/SKILL.md`
- Claude Code project skill: `.claude/skills/video-to-tasks/SKILL.md`
- Claude Code slash command: `.claude/commands/video-to-tasks.md`

See [docs/agent-workflows.md](docs/agent-workflows.md) for the canonical agent command sequence and guardrails.

## Privacy

Do not commit source recordings, extracted audio, generated transcripts, temporary frames, `.env` files, or API keys.

The default `.gitignore` excludes local workflow input/output media folders and `.video-to-tasks/` preferences.
