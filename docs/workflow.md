# Workflow

`video-to-tasks` converts a recorded explanation into implementation artifacts.

## 1. Intake

The workflow uses a managed input folder:

```text
docs/video-to-tasks/input/
```

If the user provides a path that the agent or script can access, import it first:

```bash
python3 scripts/video_to_tasks.py import --source /path/to/recording-or-folder
```

If the path is not accessible, the workflow creates the input folder and asks the user to place one or more recordings there manually.

The workflow checks for:

- supported video files
- existing transcripts
- available local dependencies such as `ffmpeg` and `ffprobe`
- optional local Whisper command availability
- optional OpenAI API key presence without printing the key
- optional local preferences in `.video-to-tasks/preferences.json`

Read non-secret preferences near the start:

```bash
python3 scripts/video_to_tasks.py preferences show
```

Use saved preferences as defaults or recommended choices. Do not use preferences to bypass explicit approval for API transcription, Jira issue creation, Jira frame uploads, task-frame embedding, or cleanup deletion.

Some helper commands can read saved defaults directly: `jira-drafts` can use saved Jira, language, and frame-upload defaults, and `cleanup` can use saved `cleanup.policy` when `--policy` is omitted. Commands still preview or require explicit confirmation for risky actions.

## 2. Transcript

The transcript is required because it captures the user's intent.

Supported transcript paths:

- manual transcript beside the video
- local Whisper transcription through an externally configured command
- OpenAI transcription only after explicit user approval

When local Whisper is already installed or configured, run:

```bash
python3 scripts/video_to_tasks.py transcribe-local --video <video-file-name> --provider whisper
```

When OpenAI transcription is requested and no `.env` exists, run:

```bash
python3 scripts/video_to_tasks.py setup-env
```

Then ask the user to add `OPENAI_API_KEY` to `.env`. The workflow should never ask the user to paste the key into chat. If the agent needs to verify the key, ask the user to point to the file path, not to share the key value.

Without a transcript, the workflow should not generate final tasks. It should ask for a transcript, use a configured local provider, or request approval to use OpenAI transcription when a key is available.

## 3. Important Moment Detection

The workflow scans timestamped transcript text for intent-rich phrases:

- "this"
- "here"
- "click"
- "button"
- "field"
- "problem"
- "expected"
- "should"
- "error"
- "reload"
- "save"
- "after"
- "before"

The result is a frame plan: a list of timestamps and reasons to inspect visually.

## 4. Targeted Frame Extraction

Frames are extracted near transcript-important timestamps.

This differs from broad video sampling. The goal is not to summarize every part of the video; the goal is to capture the visual evidence connected to the user's spoken intent.

## 5. Agent Review

An AI agent reviews:

- transcript
- selected frames
- source repo structure
- existing code/docs/tests when implementation is requested

The agent should connect spoken phrases to visual evidence before writing tasks.

## 6. Outputs

Before writing artifacts, the agent should ask which language to use for requirements, tasks, QA notes, validation notes, and external card drafts. Prefer the same language as the video/transcript unless the user chooses another language.

Recommended output files:

- requirements summary
- task list
- QA script
- validation plan
- optional issue-card suggestions that can be copied into Jira, GitHub Issues, Linear, GitLab Issues, or similar task trackers

Before embedding extracted frames in the task list, ask:

```text
Do you want me to add extracted frames directly to the task document?

1. Add frame documentation to the tasks Markdown file. Use this when the task list should be self-contained.
2. Keep frames in the separate evidence file only. Use this when you want a lighter task list.
```

Use option 1 only when the user chooses it. Preview the update first:

```bash
python3 scripts/video_to_tasks.py task-frame-docs --tasks docs/video-to-tasks/output/<name>-tasks.md --frames docs/video-to-tasks/output/<name>-frames.md
```

Apply the update only after approval:

```bash
python3 scripts/video_to_tasks.py task-frame-docs --tasks docs/video-to-tasks/output/<name>-tasks.md --frames docs/video-to-tasks/output/<name>-frames.md --confirm
```

Generated outputs live under:

```text
docs/video-to-tasks/output/
```

## 7. Retention Cleanup

After outputs are confirmed, ask the user how to handle local processing files:

```text
How should I handle local processing files for this video?

1. Delete processing files; keep final artifacts only. Keeps requirements, task lists/cards, QA, validation, Jira drafts, and upload reports. Deletes source video, extracted audio, transcripts, frame plan, and extracted frames.
2. Keep transcripts only. Keeps final artifacts and transcript files. Deletes source video, extracted audio, frame plan, and extracted frames.
3. Keep transcripts and extracted audio. Keeps final artifacts, transcript files, and extracted audio. Deletes source video, frame plan, and extracted frames.
4. Keep everything. Leaves source video, extracted audio, transcripts, frame plan, extracted frames, and final artifacts in place.
```

Map the options to cleanup policies:

| Option | Cleanup policy |
| --- | --- |
| 1 | `final-only` |
| 2 | `transcripts` |
| 3 | `transcripts-audio` |
| 4 | `keep-all` |

Run cleanup without `--confirm` first to preview the files that would be deleted. Add `--confirm` only after the user approves deletion.

```bash
python3 scripts/video_to_tasks.py cleanup --video <video-file-name> --policy final-only
python3 scripts/video_to_tasks.py cleanup --video <video-file-name> --policy final-only --confirm
```

Generated task artifacts stay in `docs/video-to-tasks/output/`.
