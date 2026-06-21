#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import mimetypes
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path


VIDEO_EXTS = {".mp4", ".mov", ".webm", ".mkv", ".m4v", ".avi"}
TRANSCRIPT_SUFFIXES = [
    ".transcript.vtt",
    ".transcript.srt",
    ".transcript.md",
    ".transcript.txt",
    "_transcript.vtt",
    "_transcript.srt",
    "_transcript.md",
    "_transcript.txt",
    ".vtt",
    ".srt",
    ".md",
    ".txt",
]
INTENT_PATTERNS = [
    "this",
    "here",
    "click",
    "button",
    "field",
    "problem",
    "wrong",
    "expected",
    "should",
    "error",
    "reload",
    "refresh",
    "save",
    "after",
    "before",
    "change",
    "missing",
    "does not",
    "doesn't",
    "instead",
]
TIMESTAMP_RE = re.compile(
    r"(?P<h>\d{1,2}:)?(?P<m>\d{1,2}):(?P<s>\d{2})(?:[.,](?P<ms>\d{1,3}))?"
)
VTT_RANGE_RE = re.compile(
    r"(?P<start>(?:\d{1,2}:)?\d{2}:\d{2}[.,]\d{3})\s+-->\s+"
    r"(?P<end>(?:\d{1,2}:)?\d{2}:\d{2}[.,]\d{3})"
)
TAG_RE = re.compile(r"<[^>]+>")
LOCAL_TRANSCRIPT_EXTS = [".transcript.vtt", ".transcript.srt", ".transcript.md", ".vtt", ".srt", ".md", ".txt"]


@dataclass
class VideoItem:
    video: Path
    audio: Path
    transcript: Path | None

    def to_dict(self, repo: Path) -> dict:
        return {
            "video": rel(self.video, repo),
            "audio": rel(self.audio, repo) if self.audio.exists() else None,
            "audio_exists": self.audio.exists(),
            "transcript": rel(self.transcript, repo) if self.transcript else None,
            "transcript_exists": self.transcript is not None,
        }


def rel(path: Path | None, base: Path) -> str | None:
    if path is None:
        return None
    try:
        return str(path.relative_to(base))
    except ValueError:
        return str(path)


def workflow_dirs(repo: Path) -> tuple[Path, Path, Path]:
    root = repo / "docs" / "video-to-tasks"
    return root / "input", root / "output", root / "processed"


def ensure_dirs(repo: Path) -> tuple[Path, Path, Path]:
    input_dir, output_dir, processed_dir = workflow_dirs(repo)
    input_dir.mkdir(parents=True, exist_ok=True)
    output_dir.mkdir(parents=True, exist_ok=True)
    processed_dir.mkdir(parents=True, exist_ok=True)
    return input_dir, output_dir, processed_dir


def tool_available(name: str) -> bool:
    return shutil.which(name) is not None


def find_transcript(video: Path) -> Path | None:
    for suffix in TRANSCRIPT_SUFFIXES:
        candidate = video.with_name(video.stem + suffix)
        if candidate.exists():
            return candidate
    return None


def list_videos(repo: Path) -> list[VideoItem]:
    input_dir, _, _ = ensure_dirs(repo)
    items: list[VideoItem] = []
    for candidate in sorted(input_dir.iterdir()):
        if candidate.is_file() and candidate.suffix.lower() in VIDEO_EXTS:
            items.append(
                VideoItem(
                    video=candidate,
                    audio=candidate.with_name(candidate.stem + ".wav"),
                    transcript=find_transcript(candidate),
                )
            )
    return items


def unique_target(path: Path) -> Path:
    if not path.exists():
        return path
    index = 2
    while True:
        candidate = path.with_name(f"{path.stem}-{index}{path.suffix}")
        if not candidate.exists():
            return candidate
        index += 1


def copy_transcript_sidecars(source_video: Path, target_video: Path) -> list[Path]:
    copied: list[Path] = []
    for suffix in TRANSCRIPT_SUFFIXES:
        source = source_video.with_name(source_video.stem + suffix)
        if not source.exists():
            continue
        target = target_video.with_name(target_video.stem + suffix)
        target = unique_target(target)
        shutil.copy2(source, target)
        copied.append(target)
    return copied


