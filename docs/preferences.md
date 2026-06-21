# Local Preferences

`video-to-tasks` can remember non-secret workflow defaults in:

```text
.video-to-tasks/preferences.json
```

This file is ignored by git. It is for convenience only and must never contain API keys, OAuth tokens, passwords, cookies, Jira credentials, MCP auth data, or customer secrets.

## Commands

Create the local preferences file:

```bash
python3 scripts/video_to_tasks.py preferences init
```

Show current preferences and allowed keys:

```bash
python3 scripts/video_to_tasks.py preferences show
```

Set a preference:

```bash
python3 scripts/video_to_tasks.py preferences set --key artifacts.output_language --value pt-BR
```

Clear a preference:

```bash
python3 scripts/video_to_tasks.py preferences set --key artifacts.output_language --value null
```

## Allowed Keys

| Key | Values |
| --- | --- |
| `transcription.preferred_method` | `local-whisper`, `openai`, `manual`, or `null` |
| `artifacts.output_language` | any language label, or `null` |
| `artifacts.embed_frame_docs` | `true`, `false`, or `null` |
| `jira.project` | project key/name, or `null` |
| `jira.board` | board name/id, or `null` |
| `jira.send_to_backlog` | `true`, `false`, or `null` |
| `jira.attach_frame_images` | `true`, `false`, or `null` |
| `cleanup.policy` | `final-only`, `transcripts`, `transcripts-audio`, `keep-all`, or `null` |

## Secret Handling

Use preferences only for defaults that are safe to remember.

For OpenAI transcription, put the key in the local ignored `.env` file:

```bash
python3 scripts/video_to_tasks.py setup-env
```

Then add `OPENAI_API_KEY` to `.env`. Do not paste the key into chat. If an agent needs to check whether the key exists, point the agent to the file path, not to the key value.

For Jira, authenticate through the user's MCP-compatible client. Do not paste Jira API tokens into chat, preferences, generated artifacts, or repository files.

## Agent Behavior

Agents should run `preferences show` near the start of the workflow. Saved preferences can be used as defaults or recommended choices, but they do not remove required approval for:

- API transcription
- Jira issue creation
- Jira frame image uploads
- embedding frames into task Markdown
- retention cleanup that deletes local files

`jira-drafts` reads saved defaults for:

- `artifacts.output_language`
- `jira.project`
- `jira.board`
- `jira.send_to_backlog`
- `jira.attach_frame_images`

`cleanup` reads `cleanup.policy` when `--policy` is omitted. It still previews by default and deletes only with `--confirm`.
