"""Shared SVG wire geometry. Normalize paths to absolute M/L/Q/C/Z commands."""

import math
import re

_NUMBER = re.compile(r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?")


def _arc(start, end, rx, ry, angle, large, sweep):
    """SVG endpoint-to-center conversion, then cubic spans of at most 45 degrees."""
    if start == end:
        return
    rx, ry = abs(rx), abs(ry)
    if not rx or not ry:
        yield "L", [end]
        return
    phi = math.radians(angle % 360)
    c, s = math.cos(phi), math.sin(phi)
    dx, dy = (start[0] - end[0]) / 2, (start[1] - end[1]) / 2
    u, v = (c*dx + s*dy)/rx, (c*dy - s*dx)/ry
    scale = max(1, math.hypot(u, v))
    rx, ry, u, v = rx*scale, ry*scale, u/scale, v/scale
    k = math.sqrt(max(0, 1/(u*u + v*v) - 1)) * (-1 if large == sweep else 1)
    a, b = k*v, -k*u
    cx = start[0] - dx + c*rx*a - s*ry*b
    cy = start[1] - dy + s*rx*a + c*ry*b
    t = math.atan2(v-b, u-a)
    delta = math.atan2(-v-b, -u-a) - t
    delta = delta % math.tau if sweep else -((-delta) % math.tau)
    count = max(1, math.ceil(abs(delta)/(math.pi/4)))
    step = delta/count
    handle = 4/3 * math.tan(step/4)

    def point(theta, offset=0):
        x = rx*(math.cos(theta) - offset*math.sin(theta))
        y = ry*(math.sin(theta) + offset*math.cos(theta))
        return cx + c*x - s*y, cy + s*x + c*y

    for i in range(count):
        yield "C", [point(t, handle), point(t+step, -handle),
                    end if i == count-1 else point(t+step)]
        t += step


def commands(d):
    """Expand implicit lines, relative and smooth commands. Read arc flags one digit at a time."""
    i, op = 0, ""
    current = origin = (0., 0.)
    previous, control = "", None
    result = []

    def skip():
        nonlocal i
        while i < len(d) and d[i] in " \t\r\n,":
            i += 1

    def number(flag=False):
        nonlocal i
        skip()
        if flag and d[i:i+1] in ("0", "1"):
            i += 1
            return int(d[i-1])
        match = _NUMBER.match(d, i)
        if flag or not match or not math.isfinite(float(match[0])):
            raise ValueError(f"Invalid SVG path parameter at {i} for {op}")
        i = match.end()
        return float(match[0])

    def pair():
        x, y = number(), number()
        return (x + current[0], y + current[1]) if op.islower() else (x, y)

    while True:
        skip()
        if i >= len(d):
            return result
        if d[i].isalpha():
            op = d[i]
            i += 1
        code = op.upper()
        if not op or code not in "MLHVQCTSZA" or (not result and code != "M"):
            raise ValueError(f"Expected a valid SVG path command at {i}, got {op!r}")
        if code == "Z":
            result.append(("Z", []))
            current, previous, op = origin, code, ""
            continue
        if code == "A":
            args = number(), number(), number(), number(True), number(True)
            end = pair()
            result.extend(_arc(current, end, *args))
        else:
            x, y = current
            if code == "H":
                end = (number() + (x if op.islower() else 0), y)
            elif code == "V":
                end = (x, number() + (y if op.islower() else 0))
            else:
                end = None
            pts = []
            if code in ("S", "T"):
                reflect = previous in (("C", "S") if code == "S" else ("Q", "T"))
                pts.append((2*x-control[0], 2*y-control[1]) if reflect else current)
            for _ in range({"Q": 1, "C": 2, "S": 1}.get(code, 0)):
                pts.append(pair())
            if pts:
                control = pts[-1]
            if end is None:
                end = pair()
            if code == "M":
                origin = end
                op = "l" if op.islower() else "L"
            normalized = {"H": "L", "V": "L", "T": "Q", "S": "C"}.get(code, code)
            result.append((normalized, pts + [end]))
        current, previous = end, code


def split(points, t):
    """Both halves of a Bézier, including their shared endpoint."""
    left, right = [points[0]], [points[-1]]
    while len(points) > 1:
        points = [(x+t*(u-x), y+t*(v-y)) for (x,y), (u,v) in zip(points, points[1:])]
        left.append(points[0])
        right.append(points[-1])
    return left, right[::-1]


def trim(points, pull, tip=None):
    """Find the last crossing of a tip-centered circle, even on a self-loop."""
    tip = tip or points[-1]

    def search(curve, depth):
        if all(math.dist(p, tip) < pull for p in curve):
            return None
        if depth == 0:
            return 0.
        left, right = split(curve, .5)
        t = search(right, depth-1)
        if t is not None:
            return .5 + .5*t
        t = search(left, depth-1)
        return None if t is None else .5*t

    t = search(points, 24)
    return None if t is None else split(points, t)[0]


def _flatten(points, depth=0):
    chord = math.dist(points[0], points[-1])
    length = sum(math.dist(p, q) for p, q in zip(points, points[1:]))
    if len(points) == 2 or depth >= 12 or (length - chord < .03 and length <= 12):
        if chord > 1e-6:
            yield (*points[0], *points[-1])
        return
    left, right = split(points, .5)
    yield from _flatten(left, depth+1)
    yield from _flatten(right, depth+1)


def parse_path_subpaths(d):
    """Return nonempty subpaths as lists of (x1, y1, x2, y2) segments."""
    paths, segments = [], []
    for op, pts in commands(d):
        if op == "M":
            if segments:
                paths.append(segments)
                segments = []
            current = origin = pts[0]
        else:
            if op == "Z":
                pts = [origin]
            segments.extend(_flatten([current] + pts))
            current = pts[-1]
    if segments:
        paths.append(segments)
    return paths
