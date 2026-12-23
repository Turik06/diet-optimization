def product(name, cost, nutrients, maximum=None, min_share=0):
    return dict(name=name, cost=cost, nutrients=nutrients, minimum=0, maximum=maximum, min_share=min_share)


def limit(minimum, maximum=None):
    return dict(minimum=minimum, maximum=maximum)


def feed(silage_price=3):
    limits = {"Белок, г": limit(30), "Кальций, г": limit(40), "Витамины, мг": limit(0, 10)}
    return dict(products=[
        product("Сено", 4, dict(zip(limits, (10, 20, 1)))),
        product("Силос", silage_price, dict(zip(limits, (10, 10, 1)))),
    ], limits=limits)


def cereals(min_share=0.1, mc_sugar=12):
    # Собираем пример где нужно найти смесь с наименьшим количеством сахара
    limits = {name: limit(50) for name in ("A", "C", "D", "B6", "Железо")}
    data = [
        ("MC", mc_sugar, (30, 25, 25, 25, 45)),
        ("GN", 9, (30, 2, 25, 25, 45)),
        ("P19", 9, (20, 100, 25, 100, 100)),
        ("FB", 15, (20, 25, 25, 25, 25)),
    ]
    products = [product(name, sugar, dict(zip(limits, values)), min_share=min_share)
                for name, sugar, values in data]
    return dict(products=products, limits=limits)
