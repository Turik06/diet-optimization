import csv
from pathlib import Path

from . import Limit, Product, Problem


def feed(silage_price=3):
    limits = {"Белок, г": Limit(30), "Кальций, г": Limit(40), "Витамины, мг": Limit(0, 10)}
    return Problem((
        Product("Сено", 4, dict(zip(limits, (10, 20, 1)))),
        Product("Силос", silage_price, dict(zip(limits, (10, 10, 1)))),
    ), limits)


def cereals(min_share=0.1, mc_sugar=12):
    limits = {name: Limit(50) for name in ("A", "C", "D", "B6", "Железо")}
    data = [
        ("MC", mc_sugar, (30, 25, 25, 25, 45)),
        ("GN", 9, (30, 2, 25, 25, 45)),
        ("P19", 9, (20, 100, 25, 100, 100)),
        ("FB", 15, (20, 25, 25, 25, 25)),
    ]
    return Problem(tuple(Product(name, sugar, dict(zip(limits, values)), min_share=min_share)
                         for name, sugar, values in data), limits)


def protein(max_eggs=None):
    return Problem((
        Product("Яйца, шт.", 9, {"Белок, г": 6}, maximum=max_eggs),
        Product("Мясо, г", 0.4, {"Белок, г": 0.2}),
    ), {"Белок, г": Limit(60)})


def store_lunch():
    """КБЖУ даны на 100 г, цена на 100 г вычисляется из стоимости упаковки."""
    nutrients = ("Энергия, ккал", "Белок, г", "Жиры, г", "Углеводы, г")
    limits = dict(zip(nutrients, (Limit(500, 650), Limit(30), Limit(10, 25), Limit(50, 85))))
    products = []
    with Path(__file__).with_name("data").joinpath("store.csv").open(encoding="utf-8") as file:
        for row in csv.DictReader(file):
            cost = round(100 * float(row["price_rub"]) / float(row["weight_g"]), 6)
            nutrients_per_unit = [float(row[k]) for k in ("kcal", "protein", "fat", "carbs")]
            products.append(Product(row["name"] + ", 100 г", cost, dict(zip(nutrients, nutrients_per_unit))))
    return Problem(tuple(products), limits)
