"""Графический метод для двух переменных и построение графиков."""

from fractions import Fraction
from itertools import combinations
from math import isclose

from .simplex import EPS, Infeasible


def minimize_2d(costs, constraints):
    """Найти минимум при неотрицательных ценах и количествах."""
    halfplanes = [*constraints, ((-1, 0), 0), ((0, -1), 0)]
    best = None
    best_cost = None
    c_x, c_y = costs

    # Перебираем пересечения границ и ищем самую дешёвую допустимую точку
    for ((a, b), right), ((d, e), other_right) in combinations(halfplanes, 2):
        divisor = a * e - b * d
        if not divisor:
            continue
        x = Fraction(right * e - b * other_right, divisor)
        y = Fraction(a * other_right - right * d, divisor)
        if any(u * x + v * y > bound for (u, v), bound in halfplanes):
            continue
        cost = c_x * x + c_y * y
        if best_cost is None or cost < best_cost:
            best, best_cost = (x, y), cost

    if best is None:
        raise Infeasible("Ограничения несовместимы.")
    return best


def diagram(problem, result, axes=None):
    from . import linear_model

    costs, constraints, _ = linear_model(problem)
    names = list(result['amounts'])
    if len(names) == 1:
        lower, upper = 0, None
        for (a,), b in constraints:
            if a < 0:
                lower = max(lower, Fraction(b, a))
            elif a > 0:
                bound = Fraction(b, a)
                upper = bound if upper is None else min(upper, bound)
        return {"axes": names, "point": [float(result['amounts'][names[0]])],
                "interval": [float(lower), None if upper is None else float(upper)]}

    if axes is None:
        axes = names if len(names) == 2 else sorted(names, key=lambda n: not result['amounts'][n])[:2]
    if (not isinstance(axes, list) or len(axes) != 2 or axes[0] == axes[1]
            or any(n not in names for n in axes)):
        raise ValueError("Выберите два разных продукта для осей")

    i, j = (names.index(n) for n in axes)
    amounts = list(map(float, result['amounts'].values()))
    # Остальные количества фиксированы. Переносим их вклад в правую часть.
    fixed = [(k, v) for k, v in enumerate(amounts) if k not in (i, j) and v]
    constraints = [((row[i], row[j]), b - sum(row[k]*v for k, v in fixed))
                   for row, b in constraints if row[i] or row[j]]
    costs = (costs[i], costs[j])
    optimum = (amounts[i], amounts[j])
    target = sum(c*v for c, v in zip(costs, optimum))
    extent = []
    for i in range(2):
        intercepts = [b / a[i] for a, b in constraints if b * a[i] > 0]
        largest = max([optimum[i], *intercepts])
        extent.append(largest * Fraction(11, 10) or Fraction(1))

    width, height = extent
    polygon = [(0, 0), (width, 0), (width, height), (0, height)]
    for (a, b), bound in constraints:
        clipped = []
        for i, (x, y) in enumerate(polygon):
            u, v = polygon[i - 1]
            before, after = a*u + b*v - bound, a*x + b*y - bound
            if isclose(a*u + b*v, bound, abs_tol=EPS):
                before = 0
            if isclose(a*x + b*y, bound, abs_tol=EPS):
                after = 0
            if before * after < 0:
                t = before / (before - after)
                clipped.append((u + t*(x-u), v + t*(y-v)))
            if after <= 0:
                clipped.append((x, y))
        polygon = clipped

    vertices = []
    for x, y in polygon:
        if not any(isclose(x, u, abs_tol=EPS) and isclose(y, v, abs_tol=EPS) for u, v in vertices):
            vertices.append((x, y))
    polygon = vertices
    if not polygon:
        raise ValueError("Не удалось построить допустимую область с заданной точностью.")
    area = sum(x * polygon[i - 1][1] - y * polygon[i - 1][0]
               for i, (x, y) in enumerate(polygon))
    # Если область доходит до края окна, сохраняем этот край как границу показа.
    for i, edge in enumerate(extent):
        largest = max(p[i] for p in polygon)
        if largest < edge:
            extent[i] = largest * Fraction(11, 10) or Fraction(1)

    face = [p for p in polygon if isclose(costs[0]*p[0] + costs[1]*p[1], target, abs_tol=EPS)]

    # В каждой вершине должно выполняться c₁·(x−x*) + p·(y−y*) ≥ 0.
    lower, upper = 0, None
    for x, y in polygon:
        dy = y - optimum[1]
        if not isclose(y, optimum[1], abs_tol=EPS):
            threshold = costs[0] * (optimum[0] - x) / dy
            if dy > 0:
                lower = max(lower, threshold)
            elif upper is None or threshold < upper:
                upper = threshold

    def points(vertices):
        return [[float(x), float(y)] for x, y in vertices]

    return {"axes": list(axes), "second_cost_range": [float(lower), None if upper is None else float(upper)],
            "extent": list(map(float, extent)), "region": points(polygon),
            "has_area": abs(area) > EPS * width * height,
            "best": points(face), "point": list(map(float, optimum))}
