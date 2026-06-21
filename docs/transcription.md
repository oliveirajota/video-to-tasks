# Transcription

The transcript is the organizing spine of `video-to-tasks`.

Frames provide visual grounding, but the transcript explains user intent: what should change, why it matters, and where the important moments are.

For current and planned transcription providers, see [transcription-roadmap.md](transcription-roadmap.md).

## Supported Modes

### Manual Transcript

Use manual transcript mode when:

- no API key is available
- no local transcription provider is configured
- the user does not approve API transcription
- the recording contains sensitive audio
- the user already has a transcript

Accepted filenames:

```text
<video-stem>.transcript.md
<video-stem>.transcript.txt
<video-stem>.transcript.srt
<video-stem>.transcript.vtt
<video-stem>_transcript.md
<video-stem>_transcript.txt
<video-stem>_transcript.srt
<video-stem>_transcript.vtt
<video-stem>.md
<video-stem>.txt
<video-stem>.srt
<video-stem>.vtt
```

### Local Whisper

Local Whisper transcription is available when Whisper or a compatible wrapper is already installed and configured outside this repository.

Use the default local command path:

```bash
python3 scripts/video_to_tasks.py transcribe-local --video <video-file-name> --provider whisper
```

Local Whisper defaults to `--output-format vtt`, preserving timestamps for frame planning. Use `--output-format txt` only when timestamped output is not needed.

For custom local runners, including Docker wrappers, provide a command template:

```bash
python3 scripts/video_to_tasks.py transcribe-local --video <video-file-name> --command-template 'whisper {audio} --model {model} --output_dir {output_dir} --output_format {output_format}'
```

Supported placeholders are `{audio}`, `{audio_dir}`, `{output_dir}`, `{transcript}`, `{stem}`, `{model}`, and `{output_format}`.

This repository does not install Whisper, pull Docker images, or configure CUDA/PyTorch. Use upstream [OpenAI Whisper](https://github.com/openai/whisper), [faster-whisper](https://github.com/SYSTRAN/faster-whisper), or [whisper.cpp](https://github.com/ggml-org/whisper.cpp) documentation for runtime setup.

### OpenAI Transcription

OpenAI transcription is allowed only when:

- no matching transcript file exists
- `OPENAI_API_KEY` is available
- the user explicitly approves using the key for the video

If no local `.env` file exists, create one from `.env.example`:

```bash
python3 scripts/video_to_tasks.py setup-env
```

Then ask the user to add `OPENAI_API_KEY` to `.env`. Do not ask the user to paste the key into chat. If the user needs help, tell them the exact file path and ask them to point the agent to the file after saving it.

Required permission prompt:

```text
I found an OpenAI API key. May I use it to transcribe the audio for this video?
```

Only after approval:

```bash
python3 scripts/video_to_tasks.py transcribe-openai --video <video-file-name> --confirm-openai
```

## Privacy Rules

- Do not print API keys.
- Do not commit `.env` files.
- Do not commit extracted audio.
- Do not commit generated transcripts unless the project intentionally treats them as shareable output.
- Prefer manual transcript or local transcription for sensitive material.
