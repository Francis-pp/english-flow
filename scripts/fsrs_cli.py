# /// script
# requires-python = ">=3.11"
# dependencies = [
#   "fsrs>=6.0.0",
# ]
# ///
"""FSRS-6 spaced-repetition CLI for the english-flow skill.

All commands emit clean JSON to stdout and JSON error objects to stderr.
Data directory resolution priority:
  1. --data-dir CLI flag
  2. ENGLISH_FLOW_DATA_DIR environment variable
  3. <skill_dir>/data/ (parent of scripts/ + "data")
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fsrs import Card, Rating, Scheduler

DECK_VERSION = 1
VALID_LEVELS = ("A2-B1", "B1-B2", "B2-C1")
VALID_SOURCES = ("seed", "ngsl", "coca", "wild", "csv")
VALID_STATUSES = ("new", "active", "mastered")
LIST_STATUS_CHOICES = ("new", "active", "mastered", "due")
ADJACENT_LEVELS: dict[str, set[str]] = {
    "A2-B1": {"B1-B2"},
    "B1-B2": {"A2-B1", "B2-C1"},
    "B2-C1": {"B1-B2"},
}


class CliError(Exception):
    """Structured error emitted as JSON to stderr."""

    def __init__(self, message: str, *, code: str = "error", extra: dict[str, Any] | None = None, exit_code: int = 1) -> None:
        super().__init__(message)
        self.message = message
        self.code = code
        self.extra = extra or {}
        self.exit_code = exit_code


class JsonArgumentParser(argparse.ArgumentParser):
    """ArgumentParser that reports argument errors as structured JSON."""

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


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def iso_utc(dt: datetime) -> str:
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    else:
        dt = dt.astimezone(timezone.utc)
    return dt.isoformat()


def parse_utc(value: str | None) -> datetime | None:
    if not value:
        return None
    dt = datetime.fromisoformat(value)
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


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


def default_scheduler() -> Scheduler:
    # Daily-session SRS: empty learning/relearning steps keep intervals at day scale
    # (Again/Hard ~1d, Good ~2d, Easy ~8-10d) instead of FSRS's default 1m/10m steps.
    return Scheduler(
        learning_steps=(),
        relearning_steps=(),
        enable_fuzzing=True,
    )


def load_scheduler(raw: Any) -> Scheduler:
    if isinstance(raw, dict) and "parameters" in raw:
        try:
            sched = Scheduler.from_dict(raw)
            if sched.learning_steps or sched.relearning_steps:
                # Enforce daily-session day-level intervals even if config had sub-day steps.
                return Scheduler(
                    parameters=sched.parameters,
                    desired_retention=sched.desired_retention,
                    learning_steps=(),
                    relearning_steps=(),
                    maximum_interval=sched.maximum_interval,
                    enable_fuzzing=sched.enable_fuzzing,
                )
            return sched
        except Exception as exc:
            raise CliError(f"Invalid scheduler config in deck.json: {exc}", code="invalid_deck") from exc
    return default_scheduler()


def empty_deck(scheduler: Scheduler | None = None) -> dict[str, Any]:
    sched = scheduler or default_scheduler()
    return {
        "version": DECK_VERSION,
        "updated_at": iso_utc(utc_now()),
        "scheduler": sched.to_dict(),
        "cards": {},
    }


def load_deck(deck_path: Path, *, required: bool = False) -> tuple[dict[str, Any], Scheduler]:
    if not deck_path.exists():
        if required:
            raise CliError(
                f"Deck file not found: {deck_path}. Run import_vocab.py --seed or fsrs_cli.py add first.",
                code="deck_not_found",
            )
        sched = default_scheduler()
        return empty_deck(sched), sched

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

    sched = load_scheduler(data.get("scheduler"))
    data.setdefault("version", DECK_VERSION)
    data["scheduler"] = sched.to_dict()
    return data, sched


def save_deck(deck_path: Path, deck: dict[str, Any], scheduler: Scheduler) -> None:
    deck["version"] = DECK_VERSION
    deck["updated_at"] = iso_utc(utc_now())
    deck["scheduler"] = scheduler.to_dict()
    atomic_write_json(deck_path, deck)


def read_profile_level(data_dir: Path) -> str | None:
    profile_path = data_dir / "profile.json"
    if not profile_path.exists():
        return None
    try:
        profile = json.loads(profile_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    if not isinstance(profile, dict):
        return None
    level = profile.get("level")
    if isinstance(level, str) and level.strip() in VALID_LEVELS:
        return level.strip()
    return None


def allocate_next_card_id(deck: dict[str, Any]) -> int:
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
    return max_id + 1


def card_from_entry(entry: dict[str, Any], *, fallback_id: int | None = None) -> Card | None:
    card_dict = entry.get("card")
    if isinstance(card_dict, dict):
        return Card.from_dict(card_dict)
    if fallback_id is not None:
        return Card(card_id=fallback_id)
    return None


def build_entry_view(
    entry: dict[str, Any],
    scheduler: Scheduler,
    now: datetime,
    *,
    bucket: str | None = None,
) -> dict[str, Any]:
    card_obj = card_from_entry(entry)
    due_iso: str | None = None
    retrievability: float | None = None
    stability: float | None = None
    difficulty: float | None = None
    card_id = entry.get("card_id")

    if card_obj is not None:
        if card_id is None:
            card_id = card_obj.card_id
        due_iso = iso_utc(card_obj.due)
        if entry.get("status") == "active":
            retrievability = round(float(scheduler.get_card_retrievability(card_obj, now)), 4)
        if card_obj.stability is not None:
            stability = round(float(card_obj.stability), 4)
        if card_obj.difficulty is not None:
            difficulty = round(float(card_obj.difficulty), 4)

    view: dict[str, Any] = {
        "term": entry.get("term", ""),
        "meaning": entry.get("meaning", ""),
        "category": entry.get("category", ""),
        "level": entry.get("level") or "",
        "source": entry.get("source", ""),
        "status": entry.get("status", "new"),
        "card_id": card_id,
        "added_at": entry.get("added_at"),
        "last_reviewed_at": entry.get("last_reviewed_at"),
        "review_count": entry.get("review_count", 0),
        "due": due_iso,
        "retrievability": retrievability,
        "stability": stability,
        "difficulty": difficulty,
    }
    if bucket is not None:
        view["bucket"] = bucket
    return view


def level_priority(entry_level: str, target_level: str | None) -> int:
    if not target_level:
        return 0
    cleaned = entry_level.strip()
    if not cleaned:
        return 3
    if cleaned == target_level:
        return 0
    if cleaned in ADJACENT_LEVELS.get(target_level, set()):
        return 1
    if cleaned in VALID_LEVELS:
        return 2
    return 3


def source_tiebreak(source: str) -> int:
    # Prioritize user-captured wild chunks and curated seed chunks over bulk CSV imports
    # when level priority is tied.
    if source in ("wild", "seed"):
        return 0
    return 1


def find_entry_key(cards: dict[str, Any], raw_term: str) -> str | None:
    key = normalize_term(raw_term)
    if key in cards:
        return key
    for existing_key, entry in cards.items():
        if isinstance(entry, dict) and normalize_term(str(entry.get("term", ""))) == key:
            return existing_key
    return None


def cmd_pull(args: argparse.Namespace) -> dict[str, Any]:
    if args.budget < 0:
        raise CliError("--budget must be >= 0.", code="invalid_arguments", exit_code=2)
    if args.max_new < 0:
        raise CliError("--max-new must be >= 0.", code="invalid_arguments", exit_code=2)

    data_dir = resolve_data_dir(getattr(args, "data_dir", None))
    deck_path = data_dir / "deck.json"
    deck, scheduler = load_deck(deck_path, required=False)
    now = utc_now()
    local_date = datetime.now().astimezone().date().isoformat()

    level_pref = args.level or read_profile_level(data_dir)

    due_candidates: list[tuple[float, datetime, str, dict[str, Any]]] = []
    new_candidates: list[tuple[int, int, str, int, str, dict[str, Any]]] = []

    for key, entry in deck["cards"].items():
        if not isinstance(entry, dict):
            continue
        status = entry.get("status")
        if status == "active":
            card_obj = card_from_entry(entry)
            if card_obj is None:
                continue
            due_dt = card_obj.due if card_obj.due.tzinfo else card_obj.due.replace(tzinfo=timezone.utc)
            due_dt = due_dt.astimezone(timezone.utc)
            if due_dt <= now:
                retr = float(scheduler.get_card_retrievability(card_obj, now))
                due_candidates.append((retr, due_dt, key, entry))
        elif status == "new":
            entry_level = str(entry.get("level") or "")
            lvl_rank = level_priority(entry_level, level_pref)
            src_rank = source_tiebreak(str(entry.get("source") or ""))
            added_at = str(entry.get("added_at") or "")
            cid = entry.get("card_id")
            cid_sort = cid if isinstance(cid, int) and not isinstance(cid, bool) else 10**12
            new_candidates.append((lvl_rank, src_rank, added_at, cid_sort, key, entry))

    due_candidates.sort(key=lambda item: (item[0], item[1], item[2]))
    total_due_backlog = len(due_candidates)
    due_selected_raw = due_candidates[: args.budget]
    due_cards = [
        build_entry_view(entry, scheduler, now, bucket="due")
        for _, _, _, entry in due_selected_raw
    ]

    remaining = max(0, args.budget - len(due_cards))
    stopped_new_due_to_backlog = args.budget > 0 and len(due_cards) >= args.budget

    new_cards: list[dict[str, Any]] = []
    if not stopped_new_due_to_backlog and remaining > 0 and args.max_new > 0:
        new_candidates.sort(key=lambda item: (item[0], item[1], item[2], item[3], item[4]))
        new_limit = min(args.max_new, remaining)
        new_cards = [
            build_entry_view(entry, scheduler, now, bucket="new")
            for _, _, _, _, _, entry in new_candidates[:new_limit]
        ]

    return {
        "date": local_date,
        "budget": args.budget,
        "max_new": args.max_new,
        "level_preference": level_pref,
        "due_count_selected": len(due_cards),
        "new_count_selected": len(new_cards),
        "total_due_backlog": total_due_backlog,
        "stopped_new_due_to_backlog": stopped_new_due_to_backlog,
        "due_cards": due_cards,
        "new_cards": new_cards,
        "items": due_cards + new_cards,
        "data_dir": str(data_dir),
        "deck_path": str(deck_path),
    }


def cmd_review(args: argparse.Namespace) -> dict[str, Any]:
    try:
        raw_results = json.loads(args.results)
    except json.JSONDecodeError as exc:
        raise CliError(f"Invalid JSON in --results: {exc}", code="invalid_results_json", exit_code=2) from exc

    if not isinstance(raw_results, dict):
        raise CliError(
            '--results must be a JSON object mapping term -> rating (1-4), e.g. \'{"read the room": 3}\'.',
            code="invalid_results",
            exit_code=2,
        )

    if not raw_results:
        raise CliError("--results cannot be empty.", code="invalid_results", exit_code=2)

    data_dir = resolve_data_dir(getattr(args, "data_dir", None))
    deck_path = data_dir / "deck.json"
    deck, scheduler = load_deck(deck_path, required=True)

    # Validate all entries and ratings strictly before mutating deck state.
    validated: list[tuple[str, str, int]] = []
    seen_keys: set[str] = set()
    not_found: list[str] = []
    invalid_ratings: dict[str, Any] = {}
    duplicate_terms: list[str] = []

    for raw_term, raw_rating in raw_results.items():
        if not isinstance(raw_term, str) or not raw_term.strip():
            raise CliError("All keys in --results must be non-empty term strings.", code="invalid_results", exit_code=2)

        if isinstance(raw_rating, bool) or not isinstance(raw_rating, int) or raw_rating not in (1, 2, 3, 4):
            invalid_ratings[raw_term] = raw_rating
            continue

        key = find_entry_key(deck["cards"], raw_term)
        if key is None:
            not_found.append(raw_term.strip())
            continue

        if key in seen_keys:
            duplicate_terms.append(raw_term.strip())
            continue
        seen_keys.add(key)
        validated.append((key, raw_term.strip(), raw_rating))

    if invalid_ratings:
        raise CliError(
            "Ratings must be integers strictly in 1..4 (1=Again, 2=Hard, 3=Good, 4=Easy).",
            code="invalid_rating",
            extra={"invalid_ratings": invalid_ratings},
            exit_code=2,
        )
    if duplicate_terms:
        raise CliError(
            "Duplicate terms (case-insensitive) in --results.",
            code="duplicate_terms",
            extra={"duplicate_terms": duplicate_terms},
            exit_code=2,
        )
    if not_found:
        raise CliError(
            f"Term(s) not found in deck: {', '.join(not_found)}",
            code="term_not_found",
            extra={"not_found": not_found},
            exit_code=1,
        )

    now = utc_now()
    now_iso = iso_utc(now)
    next_id = allocate_next_card_id(deck)
    reviewed_items: list[dict[str, Any]] = []

    for key, _, rating_int in validated:
        entry = deck["cards"][key]
        previous_status = entry.get("status", "new")
        card_obj = card_from_entry(entry)
        if card_obj is None:
            existing_id = entry.get("card_id")
            if isinstance(existing_id, int) and not isinstance(existing_id, bool) and existing_id > 0:
                card_id = existing_id
            else:
                card_id = next_id
                next_id += 1
            card_obj = Card(card_id=card_id)

        rating_enum = Rating(rating_int)
        updated_card, _ = scheduler.review_card(card_obj, rating_enum, now)

        due_dt = updated_card.due if updated_card.due.tzinfo else updated_card.due.replace(tzinfo=timezone.utc)
        due_dt = due_dt.astimezone(timezone.utc)
        next_due_days = round((due_dt - now).total_seconds() / 86400.0, 2)
        retr = round(float(scheduler.get_card_retrievability(updated_card, now)), 4)

        entry["card_id"] = updated_card.card_id
        entry["card"] = updated_card.to_dict()
        entry["status"] = "active"
        entry["last_reviewed_at"] = now_iso
        entry["review_count"] = int(entry.get("review_count", 0)) + 1

        reviewed_items.append(
            {
                "term": entry["term"],
                "rating": rating_int,
                "rating_name": rating_enum.name,
                "previous_status": previous_status,
                "status": entry["status"],
                "review_count": entry["review_count"],
                "due": iso_utc(due_dt),
                "next_due_days": next_due_days,
                "stability": round(float(updated_card.stability), 4) if updated_card.stability is not None else None,
                "difficulty": round(float(updated_card.difficulty), 4) if updated_card.difficulty is not None else None,
                "retrievability": retr,
            }
        )

    save_deck(deck_path, deck, scheduler)
    return {
        "reviewed_at": now_iso,
        "count": len(reviewed_items),
        "results": reviewed_items,
        "deck_path": str(deck_path),
    }


def cmd_add(args: argparse.Namespace) -> dict[str, Any]:
    term = args.term.strip()
    if not term:
        raise CliError("--term cannot be empty.", code="invalid_arguments", exit_code=2)
    meaning = args.meaning.strip()

    data_dir = resolve_data_dir(getattr(args, "data_dir", None))
    deck_path = data_dir / "deck.json"
    deck, scheduler = load_deck(deck_path, required=False)
    now = utc_now()

    existing_key = find_entry_key(deck["cards"], term)
    if existing_key is not None:
        return {
            "created": False,
            "already_exists": True,
            "entry": build_entry_view(deck["cards"][existing_key], scheduler, now),
            "deck_path": str(deck_path),
        }

    card_id = allocate_next_card_id(deck)
    key = normalize_term(term)
    entry: dict[str, Any] = {
        "term": term,
        "meaning": meaning,
        "category": (args.category or "").strip(),
        "level": args.level or "",
        "source": args.source,
        "status": "new",
        "card_id": card_id,
        "card": None,
        "added_at": iso_utc(now),
        "last_reviewed_at": None,
        "review_count": 0,
    }
    deck["cards"][key] = entry
    save_deck(deck_path, deck, scheduler)

    return {
        "created": True,
        "already_exists": False,
        "entry": build_entry_view(entry, scheduler, now),
        "deck_path": str(deck_path),
    }


def cmd_skip(args: argparse.Namespace) -> dict[str, Any]:
    raw_terms = [part.strip() for part in args.terms.split(",") if part.strip()]
    if not raw_terms:
        raise CliError("--terms must contain at least one non-empty term.", code="invalid_arguments", exit_code=2)

    data_dir = resolve_data_dir(getattr(args, "data_dir", None))
    deck_path = data_dir / "deck.json"
    deck, scheduler = load_deck(deck_path, required=True)

    seen_keys: set[str] = set()
    marked_mastered: list[str] = []
    already_mastered: list[str] = []
    not_found: list[str] = []
    changed = False

    for raw_term in raw_terms:
        norm = normalize_term(raw_term)
        if norm in seen_keys:
            continue
        seen_keys.add(norm)

        key = find_entry_key(deck["cards"], raw_term)
        if key is None:
            not_found.append(raw_term)
            continue

        entry = deck["cards"][key]
        if entry.get("status") == "mastered":
            already_mastered.append(entry["term"])
        else:
            entry["status"] = "mastered"
            marked_mastered.append(entry["term"])
            changed = True

    if changed:
        save_deck(deck_path, deck, scheduler)

    return {
        "marked_mastered": marked_mastered,
        "already_mastered": already_mastered,
        "not_found": not_found,
        "count_marked": len(marked_mastered),
        "deck_path": str(deck_path),
    }


def cmd_stats(args: argparse.Namespace) -> dict[str, Any]:
    data_dir = resolve_data_dir(getattr(args, "data_dir", None))
    deck_path = data_dir / "deck.json"
    deck, scheduler = load_deck(deck_path, required=False)
    now = utc_now()

    counts = {"new": 0, "active": 0, "mastered": 0}
    due_today = 0
    by_source: dict[str, int] = {}
    by_level: dict[str, int] = {}

    for entry in deck["cards"].values():
        if not isinstance(entry, dict):
            continue
        status = str(entry.get("status") or "new")
        if status in counts:
            counts[status] += 1
        else:
            counts[status] = counts.get(status, 0) + 1

        if status == "active":
            card_obj = card_from_entry(entry)
            if card_obj is not None:
                due_dt = card_obj.due if card_obj.due.tzinfo else card_obj.due.replace(tzinfo=timezone.utc)
                if due_dt.astimezone(timezone.utc) <= now:
                    due_today += 1

        source = str(entry.get("source") or "unknown")
        by_source[source] = by_source.get(source, 0) + 1

        level = str(entry.get("level") or "").strip() or "untagged"
        by_level[level] = by_level.get(level, 0) + 1

    total = len(deck["cards"])
    return {
        "total": total,
        "new": counts["new"],
        "active": counts["active"],
        "mastered": counts["mastered"],
        "due_today": due_today,
        "by_source": dict(sorted(by_source.items())),
        "by_level": dict(sorted(by_level.items())),
        "data_dir": str(data_dir),
        "deck_path": str(deck_path),
    }


def cmd_list(args: argparse.Namespace) -> dict[str, Any]:
    if args.limit < 0:
        raise CliError("--limit must be >= 0.", code="invalid_arguments", exit_code=2)

    data_dir = resolve_data_dir(getattr(args, "data_dir", None))
    deck_path = data_dir / "deck.json"
    deck, scheduler = load_deck(deck_path, required=False)
    now = utc_now()

    source_filter = args.source.strip().lower() if args.source else None
    category_filter = args.category.strip().lower() if args.category else None
    level_filter = args.level.strip() if args.level else None
    search_filter = args.search.strip().lower() if args.search else None

    matched: list[dict[str, Any]] = []
    for entry in deck["cards"].values():
        if not isinstance(entry, dict):
            continue
        status = str(entry.get("status") or "new")
        entry_source = str(entry.get("source") or "").lower()
        entry_category = str(entry.get("category") or "")
        entry_level = str(entry.get("level") or "").strip()

        if args.status == "due":
            if status != "active":
                continue
            card_obj = card_from_entry(entry)
            if card_obj is None:
                continue
            due_dt = card_obj.due if card_obj.due.tzinfo else card_obj.due.replace(tzinfo=timezone.utc)
            if due_dt.astimezone(timezone.utc) > now:
                continue
        elif args.status is not None and status != args.status:
            continue

        if source_filter and entry_source != source_filter:
            continue
        if category_filter and category_filter not in entry_category.lower():
            continue
        if level_filter:
            if level_filter.lower() == "untagged":
                if entry_level:
                    continue
            elif entry_level != level_filter:
                continue
        if search_filter:
            haystack = " ".join(
                [
                    str(entry.get("term") or ""),
                    str(entry.get("meaning") or ""),
                    entry_category,
                ]
            ).lower()
            if search_filter not in haystack:
                continue

        matched.append(build_entry_view(entry, scheduler, now))

    if args.status == "due":
        matched.sort(
            key=lambda item: (
                item["retrievability"] if item["retrievability"] is not None else 1.0,
                item["due"] or "",
                item["term"].lower(),
            )
        )
    else:
        matched.sort(key=lambda item: item["term"].lower())

    total_matched = len(matched)
    items = matched[: args.limit]
    return {
        "count": len(items),
        "total_matched": total_matched,
        "items": items,
        "data_dir": str(data_dir),
        "deck_path": str(deck_path),
    }


def build_parser() -> JsonArgumentParser:
    # Shared parent with SUPPRESS default so --data-dir works both BEFORE and AFTER
    # the subcommand without one overwriting the other with None.
    common_parser = argparse.ArgumentParser(add_help=False)
    common_parser.add_argument(
        "--data-dir",
        default=argparse.SUPPRESS,
        help="Override data directory (priority: --data-dir > ENGLISH_FLOW_DATA_DIR > <skill_dir>/data).",
    )

    parser = JsonArgumentParser(
        prog="fsrs_cli.py",
        description="FSRS-6 daily-session vocabulary scheduler for english-flow (outputs JSON).",
        parents=[common_parser],
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    pull_parser = subparsers.add_parser(
        "pull",
        help="Pull due active cards (lowest retrievability first) and new cards within daily budget.",
        parents=[common_parser],
    )
    pull_parser.add_argument("--budget", type=int, default=10, help="Maximum total cards for today (default: 10).")
    pull_parser.add_argument("--max-new", type=int, default=4, help="Maximum new cards for today (default: 4).")
    pull_parser.add_argument(
        "--level",
        choices=VALID_LEVELS,
        default=None,
        help="Target level priority for new cards (defaults to profile.json level if present).",
    )
    pull_parser.set_defaults(func=cmd_pull)

    review_parser = subparsers.add_parser(
        "review",
        help="Batch-submit FSRS ratings (1=Again, 2=Hard, 3=Good, 4=Easy) as JSON.",
        parents=[common_parser],
    )
    review_parser.add_argument(
        "--results",
        required=True,
        help='JSON mapping of term to integer rating 1..4, e.g. \'{"read the room": 3}\'.',
    )
    review_parser.set_defaults(func=cmd_review)

    add_parser = subparsers.add_parser(
        "add",
        help="Add a new chunk/word to the deck (case-insensitive dedup).",
        parents=[common_parser],
    )
    add_parser.add_argument("--term", required=True, help="Expression or chunk to add.")
    add_parser.add_argument("--meaning", required=True, help="Concise meaning / vibe gloss.")
    add_parser.add_argument(
        "--source",
        choices=VALID_SOURCES,
        default="wild",
        help="Source tag (default: wild).",
    )
    add_parser.add_argument("--category", default="", help="Optional category label.")
    add_parser.add_argument("--level", choices=VALID_LEVELS, default=None, help="Optional level tag.")
    add_parser.set_defaults(func=cmd_add)

    skip_parser = subparsers.add_parser(
        "skip",
        help="Mark known terms as mastered (comma-separated).",
        parents=[common_parser],
    )
    skip_parser.add_argument(
        "--terms",
        required=True,
        help='Comma-separated list of terms to mark mastered, e.g. "read the room,play it cool".',
    )
    skip_parser.set_defaults(func=cmd_skip)

    stats_parser = subparsers.add_parser(
        "stats",
        help="Show deck status counts, due backlog, and breakdowns by source and level.",
        parents=[common_parser],
    )
    stats_parser.set_defaults(func=cmd_stats)

    list_parser = subparsers.add_parser(
        "list",
        help="Filter and search entries in the deck.",
        parents=[common_parser],
    )
    list_parser.add_argument("--status", choices=LIST_STATUS_CHOICES, default=None, help="Filter by status (or 'due').")
    list_parser.add_argument("--source", default=None, help="Filter by source (seed, ngsl, coca, wild, csv).")
    list_parser.add_argument("--category", default=None, help="Filter by category substring (case-insensitive).")
    list_parser.add_argument("--level", default=None, help="Filter by level (A2-B1, B1-B2, B2-C1, or untagged).")
    list_parser.add_argument("--search", default=None, help="Search term, meaning, or category (case-insensitive).")
    list_parser.add_argument("--limit", type=int, default=50, help="Maximum entries to return (default: 50).")
    list_parser.set_defaults(func=cmd_list)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    try:
        args = parser.parse_args(argv)
        result = args.func(args)
        emit_json(result, stream=sys.stdout)
        return 0
    except CliError as exc:
        payload: dict[str, Any] = {"error": exc.message, "code": exc.code}
        payload.update(exc.extra)
        emit_json(payload, stream=sys.stderr)
        return exc.exit_code
    except Exception as exc:  # pragma: no cover - safety net for JSON contract
        emit_json({"error": str(exc), "code": "unexpected_error"}, stream=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
