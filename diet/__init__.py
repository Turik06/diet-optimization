from fractions import Fraction

from .geometry import minimize_2d
from .simplex import Infeasible, minimize


def number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float, Fraction)):
        raise ValueError("Ожидается число")
    try:
        value = Fraction(str(value))
    except ValueError as error:
        raise ValueError("Ожидается конечное число") from error
    if value < 0:
        raise ValueError("Значения должны быть неотрицательными")
    return value


def linear_model(problem):
    # Переводим состав продуктов и нормы в линейные неравенства
    products = problem["products"]
    limits = problem["limits"]
    if any(not isinstance(p, dict) or p.keys() - {"name", "cost", "nutrients", "minimum", "maximum", "min_share"}
           for p in products):
        raise ValueError("Проверьте формат продуктов")
    names = [p["name"] for p in products]
    if not names or len(set(names)) != len(names) or any(not n.strip() for n in names):
        raise ValueError("Нужны продукты с уникальными непустыми названиями")
    constraints = []

    def bounds(row, low, high):
        low = number(low)
        if high is not None:
            high = number(high)
            if high < low:
                raise ValueError("Верхняя граница меньше нижней")
            constraints.append((row, high))
        if low:
            constraints.append(([-c for c in row], -low))

    costs = [number(p["cost"]) for p in products]
    for i, p in enumerate(products):
        if p["nutrients"].keys() != limits.keys():
            raise ValueError(f"Проверьте список веществ для продукта {names[i]}")
        unit = [0] * len(products)
        unit[i] = 1
        bounds(unit, p.get("minimum", 0), p.get("maximum"))
        share = number(p.get("min_share", 0))
        if share > 1:
            raise ValueError("Доля продукта должна быть в интервале [0, 1]")
        if share:
            constraints.append(([share - u for u in unit], 0))

    composition = {}
    for name, limit in limits.items():
        if not isinstance(limit, dict) or limit.keys() - {"minimum", "maximum"}:
            raise ValueError("Проверьте формат норм веществ")
        if not name.strip():
            raise ValueError("Название вещества должно быть непустым")
        row = [number(p["nutrients"][name]) for p in products]
        composition[name] = row
        bounds(row, limit.get("minimum", 0), limit.get("maximum"))

    return costs, constraints, composition


def solve(problem):
    # Для двух продуктов используем графический метод а для остальных симплекс
    costs, constraints, composition = linear_model(problem)
    names = [product["name"] for product in problem["products"]]
    if len(names) == 2:
        quantities = list(map(float, minimize_2d(costs, constraints)))
    else:
        quantities = minimize(costs, constraints).tolist()

    def total(row):
        return sum(c * x for c, x in zip(row, quantities))

    return {
        "amounts": dict(zip(names, quantities)),
        "objective": total(costs),
        "totals": {name: total(row) for name, row in composition.items()},
    }
