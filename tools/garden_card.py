#!/usr/bin/env python3
"""Print a garden JSON (GET /api/garden) as a YAML block for a dashboard card's `garden:` key.

    python3 tools/garden_card.py garden.json        # or: ... | python3 tools/garden_card.py -
Standard library only. Coordinates stay in millimetres, in the mower's frame (x right, y up, origin where the mower
put it). Flow lists keep each polygon on one line.
"""
import json
import sys

KEYS = ("units", "map_id", "dock", "boundary", "zones", "nogo", "paths")


def flow(v):
    return json.dumps(v, separators=(", ", ": "), ensure_ascii=False)


def card(g):
    if not isinstance(g, dict) or g.get("units") != "mm":
        raise ValueError("not a garden JSON (units must be mm)")
    out = ["garden:"]
    for k in KEYS:
        v = g.get(k)
        if k in ("zones", "nogo", "paths"):
            if not v:
                out.append(f"  {k}: []")
                continue
            out.append(f"  {k}:")
            for item in v:
                first = True
                for ik, iv in item.items():
                    out.append(f"    {'- ' if first else '  '}{ik}: {flow(iv)}")
                    first = False
        else:
            out.append(f"  {k}: {flow(v)}")
    return "\n".join(out) + "\n"


def main(argv):
    if len(argv) != 2:
        sys.exit(__doc__)
    text = sys.stdin.read() if argv[1] == "-" else open(argv[1], encoding="utf-8").read()
    sys.stdout.write(card(json.loads(text)))


if __name__ == "__main__":
    main(sys.argv)