def import_recording(repo: Path, source: str) -> int:
    input_dir, _, _ = ensure_dirs(repo)
    source_path = Path(source).expanduser()

    if re.match(r"^https?://", source):
        print(
            "URL import is not implemented yet. Download the recording locally, then run "
            f"`python3 scripts/video_to_tasks.py import --source <path>` or place it in {rel(input_dir, repo)}.",
            file=sys.stderr,
        )
        return 6

    if not source_path.exists():
        print(
            json.dumps(
                {
                    "imported": [],
                    "input_dir": rel(input_dir, repo),
                    "message": "Source path was not accessible. Put the recording in the input folder manually.",
                },
                indent=2,
                ensure_ascii=False,
            )
        )
        return 3

    candidates = [source_path] if source_path.is_file() else sorted(source_path.iterdir())
    imported = []
    for candidate in candidates:
        if not candidate.is_file() or candidate.suffix.lower() not in VIDEO_EXTS:
            continue
        target = unique_target(input_dir / candidate.name)
        if candidate.resolve() == target.resolve():
            target = candidate
            sidecars = []
        else:
            shutil.copy2(candidate, target)
            sidecars = copy_transcript_sidecars(candidate, target)
        imported.append(
            {
                "video": rel(target, repo),
                "transcripts": [rel(path, repo) for path in sidecars],
            }
        )

    if not imported:
        print(
            json.dumps(
                {
                    "imported": [],
                    "input_dir": rel(input_dir, repo),
                    "message": "No supported video files were found. Put recordings in the input folder manually.",
                },
                indent=2,
                ensure_ascii=False,
            )
        )
        return 4

    print(json.dumps({"imported": imported, "input_dir": rel(input_dir, repo)}, indent=2, ensure_ascii=False))
    return 0


def resolve_video(repo: Path, video_name: str) -> Path:
    input_dir, output_dir, processed_dir = ensure_dirs(repo)
    candidate = Path(video_name).expanduser()
    if candidate.is_absolute() and candidate.exists():
        return candidate
    for root in (input_dir, output_dir, processed_dir):
        direct = root / video_name
        if direct.exists():
            return direct
    return input_dir / video_name


def read_openai_key(repo: Path) -> tuple[str | None, str | None]:
    value = os.environ.get("OPENAI_API_KEY")
    if value:
        return value.strip(), "process environment"
    for candidate in (repo / ".env", repo / "backend" / ".env"):
        if not candidate.exists():
            continue
        for line in candidate.read_text(encoding="utf-8", errors="ignore").splitlines():
            stripped = line.strip()
            if not stripped or stripped.startswith("#") or "=" not in stripped:
                continue
            key, raw = stripped.split("=", 1)
            if key.strip() == "OPENAI_API_KEY" and raw.strip():
                return raw.strip().strip('"').strip("'"), rel(candidate, repo)
    return None, None


def setup_env(repo: Path) -> Path:
    env_path = repo / ".env"
    if env_path.exists():
        return env_path
    example = repo / ".env.example"
    if example.exists():
        shutil.copy2(example, env_path)
    else:
        env_path.write_text(
            "# Local API keys for video-to-tasks. Do not commit this file.\n"
            "OPENAI_API_KEY=\n",
            encoding="utf-8",
        )
    return env_path


