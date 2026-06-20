# Workflow Integration Roadmap

`video-to-tasks` currently generates local task-ready artifacts. It does not create external issue cards automatically.

The issue-card output is a portable draft format: it can be copied into tools such as Jira, GitHub Issues, Linear, GitLab Issues, Azure Boards, or another project-management system.

## Current Integration

| System | Status | Notes |
| --- | --- | --- |
| Local Markdown artifacts | Integrated | Requirements, tasks, QA notes, validation notes, and optional issue-card suggestions are written under `docs/video-to-tasks/output/`. |

## Future Integrations

| Integration | Planned use case | Why it matters |
| --- | --- | --- |
| Jira | Create or update Jira issues from generated issue-card drafts | Useful for product and engineering teams that already plan work in Jira. |
| GitHub Issues | Create GitHub issues from generated issue-card drafts | Useful for repository-native planning, open-source workflows, and lightweight project tracking. |
| GitLab Issues | Create GitLab issues from generated issue-card drafts | Useful for teams using GitLab as the source-code and planning system. |
| Linear | Create Linear issues from generated issue-card drafts | Useful for teams with fast product/engineering triage workflows. |

## Integration Rules

- Never create external issue cards without explicit user approval.
- Show the generated title, body, labels, and linked evidence before creating a card.
- Preserve links to transcript excerpts, frame evidence, and generated requirements where possible.
- Keep provider-specific credentials in local ignored files or environment variables only.
- Keep local Markdown artifacts as the source of truth even when external cards are created.
