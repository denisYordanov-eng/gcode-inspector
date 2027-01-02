import math
import re

from django.db import transaction

from gcode_analyzer.models import AnalysisResult, Program

WORD = re.compile(r"([A-Z])\s*(-?\d+\.?\d*|-?\.\d+)")
COMMAND_LETTERS = ("G", "M", "T")
AXIS_LETTERS = ("X", "Y", "Z")


def _clean(line: str):
    """
    Normalize and clean a line of text.
    """

    line = re.sub(r"\([^)]*\)", "", line)
    return line.split(";")[0].strip().upper()


def _arc(start, end, offset, clockwise):
    cx, cy = start[0] + offset[0], start[1] + offset[1]
    radius = math.hypot(start[0] - cx, start[1] - cy)
    a0 = math.atan2(start[1] - cy, start[0] - cx)
    a1 = math.atan2(end[1] - cy, end[0] - cx)
    sweep = (a0 - a1) if clockwise else (a1 - a0)
    if sweep <= 0:
        sweep += 2 * math.pi
    return (cx, cy), radius, a0, sweep


def _arc_extreme(center, radius, a0, sweep, clockwise):
    """
    Points of the arc in 0, 90, 180, 270 if they are in the arc
    """

    points = []
    for k in range(4):
        angle = k * math.pi / 2
        d = (a0 - angle) % (2 * math.pi) if clockwise else (angle - a0) % (2 * math.pi)
        if d < sweep:
            points.append((center[0] + radius * math.cos(angle),
                           center[1] + radius * math.sin(angle)))


def analyze(text: str):
    pos = {"X": 0.0, "Y": 0.0, "Z": 0.0}
    motion = None
    commands = {}
    lo, hi = {}, {}
    length = 0.0

    lines = text.splitlines()
    for raw in lines:
        line = _clean(raw)
        if not line:
            continue

        target = dict(pos)
        has_axis = False

        offsets = {}
        for letter, number in WORD.findall(line):
            number = float(number)
            if letter in COMMAND_LETTERS:
                code = f"{letter}{int(number)}"
                commands[code] = commands.get(code, 0) + 1
                if letter == "G" and int(number) in (0, 1, 2, 3):
                    motion = int(number)
            elif letter in AXIS_LETTERS:
                target[letter] = number
                has_axis = True
            elif letter in ("I", "J", "K", "R"):
                offsets[letter] = number
        is_arc = motion in (2,3) and ("I" in offsets or "J" in offsets)

        if has_axis or is_arc:
            if motion in (0, 1):
                length += math.dist(pos.values(), target.values())
            elif is_arc:
                start = (pos["X"],pos["Y"])
                end = (target["X"],target["Y"])
                offset = (offsets.get("I",0.0),offsets.get("J",0.0))
                _, radius,_, sweep= _arc(start,end,offset,clockwise=(motion == 2))
                dz = target["Z"] - pos["Z"]
                length += math.hypot(radius * sweep, dz)
            if motion in (0,1) or is_arc:
                for axis, v in target.items():
                    lo[axis]= min(lo.get(axis, v),v)
                    hi[axis]= max(hi.get(axis, v),v)
            pos=target

    stock_size = {a.lower(): (lo[a], hi[a]) for a in AXIS_LETTERS if a in lo}

    return {
        "lines": len(lines),
        "commands": commands,
        "stock_size": stock_size,
        "path_length": round(length, 3),
    }


def analyze_program(program: Program) -> None:
    """
    Analyze the given program
    """

    text = program.file.read().decode("utf-8", errors="replace")
    data = analyze(text)

    with transaction.atomic():
        AnalysisResult.objects.update_or_create(
            program=program,
            defaults={
                "lines_count": data["lines"],
                "commands": data["commands"],
                "stock_size": data["stock_size"],
                "path_length": data["path_length"],
            },
        )


def check_limits(stock_size: dict, limits: dict) -> list[str]:
    """
    Check the stock size and limits. If stock size is bigger than the machine size it
    returns a warning.
    """

    warnings = []
    for axis, limit in limits.items():
        if axis not in stock_size:
            continue
        lo, hi = stock_size[axis]
        span = hi - lo
        if span > limit:
            warnings.append(
                f"{axis.upper()} span {span:g} exceeds machine travel {limit:g}"
            )

    return warnings


def machine_limits(machine) -> dict[str, float]:
    """
    Returns the machine size and limits.
    """

    return {
        "x": float(machine.x_axis),
        "y": float(machine.y_axis),
        "z": float(machine.z_axis),
    }
