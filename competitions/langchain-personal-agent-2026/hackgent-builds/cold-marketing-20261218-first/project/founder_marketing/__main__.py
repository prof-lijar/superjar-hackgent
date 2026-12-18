import argparse
import json
from pathlib import Path
from . import Desk, Event, replace


def replay(inspect=None):
    desk = Desk(inspect=inspect)
    campus = Event("campus", 1)
    first = desk.notice("A", campus, 1)
    desk.notice("B", campus, 1)
    desk.notice("C", Event("synthetic-private", 2, public=False), 2)
    desk.notice("D", Event("lesson", 2, verified=False), 2)
    desk.notice("E", Event("lesson", 2), 2)
    desk.profile = "teacher"
    desk.refresh()
    desk.approve("A", first["id"], ".")
    desk.notice("A", campus, 3)
    desk.notice("E", Event("lesson", 2), 3)
    desk.notice("A", replace(campus, public=False), 4)
    desk.notice("F", campus, 10)
    return desk


def main():
    parser = argparse.ArgumentParser(description="JarSignal | LinkedIn")
    parser.add_argument("command", choices=["demo", "deep", "review"])
    parser.add_argument("--profile", choices=["teacher", "edge"], default="edge")
    args = parser.parse_args()
    if args.command == "review":
        desk = Desk(args.profile)
        for story in ("campus", "lesson"):
            row = desk.notice(story, Event(story, 1), 1)
            if row["action"] == "draft":
                print(row["copy"])
                if input("Type APPROVE for local copy or Enter to skip > ") == "APPROVE":
                    try:
                        print(desk.approve(story, row["id"], "."))
                    except FileExistsError:
                        print("Local copy already exists")
        return
    inspect = None
    if args.command == "deep":
        from .graph import inspect
    desk = replay(inspect)
    Path("evidence").mkdir(exist_ok=True)
    with Path(f"evidence/{args.command}.jsonl").open("w") as output:
        for row in desk.trace:
            print(json.dumps(row, ensure_ascii=False), file=output)
            print(row["day"], row["event"], row["action"], row["reason"])
            if "copy" in row:
                print(row["copy"], "\n")


if __name__ == "__main__":
    main()
