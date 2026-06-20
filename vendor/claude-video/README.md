# claude-video Attribution

This folder records the upstream project that inspired the video inspection parts of `video-to-tasks`.

- Upstream: https://github.com/bradautomates/claude-video
- Author: Bradley Bonanno
- License: MIT

## What We Use Conceptually

`video-to-tasks` uses these ideas from `claude-video`:

- resolve a local video or public video source
- inspect video metadata with `ffprobe`
- extract timestamped frames with `ffmpeg`
- parse transcript/caption timestamps
- present extracted frames as evidence an AI agent can inspect

## What Is Different

`claude-video` is primarily a video-watching utility: it helps an agent inspect or summarize a video.

`video-to-tasks` is a workflow for recorded change requests: it extracts or receives a transcript first, uses the transcript to find intent-rich moments, extracts targeted frames around those moments, and turns the combined evidence into requirements, tasks, QA notes, and validation artifacts.

No upstream source files are vendored in V1. If direct source files are copied in a future version, keep the upstream MIT license and copyright notice with those files.
