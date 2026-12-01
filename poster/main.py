import argparse
import sys
from datetime import datetime

from .config import EAT, ConfigError, load_config
from .content import ContentError, check_days, load_days
from .planner import Entry, build_entries, due_entries, entries_for_date
from .publishers import make_publisher
from .publishers.base import PublishError, PublishResult
from .state import LogBook, State


def _parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="poster", description="Mchapishaji wa Ngosha Multimedia")
    parser.add_argument("mode", nargs="?", choices=("run", "check"), default="run")
    parser.add_argument("--now", help="Muda wa kuiga (ISO 8601, EAT), mfano 2026-12-01T07:35")
    parser.add_argument("--date", help="Chapisha posts zote za tarehe hii (YYYY-MM-DD)")
    parser.add_argument("--force", action="store_true", help="Puuza hali ya kumbukumbu/muda")
    parser.add_argument("--dry-run", dest="dry_run", action="store_true", default=None)
    parser.add_argument("--live", dest="dry_run", action="store_false")
    return parser.parse_args(argv)


def _now(raw: str | None) -> datetime:
    if not raw:
        return datetime.now(EAT)
    parsed = datetime.fromisoformat(raw)
    return parsed.replace(tzinfo=EAT) if parsed.tzinfo is None else parsed.astimezone(EAT)


def _publish_one(entry: Entry, cfg) -> PublishResult:
    try:
        publisher = make_publisher(entry.platform, cfg)
        return publisher.publish(entry)
    except (ConfigError, PublishError) as exc:
        return PublishResult("error", note=str(exc))
    except Exception as exc:  # mtandao/maktaba: usikatishe posts nyingine
        return PublishResult("error", note=f"{type(exc).__name__}: {exc}")


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv or sys.argv[1:])
    cfg = load_config(dry_run=args.dry_run)

    try:
        days = load_days(cfg.content_dir)
    except ContentError as exc:
        print(f"KOSA: {exc}", file=sys.stderr)
        return 1
    if not days:
        print("Hakuna siku za maudhui (content/siku-XX/posts.json).")
        return 1

    if args.mode == "check":
        issues = check_days(days)
        for issue in issues:
            print(f"KOSA: {issue}")
        print(f"Siku {len(days)} zimekaguliwa, matatizo {len(issues)}.")
        return 1 if issues else 0

    now = _now(args.now)
    entries = build_entries(days)
    state = State(cfg.state_file)
    logbook = LogBook(cfg.logs_dir)

    if args.date:
        try:
            day = datetime.strptime(args.date, "%Y-%m-%d").date()
        except ValueError:
            print("KOSA: --date si YYYY-MM-DD", file=sys.stderr)
            return 1
        targets = entries_for_date(entries, day, now, force=args.force)
    elif args.force:
        targets = [e for e in entries if e.scheduled <= now]
    else:
        targets = due_entries(
            entries,
            now,
            state.get,
            dry_run=cfg.dry_run,
            grace_minutes=cfg.grace_minutes,
            max_attempts=cfg.max_attempts,
        )

    if not targets:
        print(f"Hakuna post inayotakiwa sasa ({now.strftime('%Y-%m-%d %H:%M')} EAT).")
        return 0

    counts = {"posted": 0, "dry_run": 0, "error": 0}
    for entry in targets:
        result = _publish_one(entry, cfg)
        record = state.record(
            entry.key, result.status, url=result.url, external_id=result.external_id, note=result.note
        )
        logbook.append(now, entry.key, entry.platform, result.status, result.url, result.note)
        counts[result.status] = counts.get(result.status, 0) + 1
        line = f"{entry.scheduled.strftime('%H:%M')} {entry.key:<40} {result.status:<8}"
        print(line + (f" {result.url}" if result.url else "") + (f" ({result.note})" if result.note else ""))
        if result.status == "error" and record["attempts"] >= cfg.max_attempts:
            print(f"  -> imeacha kujaribu baada ya majaribio {record['attempts']}")

    state.save()
    print(
        f"Jumla: {counts['posted']} posted, {counts['dry_run']} dry-run, {counts['error']} error"
        + (" [DRY-RUN]" if cfg.dry_run else "")
    )
    return 1 if counts["error"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
