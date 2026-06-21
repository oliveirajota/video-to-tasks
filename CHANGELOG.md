# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project follows [Semantic Versioning](https://semver.org/).

## [Unreleased]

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

[Unreleased]: https://github.com/oliveirajota/video-to-tasks/compare/v0.1.2...HEAD
[0.1.2]: https://github.com/oliveirajota/video-to-tasks/releases/tag/v0.1.2
[0.1.1]: https://github.com/oliveirajota/video-to-tasks/releases/tag/v0.1.1
[0.1.0]: https://github.com/oliveirajota/video-to-tasks/releases/tag/v0.1.0
