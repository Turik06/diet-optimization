"""Независимая проверка примера магазина. Запуск из project: python3 -m tests.verify_store"""

import csv
from pathlib import Path

from scipy.optimize import linprog

from diet import solve
from diet.examples import store_lunch


def main():
    path = Path(__file__).resolve().parents[1] / "diet" / "data" / "store.csv"
    with path.open(encoding="utf-8") as file:
        rows = list(csv.DictReader(file))

    # Переменные HiGHS — доли упаковок. Основная программа считает в порциях по 100 г.
    constraints, bounds = [], []
    for field, low, high in (("kcal", 500, 650), ("protein", 30, None),
                             ("fat", 10, 25), ("carbs", 50, 85)):
        amounts = [float(r[field]) * float(r["weight_g"]) / 100 for r in rows]
        constraints.append([-x for x in amounts])
        bounds.append(-low)
        if high is not None:
            constraints.append(amounts)
            bounds.append(high)

    reference = linprog([float(r["price_rub"]) for r in rows], A_ub=constraints,
                        b_ub=bounds, method="highs")
    if not reference.success:
        raise RuntimeError(reference.message)
    result = solve(store_lunch())
    assert abs(float(result.objective) - reference.fun) < 0.00001
    for r, packs in zip(rows, reference.x):
        grams = result.amounts[r["name"] + ", 100 г"] * 100
        assert abs(float(grams) - packs * float(r["weight_g"])) < 0.001
    print(f"Симплекс: {float(result.objective):.8f} ₽. HiGHS: {reference.fun:.8f} ₽.")


if __name__ == "__main__":
    main()
