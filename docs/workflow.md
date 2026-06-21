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

Then ask the user to add `OPENAI_API_KEY` to `.env`. The workflow should never ask the user to paste the key into chat.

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

Recommended output files:

- requirements summary
- task list
- QA script
- validation plan
- optional issue-card suggestions that can be copied into Jira, GitHub Issues, Linear, GitLab Issues, or similar task trackers

Generated outputs live under:

```text
docs/video-to-tasks/output/
```

## 7. Archive

Source media and transcripts should be archived under:

```text
docs/video-to-tasks/processed/
```

Generated task artifacts stay in output.
