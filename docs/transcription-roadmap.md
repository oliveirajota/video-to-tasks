# Transcription Integration Roadmap

`video-to-tasks` is designed to support multiple transcription paths over time, but V1 intentionally keeps the integration surface small.

## Current Integration

| Provider | Status | Best for | Notes |
| --- | --- | --- | --- |
| OpenAI Speech-to-Text | Integrated | General transcription, multilingual audio, simple API integration | Available through `transcribe-openai`. Requires `OPENAI_API_KEY` and explicit user approval before audio is sent to the API. |
| Local Whisper command | Integrated | Offline/private transcription and cost control | Available through `transcribe-local --provider whisper`. Requires Whisper or a compatible wrapper to be installed/configured outside this repo. |

## Future Integrations

These providers are candidates for future transcription integrations.

| Provider | Planned use case | Why it matters |
| --- | --- | --- |
| faster-whisper / whisper.cpp adapters | Faster or specialized local transcription runners | Useful when a project needs a different local runtime while keeping the same transcript normalization flow. |
| Deepgram | Realtime transcription, voice agents, live captions | Strong candidate for low-latency and streaming workflows. |
| AssemblyAI | Transcription plus audio intelligence | Useful for richer speech analysis beyond raw transcripts. |
| Google Cloud Speech-to-Text | Enterprise Google Cloud environments | Good fit when projects already run on Google Cloud. |
| AWS Transcribe | AWS-native systems and compliance-heavy infrastructure | Good fit when audio/files already live in AWS. |
| Azure AI Speech | Microsoft/Azure enterprise environments | Good fit for teams already using Azure. |
| Speechmatics | Realtime captions, broadcast, enterprise transcription | Candidate for low-latency and enterprise captioning use cases. |
| ElevenLabs Scribe | Voice products already using ElevenLabs | Useful if the workflow later integrates with ElevenLabs voice products. |
| Gladia | Audio intelligence, async and realtime transcription | Candidate for enriched audio-processing workflows. |

## Recommended Priority

1. Harden local provider adapters for faster-whisper and whisper.cpp when specific runtimes are needed.
2. Deepgram: add a strong realtime/streaming provider.
3. AssemblyAI: add a provider focused on transcription plus audio intelligence.
4. Google, AWS, and Azure: add cloud providers when enterprise deployment needs justify them.
5. Speechmatics, ElevenLabs Scribe, and Gladia: evaluate based on specific workflow demand.

## Integration Rules

- Every API provider must require explicit user approval before sending audio.
- Provider keys must never be printed, copied into generated artifacts, or committed.
- Provider-specific output should normalize into the same transcript format used by the rest of the workflow.
- Local/self-hosted transcription should be preferred for sensitive recordings when feasible.

## Source Research

This roadmap was derived from the initial transcription-provider research note that listed common speech-to-text APIs and tools:

- OpenAI Speech-to-Text
- Deepgram
- AssemblyAI
- Google Cloud Speech-to-Text
- AWS Transcribe
- Azure AI Speech
- Speechmatics
- ElevenLabs Scribe
- Gladia
- Self-hosted Whisper variants
