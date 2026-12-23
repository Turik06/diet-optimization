import numpy as np

EPS = 1e-9


class Infeasible(ValueError):
    """Совместного решения ограничений нет."""


class Unbounded(ValueError):
    """Целевую функцию можно уменьшать неограниченно."""


def pivot(table, basis, i, j):
    # Пересчитываем таблицу когда одна переменная заменяет другую в базисе

    # Делим всю выбранную строку на её элемент в выбранном столбце
    table[i] /= table[i, j]

    # Запоминаем коэффициенты из выбранного столбца
    factors = table[:, j].copy()

    # Пропускаем выбранную строку при вычитании
    factors[i] = 0

    # Из каждой другой строки вычитаем выбранную строку с нужным коэффициентом
    # Так обнуляем выбранный столбец во всех остальных строках
    table -= factors[:, None] * table[i]

    # Записываем какая переменная теперь стоит в базисе в этой строке
    basis[i] = j


def simplex(table, basis, cost):
    # Делаем симплексные шаги пока можем уменьшить цель
    while True:

        # Считаем оценки чтобы понять какие переменные могут улучшить решение
        reduced = cost - cost[basis] @ table[:, :-1]
        reduced[basis] = 0

        # Отрицательная оценка показывает что переменная подходит для входа в базис
        candidates = np.flatnonzero(reduced < -EPS)

        # Если отрицательных оценок нет то цель уже минимальна
        if not candidates.size:
            return

        # Выбираем разрешающий столбец по правилу Бланда
        j = candidates[0]

        # Выбираем положительные элементы разрешающего столбца
        rows = np.flatnonzero(table[:, j] > EPS)

        if not rows.size:
            raise Unbounded("Целевая функция не ограничена снизу.")

        # Делим правую часть на положительный коэффициент чтобы узнать допустимый шаг
        # Выбираем строку с минимальным отношением
        i = min(rows, key=lambda k: (table[k, -1] / table[k, j], basis[k]))

        # Пересчитываем таблицу и меняем базис
        pivot(table, basis, i, j)


def minimize(cost, constraints):
    # Сначала ищем решение по всем ограничениям потом уменьшаем исходную цель
    cost = np.asarray(cost, dtype=float)

    # Количество исходных переменных и ограничений
    n, m = len(cost), len(constraints)

    # Индекс начала искусственных переменных
    artificial = n + m

    # Рисуем начальную таблицу и заполняем нулями
    table = np.zeros((m, n + 2 * m + 1))

    # Заполняем таблицу коэффициентами ограничений
    for i, (row, bound) in enumerate(constraints):
        if len(row) != n:
            raise ValueError("Размер строки ограничений отличается от размера цели")

        # Если справа отрицательное число то меняем знак всей строки
        sign = 1 if bound >= 0 else -1

        # Заполняем исходные переменные
        table[i, :n] = np.asarray(row, dtype=float) * sign

        # Добавляем дополнительные переменные
        table[i, n + i] = sign

        # Добавляем искусственные переменные
        table[i, artificial + i] = 1

        # Заполняем правую часть ограничений
        table[i, -1] = abs(bound)

    if not np.isfinite(cost).all() or not np.isfinite(table).all():
        raise ValueError("Ожидаются конечные числа")

    # Формируем начальный искусственный базис
    basis = np.arange(artificial, artificial + m)

    # На первой фазе ищем решение которое выполняет все ограничения
    # Минимизируем сумму искусственных переменных
    simplex(table, basis, np.r_[np.zeros(artificial), np.ones(m)])

    # Если сумма искусственных переменных осталась положительной то решения нет
    if table[basis >= artificial, -1].sum() > EPS:
        raise Infeasible("Ограничения несовместимы.")

    # Выводим оставшиеся нулевые искусственные переменные из базиса
    for i in np.flatnonzero(basis >= artificial):
        available = np.setdiff1d(np.arange(artificial), basis)
        candidates = available[np.abs(table[i, available]) > EPS]

        if not candidates.size:
            raise ValueError("Не удалось подобрать базис с заданной точностью.")

        table[i, -1] = 0
        pivot(table, basis, i, candidates[0])

    # Удаляем столбцы искусственных переменных
    table = np.c_[table[:, :artificial], table[:, -1]]

    # На второй фазе ищем самое выгодное из допустимых решений
    # Возвращаем исходную целевую функцию
    simplex(table, basis, np.r_[cost, np.zeros(m)])

    # Создаём массив для ответа
    result = np.zeros(n)

    # Находим исходные переменные в базисе
    original = basis < n

    # Берём их значения из последнего столбца таблицы
    result[basis[original]] = np.maximum(table[original, -1], 0)

    return result