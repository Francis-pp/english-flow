# /// script
# requires-python = ">=3.11"
# dependencies = [
#   "edge-tts>=7.0.0",
# ]
# ///
"""Text-to-speech generator for english-flow daily stories.

Default engine uses Microsoft Edge neural TTS via edge-tts.
Includes a clean stub for future local Qwen3-TTS / CosyVoice on Apple Silicon (48GB).
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import re
import sys
from pathlib import Path
from typing import Any

import edge_tts

DEFAULT_VOICE = "en-US-AndrewMultilingualNeural"
DEFAULT_RATE = "+0%"


class CliError(Exception):
    """Structured error emitted as JSON to stderr."""

    def __init__(self, message: str, *, code: str = "error", exit_code: int = 1) -> None:
        super().__init__(message)
        self.message = message
        self.code = code
        self.exit_code = exit_code


class JsonArgumentParser(argparse.ArgumentParser):
    def error(self, message: str) -> None:  # type: ignore[override]
        raise CliError(message, code="invalid_arguments", exit_code=2)


def emit_json(payload: dict[str, Any], *, stream: Any = sys.stdout) -> None:
    print(json.dumps(payload, ensure_ascii=False, indent=2), file=stream)


def strip_markdown(text: str) -> str:
    """Strip Markdown and Obsidian formatting while preserving punctuation & apostrophes."""
    # Remove optional YAML frontmatter if reading a full Markdown note.
    cleaned = re.sub(r"\A---\s*\n.*?\n---\s*(?:\n|\Z)", "", text, flags=re.DOTALL)
    # Remove HTML comments.
    cleaned = re.sub(r"<!--.*?-->", "", cleaned, flags=re.DOTALL)
    # Remove fenced code block fence lines (```lang / ```).
    cleaned = re.sub(r"(?m)^\s*```[^\n]*$", "", cleaned)
    # Remove Obsidian embeds ![[...]] completely.
    cleaned = re.sub(r"!\[\[[^\]]*\]\]", "", cleaned)
    # Convert Obsidian wikilinks [[page|alias]] -> alias, [[page]] -> page.
    cleaned = re.sub(r"\[\[[^\]|]+\|([^\]]+)\]\]", r"\1", cleaned)
    cleaned = re.sub(r"\[\[([^\]]+)\]\]", r"\1", cleaned)
    # Remove Markdown images ![alt](url).
    cleaned = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", cleaned)
    # Convert Markdown links [text](url) -> text.
    cleaned = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", cleaned)
    # Strip inline code backticks while preserving inner text.
    cleaned = re.sub(r"`([^`\n]+)`", r"\1", cleaned)
    cleaned = cleaned.replace("`", "")
    # Remove horizontal rule lines.
    cleaned = re.sub(r"(?m)^\s*([-*_])(?:\s*\1){2,}\s*$", "", cleaned)
    # Remove Markdown headings (# ...), blockquotes (> ...), and unordered bullets (- / * / +).
    cleaned = re.sub(r"(?m)^\s*#{1,6}\s+", "", cleaned)
    cleaned = re.sub(r"(?m)^\s*(?:>\s?)+", "", cleaned)
    cleaned = re.sub(r"(?m)^\s*[-*+]\s+", "", cleaned)
    # Strip emphasis/strikethrough wrappers without disturbing apostrophes or snake_case.
    cleaned = re.sub(r"\*\*\*([^\n]+?)\*\*\*", r"\1", cleaned)
    cleaned = re.sub(r"___([^\n]+?)___", r"\1", cleaned)
    cleaned = re.sub(r"\*\*([^\n]+?)\*\*", r"\1", cleaned)
    cleaned = re.sub(r"__([^\n]+?)__", r"\1", cleaned)
    cleaned = re.sub(r"~~([^\n~]+?)~~", r"\1", cleaned)
    cleaned = re.sub(r"\*([^\n*]+?)\*", r"\1", cleaned)
    cleaned = re.sub(r"(?<!\w)_([^\n_]+?)_(?!\w)", r"\1", cleaned)
    # Collapse excess whitespace into single spaces.
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


def synthesize_edge(text: str, out_path: Path, voice: str, rate: str) -> None:
    """Synthesize speech using Microsoft Edge neural TTS and verify non-empty output."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = out_path.parent / f".{out_path.name}.tmp"

    async def _run() -> None:
        communicate = edge_tts.Communicate(text, voice, rate=rate)
        await communicate.save(str(tmp_path))

    try:
        asyncio.run(_run())
        if not tmp_path.exists() or tmp_path.stat().st_size == 0:
            raise RuntimeError(f"edge-tts produced empty audio output for voice '{voice}'.")
        os.replace(tmp_path, out_path)
    except Exception:
        if tmp_path.exists():
            try:
                tmp_path.unlink()
            except OSError:
                pass
        raise


