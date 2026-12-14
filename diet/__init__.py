from dataclasses import dataclass
from fractions import Fraction

from .simplex import Infeasible, minimize


@dataclass(frozen=True)
class Product:
    name: str
    cost: float  # Коэффициент цели на одну единицу продукта.
    nutrients: dict[str, float]
    minimum: float = 0
    maximum: float | None = None
    min_share: float = 0


@dataclass(frozen=True)
class Limit:
    minimum: float = 0
    maximum: float | None = None


@dataclass(frozen=True)
class Problem:
    products: tuple[Product, ...]
    limits: dict[str, Limit]


@dataclass(frozen=True)
class Result:
    amounts: dict[str, Fraction]
    objective: Fraction
    totals: dict[str, Fraction]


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


def linear_model(problem: Problem):
    products = problem.products
    names = [p.name for p in products]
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

    costs = [number(p.cost) for p in products]
    for i, p in enumerate(products):
        if p.nutrients.keys() != problem.limits.keys():
            raise ValueError(f"Проверьте список веществ для продукта {p.name}")
        unit = [0] * len(products)
        unit[i] = 1
        bounds(unit, p.minimum, p.maximum)
        share = number(p.min_share)
        if share > 1:
            raise ValueError("Доля продукта должна быть в интервале [0, 1]")
        if share:
            constraints.append(([share - u for u in unit], 0))

    composition = {}
    for name, limit in problem.limits.items():
        if not name.strip():
            raise ValueError("Название вещества должно быть непустым")
        row = [number(p.nutrients[name]) for p in products]
        composition[name] = row
        bounds(row, limit.minimum, limit.maximum)

    return costs, constraints, composition


def solve(problem: Problem) -> Result:
    costs, constraints, composition = linear_model(problem)
    names = [product.name for product in problem.products]
    quantities = minimize(costs, constraints)

    def total(row):
        return sum(c * x for c, x in zip(row, quantities))

    return Result(dict(zip(names, quantities)), total(costs),
                  {name: total(row) for name, row in composition.items()})
