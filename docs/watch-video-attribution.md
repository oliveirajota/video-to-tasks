# watch-video / claude-video Attribution

The video inspection pattern used by `video-to-tasks` is inspired by:

- Repository: https://github.com/bradautomates/claude-video
- Author: Bradley Bonanno
- License: MIT

## Origin

`claude-video` introduced a practical pattern for making videos inspectable by AI agents:

- download or resolve a video
- extract frames
- parse available captions/transcripts
- produce a report that points the agent to timestamped visual evidence

## What `video-to-tasks` Uses

V1 uses the pattern and reimplements workflow glue around:

- metadata inspection
- timestamp parsing
- local audio extraction
- targeted frame extraction
- transcript and frame evidence pairing

## What `video-to-tasks` Changes

`video-to-tasks` is not a general video summarizer. It is a workflow for recorded change requests.

The user records a walkthrough explaining what they want changed. The transcript is used first to find important moments. Frames are extracted around those moments so the agent can ground "this field", "here", "after clicking", and similar phrases in visual evidence.

## License Handling

The upstream MIT license is included under `vendor/claude-video/LICENSE`.

If future versions copy source files directly from `claude-video`, keep the upstream copyright and license notice with those files.
