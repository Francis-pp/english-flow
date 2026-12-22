# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Standalone vocabulary importer for the english-flow deck.json schema.

Supports:
  - --seed: imports <data_dir>/seed_chunks.json (idempotent, case-insensitive dedup)
  - --csv <path>: imports NGSL-S / NGSL / COCA / generic CSV wordlists (pure stdlib)

Data directory resolution priority:
  1. --data-dir CLI flag
  2. ENGLISH_FLOW_DATA_DIR environment variable
  3. <skill_dir>/data/ (parent of scripts/ + "data")
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

DECK_VERSION = 1

TERM_ALIASES = ("term", "word", "headword", "expression", "chunk", "lemma", "vocabulary")
MEANING_ALIASES = ("meaning", "definition", "translation", "gloss", "chinese", "zh", "cn")
CATEGORY_ALIASES = ("category", "pos", "tag", "tags", "domain", "type")
LEVEL_ALIASES = ("level", "cefr")
EXTRA_HEADER_HINTS = ("rank", "sfi", "frequency", "freq", "id", "index", "notes", "example", "english", "phrase")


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


def resolve_data_dir(cli_data_dir: str | None) -> Path:
    if cli_data_dir:
        return Path(cli_data_dir).expanduser().resolve()
    env_dir = os.environ.get("ENGLISH_FLOW_DATA_DIR")
    if env_dir:
        return Path(env_dir).expanduser().resolve()
    return Path(__file__).resolve().parent.parent / "data"


def iso_utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def normalize_term(term: str) -> str:
    return term.strip().lower()


def atomic_write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.parent / f"{path.name}.tmp"
    serialized = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    try:
        with tmp_path.open("w", encoding="utf-8") as fh:
            fh.write(serialized)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp_path, path)
    except Exception:
        if tmp_path.exists():
            try:
                tmp_path.unlink()
            except OSError:
                pass
        raise


