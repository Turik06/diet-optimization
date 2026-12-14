import unittest
from dataclasses import replace
from fractions import Fraction

from diet import Infeasible, Limit, Problem, Product, solve
from diet.examples import cereals, feed, store_lunch
from diet.geometry import diagram
from diet.simplex import Unbounded, minimize


class DietTests(unittest.TestCase):
    def test_feed(self):
        result = solve(feed())
        self.assertEqual(result.amounts, {"Сено": 1, "Силос": 2})
        self.assertEqual(result.objective, 10)
        self.assertEqual(list(result.totals.values()), [30, 40, 3])

    def test_feed_optimal_edge(self):
        for price, best in [(3, [[1, 2]]), (4, [[1, 2], [3, 0]]), (5, [[3, 0]])]:
            with self.subTest(price=price):
                problem = feed(price)
                graph = diagram(problem, solve(problem))
                self.assertCountEqual(graph["best"], best)
                self.assertIn(graph["point"], best)

    def test_price_intervals(self):
        for price, interval in [(1, [0, 2]), (3, [2, 4]), (5, [4, None])]:
            problem = feed(price)
            self.assertEqual(diagram(problem, solve(problem))["second_cost_range"], interval)

    def test_slice_keeps_other_products_at_their_optimum(self):
        problem = cereals()
        result = solve(problem)
        for axes in (["MC", "GN"], ["FB", "P19"]):
            graph = diagram(problem, result, axes)
            self.assertEqual(graph["point"], [float(result.amounts[n]) for n in axes])
            self.assertTrue(graph["best"])
            prices = {p.name: p.cost for p in problem.products}
            for x, y in graph["region"]:
                amounts = dict(result.amounts)
                amounts.update(zip(axes, (x, y)))
                for p in problem.products:
                    self.assertGreaterEqual(amounts[p.name] + 1e-8, sum(amounts.values()) * p.min_share)
                for n, limit in problem.limits.items():
                    total = sum(p.nutrients[n] * amounts[p.name] for p in problem.products)
                    self.assertGreaterEqual(total + 1e-8, limit.minimum)
            for x, y in graph["best"]:
                delta = sum(prices[n]*(v - float(result.amounts[n])) for n, v in zip(axes, (x,y)))
                self.assertAlmostEqual(delta, 0)

    def test_single_product_interval(self):
        for high in (None, 4, 2):
            problem = Problem((Product("А", 3, {"Б": 5}, maximum=high),), {"Б": Limit(10)})
            graph = diagram(problem, solve(problem))
            self.assertEqual(graph["point"], [2])
            self.assertEqual(graph["interval"], [2, high])

    def test_changed_price(self):
        result = solve(feed(5))
        self.assertEqual(result.amounts, {"Сено": 3, "Силос": 0})
        self.assertEqual(result.objective, 12)

    def test_cereals(self):
        result = solve(cereals())
        self.assertEqual(sum(result.amounts.values()), 2)
        self.assertEqual(result.objective, Fraction("19.8"))
        self.assertTrue(all(x >= Fraction("0.2") for x in result.amounts.values()))
        self.assertTrue(all(x >= 50 for x in result.totals.values()))
        self.assertEqual(solve(cereals(min_share=0)).amounts["FB"], 0)
        changed = solve(cereals(mc_sugar=13))
        self.assertEqual(changed.objective, 20)
        self.assertEqual(changed.amounts["MC"], Fraction("0.2"))

    def test_infeasible(self):
        with self.assertRaises(Infeasible):
            solve(cereals(min_share=0.3))

    def test_product_bounds(self):
        problem = Problem((Product("A", 1, {}, 2, 2),), {})
        self.assertEqual(solve(problem).objective, 2)

    def test_invalid_input(self):
        problem = feed()
        for invalid in (feed(float("nan")), feed(-1), replace(problem, limits={}),
                        replace(problem, products=problem.products * 2),
                        Problem((Product("A", 1, {"B": 0}),), {"B": Limit(2, 1)})):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                solve(invalid)

    def test_store_lunch(self):
        problem = store_lunch()
        result = solve(problem)
        self.assertEqual(len(result.amounts), 60)
        self.assertAlmostEqual(float(result.objective), 252.37053946, places=5)
        self.assertEqual(sum(x > 0 for x in result.amounts.values()), 3)
        for name, limit in problem.limits.items():
            self.assertGreaterEqual(result.totals[name], limit.minimum)
            if limit.maximum is not None:
                self.assertLessEqual(result.totals[name], limit.maximum)

    def test_unbounded_linear_program(self):
        with self.assertRaises(Unbounded):
            minimize([-1], [])
