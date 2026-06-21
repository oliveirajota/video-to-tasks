# Workflow Integration Roadmap

`video-to-tasks` generates local task-ready artifacts and optional issue drafts. It does not create external issue cards automatically.

The issue-card output is a portable draft format: it can be reviewed before an agent copies or uploads it into tools such as Jira, GitHub Issues, Linear, GitLab Issues, Azure Boards, or another project-management system.

## Current Integration

| System | Status | Notes |
| --- | --- | --- |
| Local Markdown artifacts | Integrated | Requirements, tasks, QA notes, validation notes, and optional issue-card suggestions are written under `docs/video-to-tasks/output/`. |
| Jira drafts | Integrated | `jira-drafts` converts generated Markdown task checkboxes into Jira-ready JSON and Markdown previews. |
| Jira MCP upload | Agent-guided | Agents may create Jira issues through Atlassian MCP only after the user selects Jira, confirms the target project/board and backlog behavior, reviews drafts, and approves creation. |
| Retention cleanup | Integrated | `cleanup` previews or applies user-selected keep/delete policies for source video, audio, transcripts, frame plans, and extracted frames while preserving final work artifacts. |
| Task frame documentation | Integrated | `task-frame-docs` previews or embeds extracted frame documentation in the tasks Markdown file after user approval. |
| Local preferences | Integrated | `preferences` stores non-secret defaults in ignored `.video-to-tasks/preferences.json`; credentials remain in `.env` or provider-owned MCP client configuration. |

## Future Integrations

| Integration | Planned use case | Why it matters |
| --- | --- | --- |
| GitHub Issues | Create GitHub issues from generated issue-card drafts | Useful for repository-native planning, open-source workflows, and lightweight project tracking. |
| GitLab Issues | Create GitLab issues from generated issue-card drafts | Useful for teams using GitLab as the source-code and planning system. |
| Linear | Create Linear issues from generated issue-card drafts | Useful for teams with fast product/engineering triage workflows. |

## Integration Rules

- Never create external issue cards without explicit user approval.
- Show the generated title, body, labels, and linked evidence before creating a card.
- Ask which language to use for generated artifacts and external cards; prefer the source video/transcript language unless the user chooses another language.
- Ask whether extracted frames should be embedded directly in the tasks Markdown file or kept only in the separate evidence file.
- Ask whether extracted frame images should be uploaded to Jira issues or only linked as evidence.
- Preserve links to transcript excerpts, frame evidence, and generated requirements where possible.
- Keep provider-specific credentials in local ignored files or environment variables only.
- Tell users which local ignored file or client setup should receive secrets; never ask users to paste keys into chat.
- Keep local Markdown artifacts as the source of truth even when external cards are created.
- Prefer MCP-based agent integrations over repository-owned credential storage.
- Delete local processing files only after previewing the cleanup policy and receiving explicit user approval.
