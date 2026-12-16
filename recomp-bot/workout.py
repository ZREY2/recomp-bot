"""/workout flow: pick a session, see last numbers, type sets one line per exercise.

Reply format (one line per exercise, in the order shown):
    44x10,9,8          -> 3 sets at 44 kg: 10, 9, 8 reps
    100lbx8,8          -> lb converted to kg (/2.2)
    44x10 39x8,8       -> mixed weights in one exercise
    -                  -> skipped
"""
import base64
import json
import re
from datetime import date

import db

SESSIONS = {
    "Push": ["Machine chest press", "Machine shoulder press", "Assisted dips", "Chest fly",
             "Lateral raise", "Triceps pushdown"],
    "Pull": ["Assisted pull-up", "Machine row", "Wide-grip lat pulldown", "Rear delt fly", "Concentration curl"],
    "Legs": ["Leg press", "Dumbbell RDL", "Leg extension", "Abs"],
}
ASSISTED = {"Assisted pull-up", "Assisted dips"}  # assistance weight: lower = stronger

GROUP = re.compile(r"(\d+(?:\.\d+)?)\s*(kg|lbs?)?\s*[x×*]\s*(\d+(?:\s*,\s*\d+)*)", re.I)


def fmt_sets(sets):
    """[{kg:44,reps:10},{kg:44,reps:9}] -> '44×10,9'"""
    out, cur_kg, reps = [], None, []
    for s in sets:
        if s["kg"] != cur_kg and reps:
            out.append(f"{cur_kg:g}×{','.join(reps)}")
            reps = []
        cur_kg = s["kg"]
        reps.append(str(s["reps"]))
    if reps:
        out.append(f"{cur_kg:g}×{','.join(reps)}")
    return " ".join(out)


def template(session):
    lines = [f"🏋️ {session} — type one line per exercise, in this order:\n"]
    for i, name in enumerate(SESSIONS[session], 1):
        last = db.last_sets(name)
        last_txt = (f"last {fmt_sets(last['sets'])} ({date.fromisoformat(last['date']):%d %b})"
                    if last else "no history")
        tag = " (assist kg)" if name in ASSISTED else ""
        lines.append(f"{i}. {name}{tag} — {last_txt}")
    lines.append("\nExample:\n44x10,9,8\n23x8,6\n-\n…\n\n'-' = skipped · '100lbx8' works too · "
                 "or just describe it in words.")
    return "\n".join(lines)


def parse_line(line):
    """Return a list of {kg, reps} sets, [] for a skip, or None if the line isn't in the format."""
    line = line.strip()
    if line in ("-", "–", "skip", "x", ""):
        return []
    line = re.sub(r"^\s*\d+[.)]\s+", "", line)  # allow "1. 44x10,9"
    sets, pos = [], 0
    for m in GROUP.finditer(line):
        if line[pos:m.start()].strip(" ;/,"):
            return None
        kg = float(m.group(1))
        if m.group(2) and m.group(2).lower().startswith("lb"):
            kg = round(kg / 2.2, 1)
        sets += [{"kg": kg, "reps": int(r)} for r in m.group(3).replace(" ", "").split(",")]
        pos = m.end()
    if not sets or line[pos:].strip(" ;/,"):
        return None
    return sets


def parse(session, text):
    """Parse the typed reply. Returns exercises list, or None if it should go to the AI instead."""
    names = SESSIONS[session]
    lines = [l for l in text.strip().splitlines() if l.strip()]
    if len(lines) != len(names):
        return None
    exercises = []
    for name, line in zip(names, lines):
        sets = parse_line(line)
        if sets is None:
            return None
        if sets:
            exercises.append({"name": name, "sets": sets})
    return exercises or None


def _score(name, sets):
    if name in ASSISTED:  # lower assistance is better, then more reps
        best = min(s["kg"] for s in sets)
        return (-best, sum(s["reps"] for s in sets if s["kg"] == best))
    top = max(s["kg"] for s in sets)
    # best estimated 1-rep max first, then total reps at the top weight (an extra set or rep counts)
    return (round(max(s["kg"] * (1 + s["reps"] / 30) for s in sets), 1),
            sum(s["reps"] for s in sets if s["kg"] == top))


def compare(exercises, before):
    """Compare with the sets logged before this session. `before` = {name: last or None}."""
    lines = []
    for ex in exercises:
        last = before.get(ex["name"])
        if not last:
            arrow = "🆕"
        else:
            new, old = _score(ex["name"], ex["sets"]), _score(ex["name"], last["sets"])
            arrow = "⬆️" if new > old else ("➖" if new == old else "⬇️")
        prev = f"  (last {fmt_sets(last['sets'])})" if last else ""
        lines.append(f"{arrow} {ex['name']}: {fmt_sets(ex['sets'])}{prev}")
    return "\n".join(lines)


def webapp_url(base, session):
    """Mini App link with this session's exercises and last sets packed into the URL."""
    ex = []
    for name in SESSIONS[session]:
        last = db.last_sets(name)
        ex.append({"n": name, "a": int(name in ASSISTED),
                   "l": [[s["kg"], s["reps"]] for s in last["sets"]] if last else [],
                   "ld": f"{date.fromisoformat(last['date']):%d %b}" if last else ""})
    raw = json.dumps({"s": session, "ex": ex}, separators=(",", ":")).encode()
    d = base64.urlsafe_b64encode(raw).decode().rstrip("=")
    return f"{base}{'&' if '?' in base else '?'}d={d}"


def from_webapp(payload):
    """Turn the Mini App's JSON into (session, exercises) in kg."""
    data = json.loads(payload)
    f = 1 / 2.2 if data.get("u") == "lb" else 1
    exercises = []
    for e in data.get("ex", []):
        sets = [{"kg": round(float(kg) * f, 1), "reps": int(reps)} for kg, reps in e.get("sets", []) if int(reps) > 0]
        if sets:
            exercises.append({"name": str(e["n"])[:60], "sets": sets})
    return str(data.get("s", "Workout"))[:20], exercises
