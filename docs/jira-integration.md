# Jira Integration

`video-to-tasks` supports Jira through local issue drafts plus an agent-approved MCP upload step.

The repository does not create Jira issues directly from the core workflow and does not store Atlassian credentials. Agents should use Atlassian MCP when the user has configured it in their own client and explicitly approves issue creation. Do not ask the user to paste Jira API tokens into chat; point them to their MCP client setup instead.

## Flow

1. Generate the normal workflow artifacts: requirements, tasks, QA notes, validation notes, and evidence frames.
2. Ask whether the user wants to upload generated tasks to an external tool.
3. Offer Jira as the first supported upload target.
4. Ask the user to configure or authenticate Atlassian MCP in their client when it is not already available.
5. Ask which language to use for Jira cards. Prefer the same language as the video/transcript unless the user chooses another language.
6. Ask which Jira project or board to use, and whether the issues should be sent to backlog.
7. Ask whether extracted frame images should be uploaded to Jira issues or only linked as evidence.
8. Run `jira-drafts` to create local issue drafts from the task checklist.
9. Show the generated issue titles, bodies, labels, evidence links, and frame attachment decision.
10. Create Jira issues and upload frame images through MCP only after the user gives final approval.
11. Write a Jira upload report with issue keys, URLs, target board/project, skipped drafts, frame attachment status, and any MCP errors.

## Draft Command

```bash
python3 scripts/video_to_tasks.py jira-drafts \
  --tasks docs/video-to-tasks/output/<name>-tasks.md \
  --requirements docs/video-to-tasks/output/<name>-requirements.md \
  --frames docs/video-to-tasks/output/<name>-frames.md \
  --video <video-file-name> \
  --project <jira-project-key-or-name> \
  --board <jira-board-name-or-id> \
  --output-language "<selected-language>" \
  --send-to-backlog
```

When the user wants frame images attached, add:

```bash
--attach-frame-images
```

If extracted images are not in the default `<video-stem>-frames` folder, add:

```bash
--frame-images-dir docs/video-to-tasks/output/<name>-frames
```

The command writes:

```text
docs/video-to-tasks/output/<tasks-stem>-jira-issue-drafts.json
docs/video-to-tasks/output/<tasks-stem>-jira-issue-drafts.md
```

These files are previews. They are not proof that Jira issues were created.

## User Prompt

When generated tasks are ready, agents should ask:

```text
I can upload the generated tasks to an external tool.

1. Jira

Which tool do you want to use?
```

For Jira, continue with:

```text
I can prepare Jira issue drafts locally. To create issues, I need your approval to use Atlassian MCP from your configured client.

Please confirm the output language, Jira project or board, and whether these should be sent to backlog.
```

Then ask:

```text
Do you want me to upload extracted frame images to the Jira issues?

1. Attach relevant extracted frame images to the Jira issues. Use this when Jira tickets should be self-contained.
2. Link frame evidence only; do not upload images. Use this when you want lighter Jira tickets.
```

After the drafts are shown, ask for final approval before creating issues:

```text
I generated the Jira issue drafts and have not created anything in Jira yet. Do you approve creating these issues through Atlassian MCP, including frame image uploads if selected?
```

## Atlassian MCP Setup Reference

Use Atlassian's official MCP documentation for client-specific setup. For example, Atlassian documents:

- Claude Code: `claude mcp add --transport http atlassian https://mcp.atlassian.com/v1/mcp`, then run `/mcp` to authenticate.
- Codex CLI: `codex mcp add atlassian --url https://mcp.atlassian.com/v1/mcp`.
- MCP-compatible clients: use `https://mcp.atlassian.com/v1/mcp`.

Agent instructions may point to the official Atlassian guide, but should not ask the user to paste Jira API tokens into chat, preferences, generated files, or repository files.
