"""Сечение допустимой области прямоугольным окном графика."""

from fractions import Fraction

from . import linear_model


def diagram(problem, result, axes=None):
    costs, constraints, _ = linear_model(problem)
    names = list(result.amounts)
    if len(names) == 1:
        lower, upper = 0, None
        for (a,), b in constraints:
            if a < 0:
                lower = max(lower, Fraction(b, a))
            elif a > 0:
                bound = Fraction(b, a)
                upper = bound if upper is None else min(upper, bound)
        return {"axes": names, "point": [float(result.amounts[names[0]])],
                "interval": [float(lower), None if upper is None else float(upper)]}

    if axes is None:
        axes = names if len(names) == 2 else sorted(names, key=lambda n: not result.amounts[n])[:2]
    if (not isinstance(axes, list) or len(axes) != 2 or axes[0] == axes[1]
            or any(n not in names for n in axes)):
        raise ValueError("Выберите два разных продукта для осей")

    i, j = (names.index(n) for n in axes)
    amounts = list(result.amounts.values())
    # Остальные количества фиксированы. Переносим их вклад в правую часть.
    fixed = [(k, v) for k, v in enumerate(amounts) if k not in (i, j) and v]
    constraints = [((row[i], row[j]), b - sum(row[k]*v for k, v in fixed))
                   for row, b in constraints if row[i] or row[j]]
    costs = (costs[i], costs[j])
    optimum = (amounts[i], amounts[j])
    target = sum(c*v for c, v in zip(costs, optimum))
    extent = []
    for i in range(2):
        intercepts = [Fraction(b, a[i]) for a, b in constraints if b * a[i] > 0]
        largest = max([optimum[i], *intercepts])
        extent.append(largest * Fraction(11, 10) or Fraction(1))

    width, height = extent
    polygon = [(0, 0), (width, 0), (width, height), (0, height)]
    for (a, b), bound in constraints:
        clipped = []
        for i, (x, y) in enumerate(polygon):
            u, v = polygon[i - 1]
            before, after = a*u + b*v - bound, a*x + b*y - bound
            if before * after < 0:
                t = Fraction(before, before - after)
                clipped.append((u + t*(x-u), v + t*(y-v)))
            if after <= 0:
                clipped.append((x, y))
        polygon = clipped

    face = [p for p in polygon if costs[0]*p[0] + costs[1]*p[1] == target]

    # В каждой вершине должно выполняться c₁·(x−x*) + p·(y−y*) ≥ 0.
    lower, upper = 0, None
    for x, y in polygon:
        dy = y - optimum[1]
        if dy:
            threshold = costs[0] * (optimum[0] - x) / dy
            if dy > 0:
                lower = max(lower, threshold)
            elif upper is None or threshold < upper:
                upper = threshold

    def points(vertices):
        return [[float(x), float(y)] for x, y in vertices]

    return {"axes": list(axes), "second_cost_range": [float(lower), None if upper is None else float(upper)],
            "extent": list(map(float, extent)), "region": points(polygon),
            "best": points(face), "point": list(map(float, optimum))}
