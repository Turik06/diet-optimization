import unittest

from diet import Infeasible, solve
from diet.examples import cereals, feed, limit as bounds, product
from diet.geometry import diagram
from diet.simplex import Unbounded, minimize


class DietTests(unittest.TestCase):
    def test_feed(self):
        result = solve(feed())
        self.assertEqual(result['amounts'], {"Сено": 1, "Силос": 2})
        self.assertEqual(result['objective'], 10)
        self.assertEqual(list(result['totals'].values()), [30, 40, 3])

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
            self.assertEqual(graph["point"], [float(result['amounts'][n]) for n in axes])
            self.assertTrue(graph["best"])
            prices = {p['name']: p['cost'] for p in problem['products']}
            for x, y in graph["region"]:
                amounts = dict(result['amounts'])
                amounts.update(zip(axes, (x, y)))
                for p in problem['products']:
                    self.assertGreaterEqual(amounts[p['name']] + 1e-8, sum(amounts.values()) * p['min_share'])
                for n, limit in problem['limits'].items():
                    total = sum(p['nutrients'][n] * amounts[p['name']] for p in problem['products'])
                    self.assertGreaterEqual(total + 1e-8, limit['minimum'])
            for x, y in graph["best"]:
                delta = sum(prices[n]*(v - float(result['amounts'][n])) for n, v in zip(axes, (x,y)))
                self.assertAlmostEqual(delta, 0)

    def test_cereals_segment_fills_the_graph(self):
        problem = cereals()
        graph = diagram(problem, solve(problem), ["P19", "GN"])
        self.assertFalse(graph["has_area"])
        expected = [[92 / 245, 60 / 49], [0.8, 0.8]]
        self.assertEqual(len(graph["region"]), len(expected))
        for (x, y), (expected_x, expected_y) in zip(sorted(graph["region"]), expected):
            self.assertAlmostEqual(x, expected_x)
            self.assertAlmostEqual(y, expected_y)
        self.assertCountEqual(graph["best"], graph["region"])
        self.assertAlmostEqual(graph["second_cost_range"][0], 0)
        self.assertAlmostEqual(graph["second_cost_range"][1], 9)
        self.assertAlmostEqual(graph["extent"][0], 0.88)
        self.assertAlmostEqual(graph["extent"][1], (60 / 49) * 1.1)

    def test_single_product_interval(self):
        for high in (None, 4, 2):
            problem = dict(products=[product("А", 3, {"Б": 5}, maximum=high)], limits={"Б": bounds(10)})
            graph = diagram(problem, solve(problem))
            self.assertEqual(graph["point"], [2])
            self.assertEqual(graph["interval"], [2, high])

    def test_changed_price(self):
        result = solve(feed(5))
        self.assertEqual(result['amounts'], {"Сено": 3, "Силос": 0})
        self.assertEqual(result['objective'], 12)

    def test_cereals(self):
        result = solve(cereals())
        self.assertAlmostEqual(sum(result['amounts'].values()), 2)
        self.assertAlmostEqual(result['objective'], 19.8)
        self.assertTrue(all(x >= 0.2 - 1e-9 for x in result['amounts'].values()))
        self.assertTrue(all(x >= 50 - 1e-9 for x in result['totals'].values()))
        self.assertEqual(solve(cereals(min_share=0))["amounts"]["FB"], 0)
        changed = solve(cereals(mc_sugar=13))
        self.assertAlmostEqual(changed['objective'], 20)
        self.assertAlmostEqual(changed['amounts']["MC"], 0.2)

    def test_infeasible(self):
        with self.assertRaises(Infeasible):
            solve(cereals(min_share=0.3))

    def test_product_bounds(self):
        problem = dict(products=[dict(product("A", 1, {}, maximum=2), minimum=2)], limits={})
        self.assertEqual(solve(problem)["objective"], 2)

    def test_invalid_input(self):
        problem = feed()
        for invalid in (feed(float("nan")), feed(-1), dict(problem, limits={}),
                        dict(problem, products=problem["products"] * 2),
                        dict(products=[product("A", 1, {"B": 0})], limits={"B": bounds(2, 1)})):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                solve(invalid)

    def test_unbounded_linear_program(self):
        with self.assertRaises(Unbounded):
            minimize([-1], [])

    def test_tables_and_chairs(self):
        cost = [-300, -200]
        constraints = [([1, 0], 4), ([0, 1], 4), ([1, 1], 6), ([-1, -1], -3)]
        quantities = minimize(cost, constraints)
        self.assertEqual(quantities.tolist(), [4, 2])
        self.assertEqual(-sum(c * x for c, x in zip(cost, quantities)), 1600)
