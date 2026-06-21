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

## Recent Updates

### v0.1.0 - Local Whisper Integration

- Added `transcribe-local` for local transcription providers, with Whisper as the first supported provider.
- Local Whisper output now defaults to timestamped VTT so `frame-plan` can extract frames around real spoken moments.
- Added `--output-format vtt|srt|txt` for local transcription output control.
- Added `--command-template` and `VIDEO_TO_TASKS_WHISPER_COMMAND_TEMPLATE` support for custom local runners, including Docker wrappers.
- Updated transcript discovery to prefer timestamped `.transcript.vtt` and `.transcript.srt` files before plain text or Markdown transcripts.
- Updated the transcription docs, roadmap, and agent skills so local transcription sits beside manual transcripts and OpenAI API transcription.
- The repository still does not install Whisper, pull Docker images, or configure CUDA/PyTorch; it only integrates with local transcription commands that are already configured outside the repo.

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
   - Requirements summary.
   - Task list.
   - QA script.
   - Validation notes.
   - Optional issue-card suggestions that can later be copied into tools like Jira, GitHub Issues, Linear, or similar task trackers.

6. **Archive source media**
   - Move source video, extracted audio, and transcript into `docs/video-to-tasks/processed/`.
   - Keep generated work artifacts in `docs/video-to-tasks/output/`.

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
- `docs/integration-roadmap.md`: planned integrations for issue/task trackers such as Jira and GitHub Issues.
- `scripts/`: deterministic helper scripts.
- `templates/`: artifact templates for requirements, tasks, QA, and validation.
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

The default `.gitignore` excludes local workflow input/output media folders.
