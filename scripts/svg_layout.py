"""Optional coordinate helpers. All distances use the drawing's own units."""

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


def route_ortho(start, end, obstacles=(), gap=8):
    """Find a short axis-aligned route with up to two bends past intermediate boxes."""
    if gap < 0 or start == end:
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
    if not best:
        raise ValueError("No clear route with at most two bends. Supply manual waypoints.")
    return best
