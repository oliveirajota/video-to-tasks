# Session Handover - 2026-06-21 10:51 -03

## Workspace

- Path: `/home/jota/workspaces/video-to-tasks`
- Branch: `main`
- Git status before this handoff: clean and synced with `origin/main`
- Latest commit before this handoff: `f0a6d76 Ignore private planning notes`
- Remote: `https://github.com/oliveirajota/video-to-tasks`

## Completed

- Built and pushed the initial public `video-to-tasks` workflow repo.
- Added workflow docs, templates, helper script, and Codex/Claude skill adapters.
- Documented the project as workflow-first, with skills as accessories.
- Added attribution to the original video-inspection idea/source: `https://github.com/bradautomates/claude-video`.
- Added OpenAI transcription as the only currently integrated transcription API path.
- Added `setup-env` behavior so the workflow creates a local `.env` from `.env.example` and asks the user to add `OPENAI_API_KEY` there instead of pasting secrets into chat.
- Added `import --source <path>` so accessible recordings can be copied into `docs/video-to-tasks/input/`; inaccessible paths cause the workflow to create the input folder and ask the user to place videos there manually.
- Added `docs/transcription-roadmap.md` with future transcription integrations, including self-hosted Whisper/faster-whisper/whisper.cpp and major API providers.
- Added `docs/integration-roadmap.md` to describe future workflow integrations for issue/task trackers.
- Reframed issue-card outputs as portable drafts for tools like Jira, GitHub Issues, GitLab Issues, Linear, Azure Boards, or similar systems.
- Removed public/internal references to the user's internal task system name.
- Moved personal market/future-features planning into local-only ignored folder `docs/private-planning/`.

## Decisions

- Public repo should avoid internal tool names and internal planning language.
- Do not call task cards by the internal tool name; use "issue-card drafts" or "task-ready artifacts."
- External issue cards must not be created automatically unless the user explicitly approves.
- Real `.env` files remain ignored; `.env.example` is public and tracked.
- Personal planning, market notes, future product strategy, or anything not intended for public sharing should live under `docs/private-planning/`, which is ignored.
- Source videos, extracted audio, generated transcripts, frame dumps, workflow input/output media, and processed media should not be committed.

## Important Files

- `README.md`: main public explanation, quick start, recording guidance, and repo contents.
- `docs/workflow.md`: detailed workflow process from intake through archive.
- `docs/transcription.md`: transcript requirement and OpenAI approval/key handling.
- `docs/transcription-roadmap.md`: current and future transcription integrations.
- `docs/integration-roadmap.md`: current local artifact output and planned tracker integrations such as Jira and GitHub Issues.
- `scripts/video_to_tasks.py`: deterministic helper CLI for init, check, import, setup-env, prepare, transcription, frame planning, frame extraction, and archive.
- `skills/codex/SKILL.md`: Codex adapter skill.
- `skills/claude/SKILL.md`: Claude adapter skill.
- `.gitignore`: protects secrets, private planning, videos/audio, workflow input/output artifacts, and Windows `Zone.Identifier` metadata.
- `docs/private-planning/video-to-tasks-market-summary.md`: local-only personal market/positioning note; intentionally ignored.

## Verification Performed

- `python3 -m py_compile scripts/video_to_tasks.py`
- `python3 scripts/video_to_tasks.py --help`
- `python3 scripts/video_to_tasks.py import --source <temp-folder>`
- `python3 scripts/video_to_tasks.py import --source <missing-path>` returned the expected manual-placement message.
- `python3 scripts/video_to_tasks.py setup-env`
- `python3 /home/jota/.codex/skills/.system/skill-creator/scripts/quick_validate.py skills/codex`
- `python3 /home/jota/.codex/skills/.system/skill-creator/scripts/quick_validate.py skills/claude`
- `git diff --check`
- Secret pattern scan for OpenAI/GitHub-style keys returned no exposed keys.
- `rg -n "EPIC|epic" .` returned no internal-name references after cleanup.

## Recent Pushed Commits

- `f0a6d76 Ignore private planning notes`
- `75b2f2c Clarify issue card integrations`
- `ace908c Support recording import and env setup`
- `92d8557 Add transcription integration roadmap`
- `475a350 Merge remote initial commit`

## Pending

- This handoff file and `sessions/INDEX.md` are newly created locally by this handoff step and may need commit/push if the user wants handoffs tracked in the repo.
- `docs/private-planning/` is intentionally ignored and should remain local-only.
- No known unpushed functional code changes before creating this handoff.

## Next Steps

1. Decide whether to commit and push `sessions/INDEX.md` and this handoff file.
2. Keep public docs focused on the workflow, not private product strategy.
3. If improving features next, likely candidates are self-hosted Whisper, richer issue-card templates, or optional Jira/GitHub Issues export behind explicit approval.
4. Before publishing any future docs, check whether they are public workflow docs or private planning notes. Put private notes under `docs/private-planning/`.
