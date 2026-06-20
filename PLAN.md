# video-to-tasks Implementation Plan

## Summary

Build `video-to-tasks` as a new workflow-first repository. The repo will explain how a user records a screenshare walkthrough of desired changes, how they should speak, point, and mark issues in the recording, and how the workflow converts that video into requirements, evidence, implementation tasks, and optional agent instructions.

V1 will include documentation, templates, helper scripts, and Codex/Claude skill adapters. The skills are accessories; the main product is the workflow.

## Key Changes

- Initialize `video-to-tasks` as a new local git repo with public-safe docs and workflow assets:
  - `README.md`: what the workflow does, who it is for, and quick-start usage.
  - `docs/how-to-record.md`: user-facing guide for recording a useful screenshare.
  - `docs/workflow.md`: how the system processes the video into tasks.
  - `docs/transcription.md`: manual transcript and OpenAI API transcription rules.
  - `docs/watch-video-attribution.md`: source/usage/license notes for reused `watch-video` code.
  - `templates/`: example requirements, QA, validation, and task output files.
  - `skills/codex/SKILL.md`: Codex adapter.
  - `skills/claude/SKILL.md`: Claude-compatible adapter if the format is straightforward.
  - `scripts/`: helper scripts adapted from the current workflow.

- Document how the user should record the video:
  - Record a screenshare of the actual app, page, repo, prototype, or bug state.
  - Speak naturally and describe what they want changed, why it matters, and what the final behavior should be.
  - Point with the cursor, highlight/select text, open relevant menus, mark areas visually when useful, and say phrases like "this part", "this button", "after clicking here", "expected result", and "current problem".
  - Show both the current broken/undesired behavior and the desired reference state if available.
  - Use short focused recordings when possible; recommend 2-10 minutes per topic.
  - If covering multiple unrelated topics, record separate videos or clearly announce sections.
  - Avoid including secrets, private customer data, tokens, passwords, or sensitive dashboards unless intentionally sanitized.

- Explain how the workflow deals with the video:
  - Preflight finds videos under `docs/video-to-tasks/input/` or the configured input folder.
  - Audio is extracted locally for transcription preparation.
  - A transcript is required before detailed analysis.
  - Transcript can be manually provided or generated through OpenAI only when the user provides an API key and explicitly approves use.
  - Visual frames are extracted from the video to capture UI state, cursor movement, marked areas, and before/after evidence.
  - Transcript timestamps are combined with frame timestamps so spoken references like "this field" can be tied to concrete screenshots.
  - The workflow maps the findings into structured outputs: requirements, affected areas, implementation plan, task list, QA script, validation notes, and optional issue-card suggestions that can feed tools like Jira, GitHub Issues, Linear, or similar task trackers.
  - Source video/audio/transcript are archived after processing; generated task artifacts remain in the output folder.

- Reuse `watch-video` code carefully:
  - Reference repo: `https://github.com/oliveirajota/skills/tree/main/skills/watch-video`.
  - Preserve MIT attribution for copied code.
  - Vendor only needed pieces: video resolution, metadata/time parsing, frame extraction, VTT parsing, and selected orchestration ideas.
  - Do not copy the whole `watch-video` skill in V1 unless implementation proves it is simpler and attribution remains clear.

## Test Plan

- Verify the repo has no machine-specific paths, secrets, `.env`, source videos, extracted audio, or temporary frames committed.
- Verify docs clearly explain user recording behavior and privacy boundaries.
- Verify docs clearly explain transcript requirement and OpenAI API approval requirement.
- Run copied/adapted helper scripts with `--help`.
- Confirm all Markdown links resolve locally.
- Confirm `watch-video` attribution and MIT license notice are present before committing any reused code.

## Assumptions

- Repo name and folder: `video-to-tasks`.
- V1 supports manual transcripts and explicit user-approved OpenAI transcription only.
- V1 does not integrate directly with Jira, Linear, GitHub Issues, GitLab Issues, or similar task trackers yet; it generates task artifacts that can later feed those systems.
- Existing `codex-skills` repo and current `video-explanation-workflow` skill are not changed during this extraction.
