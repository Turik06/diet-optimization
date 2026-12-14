import argparse

from . import Infeasible, solve
from .examples import cereals, feed, protein


def main():
    parser = argparse.ArgumentParser(description="Расчёт рациона")
    cases = parser.add_subparsers(dest="case", required=True)
    farm = cases.add_parser("feed", help="Рацион на ферме")
    farm.add_argument("--silage-price", type=float, default=3, help="Цена силоса, ₽/кг")
    breakfast = cases.add_parser("cereals", help="Смесь хлопьев")
    breakfast.add_argument("--min-share", type=float, default=0.1, help="Минимальная доля каждого вида")
    breakfast.add_argument("--mc-sugar", type=float, default=12, help="Сахар в порции MC, г")
    meal = cases.add_parser("protein", help="Мясо и яйца")
    meal.add_argument("--max-eggs", type=int, help="Максимум яиц, шт.")
    args = parser.parse_args()
    if args.case == "feed":
        problem = feed(args.silage_price)
        unit, objective = "кг", "Стоимость, ₽"
    elif args.case == "protein":
        problem = protein(args.max_eggs)
        unit, objective = "", "Стоимость, ₽"
    else:
        problem = cereals(args.min_share, args.mc_sugar)
        unit, objective = "унц.", "Сахар, г"
    try:
        result = solve(problem)
    except ValueError as error:
        parser.error(str(error))
    except Infeasible:
        parser.exit(1, "При заданных ограничениях допустимого рациона нет.\n")
    for name, amount in result.amounts.items():
        print(f"{name}: {float(amount):.6g} {unit}".rstrip())
    print(f"{objective}: {float(result.objective):.6g}")
    if args.case == "cereals":
        print(f"Молоко, стаканов: {float(sum(result.amounts.values()) / 2):.6g}")
    for name, amount in result.totals.items():
        limit = problem.limits[name]
        maximum = "∞" if limit.maximum is None else limit.maximum
        print(f"{name}: {float(amount):.6g} (границы {limit.minimum} … {maximum})")


if __name__ == "__main__":
    main()