def load_deck(deck_path: Path) -> dict[str, Any]:
    if not deck_path.exists():
        return {
            "version": DECK_VERSION,
            "updated_at": iso_utc_now(),
            "scheduler": None,
            "cards": {},
        }
    try:
        data = json.loads(deck_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise CliError(f"Corrupt JSON in {deck_path}: {exc}", code="invalid_deck") from exc
    except OSError as exc:
        raise CliError(f"Failed to read {deck_path}: {exc}", code="io_error") from exc

    if not isinstance(data, dict) or not isinstance(data.get("cards"), dict):
        raise CliError(
            f"Invalid deck schema in {deck_path}: expected object with 'cards' dictionary.",
            code="invalid_deck",
        )
    data.setdefault("version", DECK_VERSION)
    data.setdefault("scheduler", None)
    return data


def max_existing_card_id(deck: dict[str, Any]) -> int:
    max_id = 0
    for entry in deck["cards"].values():
        if not isinstance(entry, dict):
            continue
        top_id = entry.get("card_id")
        if isinstance(top_id, int) and not isinstance(top_id, bool) and top_id > max_id:
            max_id = top_id
        card_dict = entry.get("card")
        if isinstance(card_dict, dict):
            nested_id = card_dict.get("card_id")
            if isinstance(nested_id, int) and not isinstance(nested_id, bool) and nested_id > max_id:
                max_id = nested_id
    return max_id


def detect_csv_source(csv_path: Path, override_source: str | None) -> str:
    if override_source:
        return override_source.strip().lower()
    lower_name = csv_path.name.lower()
    if "ngsl" in lower_name:
        return "ngsl"
    if "coca" in lower_name:
        return "coca"
    return "csv"


def find_column_index(headers: list[str], aliases: tuple[str, ...]) -> int | None:
    lowered = [h.strip().lstrip("\ufeff").lower() for h in headers]
    for alias in aliases:
        if alias in lowered:
            return lowered.index(alias)
    return None


def looks_like_header(row: list[str]) -> bool:
    lowered = {cell.strip().lstrip("\ufeff").lower() for cell in row if cell.strip()}
    known = set(TERM_ALIASES) | set(MEANING_ALIASES) | set(CATEGORY_ALIASES) | set(LEVEL_ALIASES) | set(EXTRA_HEADER_HINTS)
    return bool(lowered & known)


def build_existing_key_set(deck: dict[str, Any]) -> set[str]:
    keys: set[str] = set()
    for k, entry in deck["cards"].items():
        keys.add(normalize_term(str(k)))
        if isinstance(entry, dict) and entry.get("term"):
            keys.add(normalize_term(str(entry["term"])))
    return keys


def import_records(
    deck: dict[str, Any],
    existing_keys: set[str],
    records: list[dict[str, str]],
    source: str,
    next_id: int,
    now_iso: str,
) -> tuple[int, int, int, int]:
    added = 0
    skipped_dupes = 0
    skipped_empty = 0

    for rec in records:
        term = rec.get("term", "").strip()
        if not term:
            skipped_empty += 1
            continue
        norm = normalize_term(term)
        if norm in existing_keys:
            skipped_dupes += 1
            continue

        deck["cards"][norm] = {
            "term": term,
            "meaning": rec.get("meaning", "").strip(),
            "category": rec.get("category", "").strip(),
            "level": rec.get("level", "").strip(),
            "source": source,
            "status": "new",
            "card_id": next_id,
            "card": None,
            "added_at": now_iso,
            "last_reviewed_at": None,
            "review_count": 0,
        }
        existing_keys.add(norm)
        next_id += 1
        added += 1

    return added, skipped_dupes, skipped_empty, next_id


def read_seed_records(seed_path: Path) -> list[dict[str, str]]:
    if not seed_path.exists():
        raise CliError(f"Seed file not found: {seed_path}", code="seed_not_found")
    try:
        raw = json.loads(seed_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise CliError(f"Invalid JSON in {seed_path}: {exc}", code="invalid_seed") from exc
    except OSError as exc:
        raise CliError(f"Failed to read {seed_path}: {exc}", code="io_error") from exc

    if not isinstance(raw, list):
        raise CliError(f"Expected JSON array in {seed_path}.", code="invalid_seed")

    records: list[dict[str, str]] = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        records.append(
            {
                "term": str(item.get("term") or ""),
                "meaning": str(item.get("meaning") or ""),
                "category": str(item.get("category") or ""),
                "level": str(item.get("level") or ""),
            }
        )
    return records


def read_csv_records(csv_path: Path) -> list[dict[str, str]]:
    if not csv_path.exists():
        raise CliError(f"CSV file not found: {csv_path}", code="csv_not_found")

    try:
        with csv_path.open("r", encoding="utf-8-sig", newline="") as fh:
            reader = csv.reader(fh)
            rows = [row for row in reader if any(cell.strip() for cell in row)]
    except OSError as exc:
        raise CliError(f"Failed to read {csv_path}: {exc}", code="io_error") from exc
    except UnicodeDecodeError as exc:
        raise CliError(f"CSV file must be UTF-8 encoded: {csv_path} ({exc})", code="invalid_csv") from exc

    if not rows:
        return []

    first_row = rows[0]
    if looks_like_header(first_row):
        headers = first_row
        data_rows = rows[1:]
        term_idx = find_column_index(headers, TERM_ALIASES)
        if term_idx is None:
            term_idx = 0
        meaning_idx = find_column_index(headers, MEANING_ALIASES)
        category_idx = find_column_index(headers, CATEGORY_ALIASES)
        level_idx = find_column_index(headers, LEVEL_ALIASES)
    else:
        data_rows = rows
        term_idx = 0
        meaning_idx = None
        category_idx = None
        level_idx = None

    def cell(row: list[str], idx: int | None) -> str:
        if idx is None or idx >= len(row):
            return ""
        return row[idx].strip()

    records: list[dict[str, str]] = []
    for row in data_rows:
        records.append(
            {
                "term": cell(row, term_idx),
                "meaning": cell(row, meaning_idx),
                "category": cell(row, category_idx),
                "level": cell(row, level_idx),
            }
        )
    return records


def build_parser() -> JsonArgumentParser:
    parser = JsonArgumentParser(
        prog="import_vocab.py",
        description="Import seed_chunks.json and/or CSV wordlists (NGSL/NGSL-S/COCA/generic) into deck.json.",
    )
    parser.add_argument(
        "--seed",
        action="store_true",
        help="Import <data_dir>/seed_chunks.json (idempotent, case-insensitive dedup).",
    )
    parser.add_argument(
        "--csv",
        action="append",
        dest="csv_paths",
        default=[],
        help="Path to a CSV wordlist (repeatable). Auto-detects term/meaning/category/level headers.",
    )
    parser.add_argument(
        "--source",
        default=None,
        help="Source tag for --csv imports (default: auto-detect ngsl/coca from filename, else 'csv').",
    )
    parser.add_argument(
        "--data-dir",
        default=None,
        help="Override data directory (priority: --data-dir > ENGLISH_FLOW_DATA_DIR > <skill_dir>/data).",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    try:
        args = parser.parse_args(argv)
        if not args.seed and not args.csv_paths:
            raise CliError("Specify at least one of --seed or --csv <path>.", code="invalid_arguments", exit_code=2)

        data_dir = resolve_data_dir(args.data_dir)
        deck_path = data_dir / "deck.json"
        deck = load_deck(deck_path)
        existing_keys = build_existing_key_set(deck)
        next_id = max_existing_card_id(deck) + 1
        now_iso = iso_utc_now()

        total_added = 0
        total_dupes = 0
        total_empty = 0
        sources_processed: list[dict[str, Any]] = []

        if args.seed:
            seed_path = data_dir / "seed_chunks.json"
            records = read_seed_records(seed_path)
            added, dupes, empty, next_id = import_records(deck, existing_keys, records, "seed", next_id, now_iso)
            total_added += added
            total_dupes += dupes
            total_empty += empty
            sources_processed.append(
                {
                    "source": "seed",
                    "path": str(seed_path),
                    "added": added,
                    "skipped_duplicates": dupes,
                    "skipped_empty": empty,
                }
            )

        for raw_csv in args.csv_paths:
            csv_path = Path(raw_csv).expanduser().resolve()
            source = detect_csv_source(csv_path, args.source)
            records = read_csv_records(csv_path)
            added, dupes, empty, next_id = import_records(deck, existing_keys, records, source, next_id, now_iso)
            total_added += added
            total_dupes += dupes
            total_empty += empty
            sources_processed.append(
                {
                    "source": source,
                    "path": str(csv_path),
                    "added": added,
                    "skipped_duplicates": dupes,
                    "skipped_empty": empty,
                }
            )

        deck["version"] = DECK_VERSION
        deck["updated_at"] = now_iso
        atomic_write_json(deck_path, deck)

        emit_json(
            {
                "added": total_added,
                "skipped_duplicates": total_dupes,
                "skipped_empty": total_empty,
                "total_in_deck": len(deck["cards"]),
                "sources_processed": sources_processed,
                "data_dir": str(data_dir),
                "deck_path": str(deck_path),
            },
            stream=sys.stdout,
        )
        return 0
    except CliError as exc:
        emit_json({"error": exc.message, "code": exc.code}, stream=sys.stderr)
        return exc.exit_code
    except Exception as exc:  # pragma: no cover - safety net for JSON contract
        emit_json({"error": str(exc), "code": "unexpected_error"}, stream=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
