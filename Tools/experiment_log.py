"""Append one character experiment to a structured log; do not infer results by memory.

The log is a JSONL file so the same experiment can be replayed and the user's confirmation is
explicit. This is deliberately small: one command per experiment, no editor access.

    py Tools/experiment_log.py add --variant "slot9 V flip" --action "M_LowSet_Armor_vflip on slot 9" \
        --result "white apron moved to front, black collar still thin" --confirmed no
    py Tools/experiment_log.py list --last 5
"""

import argparse
import datetime
import json
import os

LOG = r"C:\Users\tk\Desktop\lingxujie\Docs\experiments.jsonl"


def add(args):
    row = {
        "time": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "area": args.area,
        "variant": args.variant,
        "action": args.action,
        "result": args.result,
        "user_confirmed": args.confirmed,
        "note": args.note,
    }
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    with open(LOG, "a", encoding="utf-8") as handle:
        handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    print("logged:", row["variant"], "confirmed=" + str(row["user_confirmed"]))


def list_rows(args):
    if not os.path.exists(LOG):
        print("no experiments logged")
        return
    rows = [json.loads(line) for line in open(LOG, encoding="utf-8") if line.strip()]
    for row in rows[-args.last:]:
        print("%s | %s | %s | confirmed=%s | %s" % (
            row["time"], row["variant"], row["result"], row["user_confirmed"], row["note"]))


parser = argparse.ArgumentParser()
sub = parser.add_subparsers(dest="command", required=True)
add_parser = sub.add_parser("add")
add_parser.add_argument("--area", default="character")
add_parser.add_argument("--variant", required=True)
add_parser.add_argument("--action", required=True)
add_parser.add_argument("--result", required=True)
add_parser.add_argument("--confirmed", choices=["yes", "no", "unseen"], default="unseen")
add_parser.add_argument("--note", default="")
add_parser.set_defaults(func=add)
list_parser = sub.add_parser("list")
list_parser.add_argument("--last", type=int, default=10)
list_parser.set_defaults(func=list_rows)
args = parser.parse_args()
args.func(args)
