import unittest
from unittest.mock import patch

from scripts.paths import search


def edge(a, b, kind="direct", **kw):
    return dict(a=a, b=b, kind=kind, ref=a + b, **kw)


def query(*edges, **kw):
    return search(dict(start="me", target="t", edges=list(edges), **kw))


class Routes(unittest.TestCase):
    def test_rank_and_provenance(self):
        result = query(
            edge("me", "t", "project"),
            edge("a", "me"),
            edge("a", "b"),
            edge("b", "t"),
            edge("a", "t", "reported"),
        )
        first, second, third = result["routes"]
        self.assertEqual(first["path"], ["me", "a", "b", "t"])
        self.assertTrue(first["confirmed"])
        self.assertEqual(first["evidence"][0]["ref"], "ame")
        self.assertEqual(second["path"], ["me", "a", "t"])
        self.assertFalse(second["confirmed"])
        self.assertFalse(third["confirmed"])

    def test_common_group_and_reverse_referral(self):
        self.assertEqual(query(edge("me", "t", "lead"))["routes"], [])
        self.assertEqual(query(edge("t", "me", one_way=True))["routes"], [])

    def test_cycle_and_depth(self):
        edges = [edge("me", "a"), edge("a", "b"), edge("b", "me"), edge("a", "t")]
        self.assertEqual(len(query(*edges)["routes"]), 2)
        self.assertEqual(query(*edges, max_hops=1)["routes"], [])

    def test_bounds(self):
        with patch("scripts.paths.BUDGET", 1):
            self.assertTrue(query(edge("me", "a"), edge("a", "t"))["truncated"])
        self.assertTrue(query(edge("me", "t"), edge("me", "x"), limit=1)["truncated"])

    def test_reject_unreliable_input(self):
        for bad in [
            edge("me", "t", "unknown"),
            edge("me", "me"),
            edge("me", "t", one_way="false"),
            dict(a="me", b="t", kind="direct"),
        ]:
            with self.assertRaises(ValueError):
                query(bad)
        with self.assertRaises(ValueError):
            query(edge("me", "a"), edge("a", "me"))