def extract_audio(video: VideoItem) -> bool:
    if video.audio.exists():
        return False
    if not tool_available("ffmpeg"):
        raise SystemExit("ffmpeg is required for audio extraction.")
    cmd = [
        "ffmpeg",
        "-hide_banner",
        "-loglevel",
        "error",
        "-y",
        "-i",
        str(video.video),
        "-vn",
        "-ac",
        "1",
        "-ar",
        "16000",
        "-c:a",
        "pcm_s16le",
        str(video.audio),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise SystemExit(f"ffmpeg audio extraction failed: {result.stderr.strip()}")
    return True


def multipart_body(fields: dict[str, str], file_field: str, file_path: Path) -> tuple[bytes, str]:
    boundary = "----video-to-tasks-boundary"
    chunks: list[bytes] = []
    for name, value in fields.items():
        chunks.extend(
            [
                f"--{boundary}\r\n".encode(),
                f'Content-Disposition: form-data; name="{name}"\r\n\r\n'.encode(),
                value.encode("utf-8"),
                b"\r\n",
            ]
        )
    content_type = mimetypes.guess_type(file_path.name)[0] or "application/octet-stream"
    chunks.extend(
        [
            f"--{boundary}\r\n".encode(),
            f'Content-Disposition: form-data; name="{file_field}"; filename="{file_path.name}"\r\n'.encode(),
            f"Content-Type: {content_type}\r\n\r\n".encode(),
            file_path.read_bytes(),
            b"\r\n",
            f"--{boundary}--\r\n".encode(),
        ]
    )
    return b"".join(chunks), f"multipart/form-data; boundary={boundary}"


def transcribe_openai(repo: Path, video_name: str, model: str, force: bool) -> int:
    video_path = resolve_video(repo, video_name)
    if not video_path.exists():
        print(f"Video not found: {video_path}", file=sys.stderr)
        return 3
    item = VideoItem(video=video_path, audio=video_path.with_name(video_path.stem + ".wav"), transcript=find_transcript(video_path))
    if item.transcript and not force:
        print(json.dumps({"transcript_exists": rel(item.transcript, repo), "skipped": True}, indent=2))
        return 0
    extract_audio(item)
    api_key, key_source = read_openai_key(repo)
    if not api_key:
        print("OPENAI_API_KEY was not found.", file=sys.stderr)
        return 6
    body, content_type = multipart_body({"model": model, "response_format": "text"}, "file", item.audio)
    request = urllib.request.Request(
        "https://api.openai.com/v1/audio/transcriptions",
        data=body,
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": content_type},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=300) as response:
            transcript_text = response.read().decode("utf-8").strip()
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        print(f"OpenAI transcription failed with HTTP {exc.code}: {detail}", file=sys.stderr)
        return 7
    transcript_path = video_path.with_name(video_path.stem + ".transcript.md")
    transcript_path.write_text(transcript_text + "\n", encoding="utf-8")
    print(json.dumps({"transcript": rel(transcript_path, repo), "openai_key_source": key_source, "model": model}, indent=2))
    return 0


def format_command_template(template: str, values: dict[str, str]) -> list[str]:
    try:
        tokens = shlex.split(template)
        return [token.format(**values) for token in tokens]
    except KeyError as exc:
        raise SystemExit(f"Unknown command-template placeholder: {exc.args[0]}") from exc
    except ValueError as exc:
        raise SystemExit(f"Invalid command template: {exc}") from exc


def find_generated_transcript(output_dir: Path, stem: str) -> Path | None:
    exact_names = [stem + suffix for suffix in LOCAL_TRANSCRIPT_EXTS]
    for name in exact_names:
        candidate = output_dir / name
        if candidate.exists() and candidate.is_file():
            return candidate
    generated = sorted(
        path
        for path in output_dir.rglob("*")
        if path.is_file() and path.suffix.lower() in {".md", ".txt", ".srt", ".vtt"}
    )
    return generated[0] if generated else None


def transcribe_local(
    repo: Path,
    video_name: str,
    provider: str,
    model: str,
    output_format: str,
    command_template: str | None,
    force: bool,
) -> int:
    if provider != "whisper":
        print(f"Unsupported local transcription provider: {provider}", file=sys.stderr)
        return 2
    video_path = resolve_video(repo, video_name)
    if not video_path.exists():
        print(f"Video not found: {video_path}", file=sys.stderr)
        return 3
    item = VideoItem(video=video_path, audio=video_path.with_name(video_path.stem + ".wav"), transcript=find_transcript(video_path))
    if item.transcript and not force:
        print(json.dumps({"transcript_exists": rel(item.transcript, repo), "skipped": True}, indent=2))
        return 0
    extract_audio(item)

    template = command_template or os.environ.get("VIDEO_TO_TASKS_WHISPER_COMMAND_TEMPLATE")
    if not template and not tool_available("whisper"):
        print(
            "Local Whisper command was not found. Install/configure Whisper outside this repo, "
            "or pass --command-template / VIDEO_TO_TASKS_WHISPER_COMMAND_TEMPLATE.",
            file=sys.stderr,
        )
        return 6

    transcript_suffix = ".transcript.md" if output_format == "txt" else f".transcript.{output_format}"
    transcript_path = video_path.with_name(video_path.stem + transcript_suffix)
    with tempfile.TemporaryDirectory(prefix="video-to-tasks-whisper-") as temp_name:
        output_dir = Path(temp_name)
        temp_transcript = output_dir / transcript_path.name
        values = {
            "audio": str(item.audio),
            "audio_dir": str(item.audio.parent),
            "output_dir": str(output_dir),
            "transcript": str(temp_transcript),
            "stem": video_path.stem,
            "model": model,
            "output_format": output_format,
        }
        if template:
            cmd = format_command_template(template, values)
        else:
            cmd = ["whisper", str(item.audio), "--model", model, "--output_dir", str(output_dir), "--output_format", output_format]
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            print(f"Local Whisper transcription failed: {result.stderr.strip()}", file=sys.stderr)
            return 7
        generated = find_generated_transcript(output_dir, video_path.stem)
        if generated:
            transcript_text = generated.read_text(encoding="utf-8", errors="ignore").strip()
        else:
            transcript_text = result.stdout.strip()
        if not transcript_text:
            print("Local Whisper transcription did not produce transcript text.", file=sys.stderr)
            return 8
        transcript_path.write_text(transcript_text + "\n", encoding="utf-8")
    print(
        json.dumps(
            {"transcript": rel(transcript_path, repo), "provider": provider, "model": model, "output_format": output_format},
            indent=2,
        )
    )
    return 0


def parse_stamp(value: str) -> float:
    value = value.replace(",", ".")
    parts = value.split(":")
    if len(parts) == 3:
        return int(parts[0]) * 3600 + int(parts[1]) * 60 + float(parts[2])
    if len(parts) == 2:
        return int(parts[0]) * 60 + float(parts[1])
    return float(parts[0])


def format_stamp(seconds: float) -> str:
    total = int(round(max(0, seconds)))
    hours, rem = divmod(total, 3600)
    minutes, secs = divmod(rem, 60)
    if hours:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    return f"{minutes:02d}:{secs:02d}"


def transcript_segments(path: Path) -> list[dict]:
    text = path.read_text(encoding="utf-8", errors="ignore")
    if path.suffix.lower() == ".vtt":
        return parse_vtt(text)
    if path.suffix.lower() == ".srt":
        return parse_srt(text)
    return parse_timestamped_text(text)


def parse_vtt(text: str) -> list[dict]:
    lines = text.splitlines()
    segments: list[dict] = []
    i = 0
    while i < len(lines):
        match = VTT_RANGE_RE.search(lines[i])
        if not match:
            i += 1
            continue
        start = parse_stamp(match.group("start"))
        i += 1
        content: list[str] = []
        while i < len(lines) and lines[i].strip():
            cleaned = TAG_RE.sub("", lines[i]).strip()
            if cleaned:
                content.append(cleaned)
            i += 1
        if content:
            segments.append({"timestamp": start, "text": " ".join(content)})
        i += 1
    return segments


def parse_srt(text: str) -> list[dict]:
    normalized = text.replace(",", ".")
    blocks = re.split(r"\n\s*\n", normalized)
    segments: list[dict] = []
    for block in blocks:
        lines = [line.strip() for line in block.splitlines() if line.strip()]
        if not lines:
            continue
        time_line = next((line for line in lines if "-->" in line), "")
        if not time_line:
            continue
        start = time_line.split("-->", 1)[0].strip()
        content = [line for line in lines if line != time_line and not line.isdigit()]
        if content:
            segments.append({"timestamp": parse_stamp(start), "text": " ".join(content)})
    return segments


def parse_timestamped_text(text: str) -> list[dict]:
    segments: list[dict] = []
    fallback_time = 0.0
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        match = TIMESTAMP_RE.search(stripped)
        if match:
            stamp_text = match.group(0)
            timestamp = parse_stamp(stamp_text)
            cleaned = stripped.replace(stamp_text, "", 1).strip(" -:[]")
            segments.append({"timestamp": timestamp, "text": cleaned or stripped})
        else:
            segments.append({"timestamp": fallback_time, "text": stripped})
            fallback_time += 30.0
    return segments


def score_segment(text: str) -> int:
    lower = text.lower()
    return sum(1 for pattern in INTENT_PATTERNS if pattern in lower)


def build_frame_plan(video: Path, transcript: Path, repo: Path, max_moments: int) -> Path:
    _, output_dir, _ = ensure_dirs(repo)
    segments = transcript_segments(transcript)
    scored = [
        {
            "timestamp": segment["timestamp"],
            "timestamp_label": format_stamp(segment["timestamp"]),
            "score": score_segment(segment["text"]),
            "reason": segment["text"],
        }
        for segment in segments
    ]
    selected = [item for item in scored if item["score"] > 0]
    if not selected:
        selected = scored[:max_moments]
    selected = sorted(selected, key=lambda item: (-item["score"], item["timestamp"]))[:max_moments]
    selected = sorted(selected, key=lambda item: item["timestamp"])
    plan = {
        "video": rel(video, repo),
        "transcript": rel(transcript, repo),
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "moments": selected,
    }
    plan_path = output_dir / f"{video.stem}-frame-plan.json"
    plan_path.write_text(json.dumps(plan, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return plan_path


def extract_frames(repo: Path, video_name: str, before: float, after: float, resolution: int) -> int:
    if not tool_available("ffmpeg"):
        print("ffmpeg is required for frame extraction.", file=sys.stderr)
        return 2
    video = resolve_video(repo, video_name)
    if not video.exists():
        print(f"Video not found: {video}", file=sys.stderr)
        return 3
    _, output_dir, _ = ensure_dirs(repo)
    plan_path = output_dir / f"{video.stem}-frame-plan.json"
    if not plan_path.exists():
        transcript = find_transcript(video)
        if not transcript:
            print("Transcript is required before extracting targeted frames.", file=sys.stderr)
            return 4
        plan_path = build_frame_plan(video, transcript, repo, max_moments=12)
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    frames_dir = output_dir / f"{video.stem}-frames"
    frames_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    for index, moment in enumerate(plan.get("moments", []), start=1):
        center = float(moment["timestamp"])
        for offset, label in [(-before, "before"), (0.0, "at"), (after, "after")]:
            timestamp = max(0.0, center + offset)
            target = frames_dir / f"moment_{index:02d}_{label}_{format_stamp(timestamp).replace(':', '-')}.jpg"
            cmd = [
                "ffmpeg",
                "-hide_banner",
                "-loglevel",
                "error",
                "-y",
                "-ss",
                f"{timestamp:.3f}",
                "-i",
                str(video),
                "-frames:v",
                "1",
                "-vf",
                f"scale={resolution}:-2",
                "-q:v",
                "4",
                str(target),
            ]
            result = subprocess.run(cmd, capture_output=True, text=True)
            if result.returncode != 0:
                print(f"ffmpeg failed at {timestamp:.2f}s: {result.stderr.strip()}", file=sys.stderr)
                return 5
            rows.append({"path": rel(target, repo), "timestamp": timestamp, "reason": moment["reason"]})
    md_path = output_dir / f"{video.stem}-frames.md"
    lines = [f"# Evidence Frames: {video.stem}", "", f"- Video: `{rel(video, repo)}`", f"- Frame plan: `{rel(plan_path, repo)}`", "", "## Frames", ""]
    for row in rows:
        lines.extend([f"### {format_stamp(row['timestamp'])}", "", f"![frame]({Path(row['path']).as_posix()})", "", f"- Reason: {row['reason']}", ""])
    md_path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
    print(json.dumps({"frames_dir": rel(frames_dir, repo), "frames_md": rel(md_path, repo), "frames": rows}, indent=2, ensure_ascii=False))
    return 0


def archive(repo: Path, video_name: str) -> int:
    input_dir, _, processed_dir = ensure_dirs(repo)
    video = resolve_video(repo, video_name)
    if not video.exists():
        print(f"Video not found: {video}", file=sys.stderr)
        return 3
    transcript = find_transcript(video)
    audio = video.with_name(video.stem + ".wav")
    archive_dir = processed_dir / video.stem
    archive_dir.mkdir(parents=True, exist_ok=True)
    moved = []
    for candidate in (video, transcript, audio):
        if candidate and candidate.exists():
            target = archive_dir / candidate.name
            if target.exists():
                target = archive_dir / f"{candidate.stem}-archived{candidate.suffix}"
            shutil.move(str(candidate), str(target))
            moved.append(rel(target, repo))
    print(json.dumps({"archive_dir": rel(archive_dir, repo), "moved": moved}, indent=2))
    return 0


def cmd_init(args: argparse.Namespace) -> int:
    repo = Path(args.repo).resolve()
    input_dir, output_dir, processed_dir = ensure_dirs(repo)
    print(json.dumps({"input": rel(input_dir, repo), "output": rel(output_dir, repo), "processed": rel(processed_dir, repo)}, indent=2))
    return 0


def cmd_check(args: argparse.Namespace) -> int:
    repo = Path(args.repo).resolve()
    input_dir, output_dir, processed_dir = ensure_dirs(repo)
    openai_key, key_source = read_openai_key(repo)
    payload = {
        "input_dir": rel(input_dir, repo),
        "output_dir": rel(output_dir, repo),
        "processed_dir": rel(processed_dir, repo),
        "ffmpeg": tool_available("ffmpeg"),
        "ffprobe": tool_available("ffprobe"),
        "local_whisper": tool_available("whisper"),
        "local_whisper_command_template": bool(os.environ.get("VIDEO_TO_TASKS_WHISPER_COMMAND_TEMPLATE")),
        "env_file": rel(repo / ".env", repo) if (repo / ".env").exists() else None,
        "env_example": rel(repo / ".env.example", repo) if (repo / ".env.example").exists() else None,
        "openai_key_present": bool(openai_key),
        "openai_key_source": key_source,
        "videos": [item.to_dict(repo) for item in list_videos(repo)],
    }
    print(json.dumps(payload, indent=2, ensure_ascii=False))
    return 0


def cmd_import(args: argparse.Namespace) -> int:
    return import_recording(Path(args.repo).resolve(), args.source)


def cmd_setup_env(args: argparse.Namespace) -> int:
    repo = Path(args.repo).resolve()
    env_path = setup_env(repo)
    _, source = read_openai_key(repo)
    print(
        json.dumps(
            {
                "env_file": rel(env_path, repo),
                "openai_key_present": source is not None,
                "message": "Add OPENAI_API_KEY to this file before using OpenAI transcription.",
            },
            indent=2,
            ensure_ascii=False,
        )
    )
    return 0


def cmd_prepare(args: argparse.Namespace) -> int:
    repo = Path(args.repo).resolve()
    videos = list_videos(repo)
    if not videos:
        print("No videos found. Put recordings in docs/video-to-tasks/input/.", file=sys.stderr)
        return 3
    results = []
    for item in videos:
        extracted = extract_audio(item)
        results.append({**item.to_dict(repo), "audio_extracted_now": extracted})
    print(json.dumps({"prepared": results}, indent=2, ensure_ascii=False))
    return 0


def cmd_transcribe_openai(args: argparse.Namespace) -> int:
    if not args.confirm_openai:
        print("OpenAI transcription requires explicit user approval. Re-run with --confirm-openai only after approval.", file=sys.stderr)
        return 5
    return transcribe_openai(Path(args.repo).resolve(), args.video, args.model, args.force)


def cmd_transcribe_local(args: argparse.Namespace) -> int:
    return transcribe_local(
        Path(args.repo).resolve(),
        args.video,
        args.provider,
        args.model,
        args.output_format,
        args.command_template,
        args.force,
    )


def cmd_frame_plan(args: argparse.Namespace) -> int:
    repo = Path(args.repo).resolve()
    video = resolve_video(repo, args.video)
    if not video.exists():
        print(f"Video not found: {video}", file=sys.stderr)
        return 3
    transcript = find_transcript(video)
    if not transcript:
        print("Transcript is required before frame planning.", file=sys.stderr)
        return 4
    plan_path = build_frame_plan(video, transcript, repo, args.max_moments)
    print(json.dumps({"frame_plan": rel(plan_path, repo)}, indent=2))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Convert recorded walkthroughs into task-ready evidence.")
    parser.add_argument("--repo", default=".", help="Repository root (default: current directory)")
    sub = parser.add_subparsers(dest="command", required=True)

    init_p = sub.add_parser("init", help="Create local workflow folders")
    init_p.set_defaults(func=cmd_init)

    check_p = sub.add_parser("check", help="Report workflow state")
    check_p.set_defaults(func=cmd_check)

    import_p = sub.add_parser("import", help="Copy an accessible recording or recording folder into workflow input")
    import_p.add_argument("--source", required=True, help="Local video file or directory containing recordings")
    import_p.set_defaults(func=cmd_import)

    setup_env_p = sub.add_parser("setup-env", help="Create local .env from .env.example when missing")
    setup_env_p.set_defaults(func=cmd_setup_env)

    prepare_p = sub.add_parser("prepare", help="Extract local audio for videos")
    prepare_p.set_defaults(func=cmd_prepare)

    transcribe_p = sub.add_parser("transcribe-openai", help="Create transcript with OpenAI after explicit approval")
    transcribe_p.add_argument("--video", required=True)
    transcribe_p.add_argument("--model", default="whisper-1")
    transcribe_p.add_argument("--confirm-openai", action="store_true")
    transcribe_p.add_argument("--force", action="store_true")
    transcribe_p.set_defaults(func=cmd_transcribe_openai)

    local_transcribe_p = sub.add_parser("transcribe-local", help="Create transcript with a locally configured transcription provider")
    local_transcribe_p.add_argument("--video", required=True)
    local_transcribe_p.add_argument("--provider", default="whisper", choices=["whisper"])
    local_transcribe_p.add_argument("--model", default="base")
    local_transcribe_p.add_argument("--output-format", default="vtt", choices=["vtt", "srt", "txt"])
    local_transcribe_p.add_argument("--command-template")
    local_transcribe_p.add_argument("--force", action="store_true")
    local_transcribe_p.set_defaults(func=cmd_transcribe_local)

    plan_p = sub.add_parser("frame-plan", help="Create timestamp plan from transcript intent")
    plan_p.add_argument("--video", required=True)
    plan_p.add_argument("--max-moments", type=int, default=12)
    plan_p.set_defaults(func=cmd_frame_plan)

    frames_p = sub.add_parser("extract-frames", help="Extract frames around frame-plan moments")
    frames_p.add_argument("--video", required=True)
    frames_p.add_argument("--before", type=float, default=1.0)
    frames_p.add_argument("--after", type=float, default=1.0)
    frames_p.add_argument("--resolution", type=int, default=1024)
    frames_p.set_defaults(func=lambda args: extract_frames(Path(args.repo).resolve(), args.video, args.before, args.after, args.resolution))

    archive_p = sub.add_parser("archive", help="Move source media/transcript into processed")
    archive_p.add_argument("--video", required=True)
    archive_p.set_defaults(func=lambda args: archive(Path(args.repo).resolve(), args.video))
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
