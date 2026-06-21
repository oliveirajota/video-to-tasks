# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project follows [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.1.3] - 2026-06-21

### Added

- Added `jira-drafts` to generate Jira-ready JSON and Markdown issue previews from generated Markdown task checklists.
- Added Jira integration documentation covering Atlassian MCP setup references, draft review, target project/board selection, backlog choice, and final user approval before issue creation.
- Added Jira issue draft and Jira upload report templates for agent-led upload workflows.
- Added output-language guidance so agents ask which language to use for artifacts and external cards, defaulting to the video/transcript language.
- Added `cleanup` for preview-first retention cleanup of source videos, extracted audio, transcripts, frame plans, and extracted frames while preserving final work artifacts.
- Added Jira frame-image attachment guidance and `jira-drafts --attach-frame-images` metadata for approved MCP uploads.
- Added `task-frame-docs` for preview-first embedding of extracted frame documentation into generated task Markdown files.
- Added ignored local preferences support for remembering non-secret workflow defaults across runs.

### Changed

- Updated Codex, Claude Code, and portable Claude workflow instructions to offer Jira as an opt-in external upload target after task artifacts are generated.
- Updated Codex, Claude Code, and portable Claude workflow instructions to ask which local processing files the user wants to keep after outputs are confirmed.
- Updated Codex, Claude Code, and portable Claude workflow instructions to ask before adding frame documentation to tasks Markdown files.
- Strengthened secret-handling guidance so agents point users to local files or MCP client setup instead of asking for keys in prompts.

## [0.1.2] - 2026-06-21

### Changed

- Improved Codex, Claude Code, and portable Claude workflow instructions so agents ask the user how to proceed when no transcript or ready transcription tool is available.
- Added a transcript-choice prompt covering local Whisper setup, OpenAI API transcription with `.env`, and manual transcript files.

## [0.1.1] - 2026-06-21

### Added

- Added a Claude Code project skill at `.claude/skills/video-to-tasks/SKILL.md`.
- Added a Claude Code slash command at `.claude/commands/video-to-tasks.md`.
- Added `docs/agent-workflows.md` as the canonical index for Codex and Claude Code workflow entrypoints.
- Added explicit command sequences to the portable Codex and Claude adapter skills.

### Changed

- Updated the README to point to the Codex and Claude Code workflow entrypoints.

## [0.1.0] - 2026-06-21

### Added

- Added `transcribe-local` for local transcription providers, with Whisper as the first supported provider.
- Added timestamped VTT output as the local Whisper default so `frame-plan` can extract frames around real spoken moments.
- Added `--output-format vtt|srt|txt` for local transcription output control.
- Added `--command-template` and `VIDEO_TO_TASKS_WHISPER_COMMAND_TEMPLATE` support for custom local runners, including Docker wrappers.
- Added local Whisper status fields to `check`.
- Added repo-local session handoff files under `sessions/`.

### Changed

- Updated transcript discovery to prefer timestamped `.transcript.vtt` and `.transcript.srt` files before plain text or Markdown transcripts.
- Updated transcription docs, roadmap, and agent skills so local transcription sits beside manual transcripts and OpenAI API transcription.
- Documented that this repository integrates with local transcription commands but does not install Whisper, pull Docker images, or configure CUDA/PyTorch.

[Unreleased]: https://github.com/oliveirajota/video-to-tasks/compare/v0.1.3...HEAD
[0.1.3]: https://github.com/oliveirajota/video-to-tasks/releases/tag/v0.1.3
[0.1.2]: https://github.com/oliveirajota/video-to-tasks/releases/tag/v0.1.2
[0.1.1]: https://github.com/oliveirajota/video-to-tasks/releases/tag/v0.1.1
[0.1.0]: https://github.com/oliveirajota/video-to-tasks/releases/tag/v0.1.0
