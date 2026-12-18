"""Command-line interface for a private Rodoslov workspace."""
import argparse
import json
from pathlib import Path
from engine.voices import welcome, LANGS
from engine.routes import plan, EVENTS
from engine.reading import birth_window
from engine.case import audit, handoff, create, compare


def main():
    cli = argparse.ArgumentParser(description="Родослов · Max @islandbum")
    sub = cli.add_subparsers(dest="cmd", required=True)
    sub.add_parser("start").add_argument("language", nargs="?", default="ru", choices=LANGS)
    strip = sub.add_parser("strips")
    strip.add_argument("image")
    strip.add_argument("directory")
    strip.add_argument("--height", type=int, default=900)
    strip.add_argument("--overlap", type=int, default=180)
    age = sub.add_parser("age")
    age.add_argument("date")
    age.add_argument("count", type=int)
    age.add_argument("--unit", choices=["years", "months"], default="years")
    route = sub.add_parser("plan")
    route.add_argument("place")
    route.add_argument("year", type=int, nargs="?")
    route.add_argument("--event", choices=EVENTS, default="birth")
    route.add_argument("--basis", default="")
    sub.add_parser("new").add_argument("directory")
    diff = sub.add_parser("compare")
    diff.add_argument("before", type=Path)
    diff.add_argument("after", type=Path)
    for cmd in ("audit", "handoff", "publish"):
        p = sub.add_parser(cmd)
        p.add_argument("file", type=Path)
        if cmd == "publish":
            p.add_argument("directory", type=Path)
            p.add_argument("--root", required=True)
            p.add_argument("--lang", choices=LANGS, default="ru")
            p.add_argument("--font", type=Path)
    a = cli.parse_args()
    try:
        if a.cmd == "start":
            print(welcome(a.language))
        elif a.cmd == "strips":
            from engine.strips import strips
            print(json.dumps(strips(a.image, a.directory, a.height, a.overlap), indent=2))
        elif a.cmd == "age":
            print(json.dumps(birth_window(a.date, a.count, a.unit), ensure_ascii=False))
        elif a.cmd == "compare":
            previous, current = [json.loads(p.read_text(encoding="utf8")) for p in (a.before, a.after)]
            print(json.dumps(compare(previous, current), indent=2, ensure_ascii=False))
        elif a.cmd == "new":
            print(create(a.directory))
        elif a.cmd == "plan":
            print(json.dumps(plan(a.place, a.year, a.event, a.basis), indent=2, ensure_ascii=False))
        else:
            data = json.loads(a.file.read_text(encoding="utf8"))
            result = audit(data)
            if a.cmd == "audit" or result["issues"]:
                print(json.dumps(result, indent=2, ensure_ascii=False))
                return int(bool(result["issues"]))
            if a.cmd == "handoff":
                print(handoff(data))
            else:
                from engine.edition import publish
                publish(data, a.file.parent, a.directory, a.root, a.font, a.lang)
                print(a.directory.resolve())
    except (OSError, ValueError, KeyError, TypeError, AttributeError, ImportError) as e:
        cli.error(str(e))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
