from fractions import Fraction


class Infeasible(Exception):
    """Совместного решения ограничений нет."""


class Unbounded(Exception):
    """Целевую функцию можно уменьшать неограниченно."""


def minimize(cost, constraints):
    """Минимизировать cost·x при x >= 0. Каждая пара (a, b) задаёт a·x <= b."""
    n = len(cost)
    m = len(constraints)
    artificial = n + m  # Первый столбец искусственных переменных.
    rows = []
    basis = []
    for i, (coefficients, bound) in enumerate(constraints):
        if len(coefficients) != n:
            raise ValueError("Размер строки ограничений отличается от размера цели")
        sign = 1 if bound >= 0 else -1
        row = [Fraction(c) * sign for c in coefficients] + [Fraction(0)] * (2 * m)
        row[n + i] = Fraction(sign)  # Переменная запаса исходного ограничения.
        row[artificial + i] = Fraction(1)
        rows.append(row + [Fraction(bound) * sign])
        basis.append(artificial + i)

    def pivot(i, j):
        divisor = rows[i][j]
        rows[i] = [value / divisor for value in rows[i]]
        for k, row in enumerate(rows):
            if k != i and row[j]:
                factor = row[j]
                rows[k] = [a - factor * b for a, b in zip(row, rows[i])]
        basis[i] = j

    def optimize(prices):
        while True:
            # Правило Бланда разрешает ничьи и исключает зацикливание.
            for j, price in enumerate(prices):
                reduced = price - sum(prices[b] * row[j] for b, row in zip(basis, rows))
                if reduced < 0:
                    break
            else:
                return
            choices = [(row[-1] / row[j], basis[i], i)
                       for i, row in enumerate(rows) if row[j] > 0]
            if not choices:
                raise Unbounded
            pivot(min(choices)[2], j)

    optimize([0] * artificial + [1] * m)
    for i in reversed(range(len(rows))):
        if basis[i] < artificial:
            continue
        if rows[i][-1]:
            raise Infeasible
        entering = next((j for j in range(artificial) if rows[i][j]), None)
        if entering is None:
            del rows[i], basis[i]
        else:
            pivot(i, entering)

    optimize(list(cost) + [0] * m)
    result = [Fraction(0)] * n
    for b, row in zip(basis, rows):
        if b < n:
            result[b] = row[-1]
    return result
