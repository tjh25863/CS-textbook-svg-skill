"""Optional coordinate helpers. All distances use the drawing's own units."""

import heapq
import math


def distribute(start, end, sizes):
    """Leading positions of unequal items with equal free space between them."""
    sizes = list(sizes)
    if any(size < 0 for size in sizes) or sum(sizes) > end-start:
        raise ValueError("Items must have nonnegative sizes and fit the interval")
    if len(sizes) == 1:
        return [(start+end-sizes[0])/2]
    gap = (end-start-sum(sizes))/(len(sizes)-1)
    positions = []
    for size in sizes:
        positions.append(start)
        start += size + gap
    return positions


def anchors(x, y, w, h, vertices=None, ports=None, rx=0, *, include_box=False):
    """Intersect side-normal rays with the nearest edge seen from outside."""
    if vertices:
        xs, ys = zip(*vertices)
        x, y = min(xs), min(ys)
        w, h = max(xs)-x, max(ys)-y

    def port(side, fraction):
        if side not in ("left", "right", "top", "bottom") or not 0 <= fraction <= 1:
            raise ValueError("Ports need a side and a fraction from 0 to 1")
        vertical = side in ("top", "bottom")
        low, span, origin, size = (x,w,y,h) if vertical else (y,h,x,w)
        pos = low + fraction*span
        if vertices:
            pts = vertices if vertical else [(v,u) for u,v in vertices]
            hits = []
            for i, (a,b) in enumerate(pts):
                c,d = pts[i-1]
                if min(a,c)-1e-9 <= pos <= max(a,c)+1e-9:
                    if a == c:
                        hits.extend((b,d))
                    else:
                        hits.append(b+(pos-a)*(d-b)/(c-a))
            edge = min(hits) if side in ("left","top") else max(hits)
        else:
            # SVG clamps the two corner radii independently on non-square blocks.
            radius = min(rx or 0, span/2)
            delta = max(0, radius - min(fraction, 1-fraction)*span)
            inset = min(rx, size/2)*(1-math.sqrt(max(0, 1-(delta/radius)**2))) if delta else 0
            edge = origin+inset if side in ("left","top") else origin+size-inset
        return (pos,edge) if vertical else (edge,pos)

    result = {side: port(side,.5) for side in ("left","right","top","bottom")}
    if include_box:
        result.update(x=x, y=y, w=w, h=h)
    for name, spec in (ports or {}).items():
        if name in result:
            raise ValueError(f"Reserved anchor name {name!r}")
        result[name] = port(*spec)
    return result


def label_position(points, width, height, obstacles=(), gap=4, *, above_only=False):
    """Center a label beside a straight orthogonal run, sliding past occupied intervals."""
    if min(width, height) <= 0 or gap < 0:
        raise ValueError("Use positive label dimensions and a nonnegative gap")
    points = list(points)
    boxes = list(obstacles)
    runs = [(min(x,u), min(y,v), abs(u-x), abs(v-y))
            for (x,y), (u,v) in zip(points, points[1:])]
    candidates = []
    for i, ((x, y), (u, v)) in enumerate(zip(points, points[1:])):
        if x == u and y == v:
            continue
        vertical = x == u
        if not vertical and y != v:
            raise ValueError("Label positioning needs orthogonal segments")
        if vertical and above_only:
            continue
        if vertical:
            x, y, u = y, x, v
        half, depth = (height/2, width/2) if vertical else (width/2, height/2)
        lo, hi = min(x,u)+gap+half, max(x,u)-gap-half
        if hi < lo:
            continue
        center = (x+u)/2
        for sign in ([-1] if above_only else [-1, 1]):
            cross = y + sign*(depth+gap)
            blocked = []
            for a,b,w,h in boxes + runs[:i] + runs[i+1:]:
                if vertical:
                    a,b,w,h = b,a,h,w
                if b-gap-depth < cross < b+h+gap+depth:
                    blocked.append((a-gap-half, a+w+gap+half))
            # The nearest feasible center is either the midpoint or a boundary.
            for pos in [center, lo, hi] + [p for pair in blocked for p in pair]:
                if lo <= pos <= hi and not any(l < pos < r for l,r in blocked):
                    point = (cross,pos) if vertical else (pos,cross)
                    candidates.append(((vertical, abs(pos-center), -abs(x-u), i, sign), point))
    if not candidates:
        raise ValueError("No room for label along this route. Widen the lane or place it manually.")
    return min(candidates)[1]


def route_ortho(start, end, obstacles=(), gap=8):
    """Try simple routes first, then search lanes along padded obstacle edges."""
    if gap < 0 or tuple(start) == tuple(end):
        raise ValueError("Use distinct endpoints and a nonnegative clearance")
    x,y = start
    u,v = end
    boxes = [(a-gap,b-gap,a+w+gap,b+h+gap) for a,b,w,h in obstacles]

    def clear(p, q):
        for left, top, right, bottom in boxes:
            if (max(p[0],q[0]) > left and min(p[0],q[0]) < right and
                    max(p[1],q[1]) > top and min(p[1],q[1]) < bottom):
                return False
        return True

    def candidates():
        if x == u or y == v:
            yield []
        else:
            yield [(u,y)]
            yield [(x,v)]
        if y != v:
            for lane in [(x+u)/2] + [a for box in boxes for a in box[::2]]:
                if lane not in (x,u):
                    yield [(lane,y),(lane,v)]
        if x != u:
            for lane in [(y+v)/2] + [a for box in boxes for a in box[1::2]]:
                if lane not in (y,v):
                    yield [(x,lane),(u,lane)]

    def score(path):
        return (sum(math.dist(a,b) for a,b in zip(path,path[1:])), len(path),
                -math.dist(path[-2],path[-1]))

    routes = ([start, *bends, end] for bends in candidates())
    best = min((p for p in routes if all(clear(a,b) for a,b in zip(p,p[1:]))),
               key=score, default=None)
    if best:
        return best
    if not clear(start, start) or not clear(end, end):
        raise ValueError("An endpoint lies inside an obstacle or its clearance.")

    # A staggered corridor may need more than two turns. Search only coordinates
    # where a turn can change visibility. State includes the incoming axis.
    xs = sorted({x, u, *(a for box in boxes for a in box[::2])})
    ys = sorted({y, v, *(b for box in boxes for b in box[1::2])})
    origin = (xs.index(x), ys.index(y), -1)
    queue = [(0, 0, origin)]
    cost = {origin: (0, 0)}
    parent = {origin: None}
    while queue:
        turns, distance, state = heapq.heappop(queue)
        if cost[state] != (turns, distance):
            continue
        i, j, axis = state
        point = (xs[i], ys[j])
        if point == tuple(end):
            result = [end]
            while parent[state] != origin:
                prev = parent[state]
                if prev[2] != state[2]:
                    result.append((xs[prev[0]], ys[prev[1]]))
                state = prev
            return [start, *reversed(result)]
        for a, b, direction in ((i-1,j,0), (i+1,j,0), (i,j-1,1), (i,j+1,1)):
            if not (0 <= a < len(xs) and 0 <= b < len(ys)):
                continue
            neighbor = (a, b, direction)
            other = (xs[a], ys[b])
            new_cost = (turns + (axis not in (-1, direction)), distance + math.dist(point, other))
            if (neighbor not in cost or new_cost < cost[neighbor]) and clear(point, other):
                parent[neighbor] = state
                cost[neighbor] = new_cost
                heapq.heappush(queue, (*new_cost, neighbor))
    raise ValueError("No clear route. Check endpoints and obstacle clearance.")