def synthesize_local_qwen3(text: str, out_path: Path, voice: str, rate: str) -> None:
    """Stub for local Qwen3-TTS / CosyVoice inference on macOS Apple Silicon (48GB).

    Integration options on M-series 48GB unified memory:
      1. Run a local OpenAI-compatible TTS server (e.g. mlx-audio / CosyVoice / Qwen3-TTS)
         listening on http://127.0.0.1:8000/v1/audio/speech and POST {input, voice, speed},
         then write the returned MP3/WAV bytes to `out_path` (transcode via ffmpeg if WAV).
      2. Or invoke an MLX Python runner in its own dedicated uv env via subprocess so this
         script keeps minimal dependencies.
    """
    _ = (text, out_path, voice, rate)
    raise NotImplementedError(
        "Local 'qwen3' engine is not wired yet. On macOS Apple Silicon (48GB), start a local "
        "Qwen3-TTS / CosyVoice server (e.g. via mlx-audio on http://127.0.0.1:8000/v1/audio/speech) "
        "and implement POST -> out_path (or ffmpeg WAV->MP3) inside synthesize_local_qwen3() in "
        "scripts/tts_gen.py. Use --engine edge in the meantime."
    )


def build_parser() -> JsonArgumentParser:
    parser = JsonArgumentParser(
        prog="tts_gen.py",
        description=(
            "Generate MP3 audio from text or Markdown files for english-flow. "
            "Markdown formatting is automatically stripped before synthesis."
        ),
    )
    input_group = parser.add_mutually_exclusive_group(required=True)
    input_group.add_argument("--text", help="Direct text (or Markdown string) to synthesize.")
    input_group.add_argument("--file", help="Path to a .md or .txt file to synthesize.")
    parser.add_argument("--out", required=True, help="Output MP3 file path (parent directories created automatically).")
    parser.add_argument(
        "--voice",
        default=DEFAULT_VOICE,
        help=(
            f"TTS voice name (default: {DEFAULT_VOICE}). "
            "Recommended alternatives: en-US-AvaNeural (US female), en-GB-SoniaNeural (UK female)."
        ),
    )
    parser.add_argument(
        "--rate",
        default=DEFAULT_RATE,
        help='Speech rate adjustment (default: "+0%%"; examples: "+10%%", "--rate=-10%%").',
    )
    parser.add_argument(
        "--engine",
        choices=("edge", "qwen3"),
        default="edge",
        help="TTS engine backend (default: edge; qwen3 is a local Apple Silicon stub).",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    try:
        args = parser.parse_args(argv)
        if args.file is not None:
            file_path = Path(args.file).expanduser().resolve()
            if not file_path.exists():
                raise CliError(f"Input file not found: {file_path}", code="file_not_found")
            try:
                raw_text = file_path.read_text(encoding="utf-8")
            except OSError as exc:
                raise CliError(f"Failed to read {file_path}: {exc}", code="io_error") from exc
        else:
            raw_text = args.text

        cleaned_text = strip_markdown(raw_text)
        if not cleaned_text:
            raise CliError("Input text is empty after stripping Markdown formatting.", code="empty_text", exit_code=2)

        out_path = Path(args.out).expanduser().resolve()
        if args.engine == "edge":
            synthesize_edge(cleaned_text, out_path, args.voice, args.rate)
        elif args.engine == "qwen3":
            synthesize_local_qwen3(cleaned_text, out_path, args.voice, args.rate)
        else:
            raise CliError(f"Unsupported engine: {args.engine}", code="invalid_engine", exit_code=2)

        size_bytes = out_path.stat().st_size
        emit_json(
            {
                "status": "ok",
                "engine": args.engine,
                "voice": args.voice,
                "rate": args.rate,
                "out": str(out_path),
                "bytes": size_bytes,
                "text_chars": len(cleaned_text),
            },
            stream=sys.stdout,
        )
        return 0
    except NotImplementedError as exc:
        emit_json({"error": str(exc), "code": "not_implemented"}, stream=sys.stderr)
        return 2
    except CliError as exc:
        emit_json({"error": exc.message, "code": exc.code}, stream=sys.stderr)
        return exc.exit_code
    except Exception as exc:  # pragma: no cover - safety net for JSON contract
        emit_json({"error": str(exc), "code": "synthesis_error"}, stream=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
