"""Small counterfactuals with known answers, independent of the big fixture."""

from collections import Counter
import importlib.util
from itertools import combinations
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest


path = Path(__file__).resolve().parents[1] / "historical.py"
spec = importlib.util.spec_from_file_location("history_under_test", path)
h = importlib.util.module_from_spec(spec)
spec.loader.exec_module(h)


class HistoryTest(unittest.TestCase):
    def test_paths_and_owners(self):
        # Include a cycle, a definition, two items in one file, a type edge,
        # and a theorem with ambiguous ownership. The latter remains traversable.
        lines = [
            f"actual\tr\t{h.LOCAL}\tthmInfo\t3\td\tp\tmulti\tz",
            "actual\td\tD\tdefnInfo\t2\tr\tq",
            "actual\tp\tP\tthmInfo\t0",
            "actual\tq\tP\tthmInfo\t0",
            "actual\tmulti\tM\tthmInfo\t0",
            "actual\tmulti\tN\tthmInfo\t1\tx",
            "actual\tx\tX\tthmInfo\t0",
            "actual\tz\tZ\tthmInfo\t0",
        ]
        graph, ends = h.read_graph(lines, "actual")
        for mode, names, files in [("T", "px", "PX"), ("V", "pqx", "PX"), ("E", "pqxz", "PXZ")]:
            result = h.demands(graph[mode], ends, ["r"])
            self.assertEqual(result["name"]["r"], set(names))
            self.assertEqual(result["file"]["r"], set(files))

    def test_exhaustive_pair_oracle(self):
        a, b = Counter(x=4, y=3, z=4, w=1), Counter(x=2, y=3, z=1, m=1)
        expected = set()
        for u, v in combinations(sorted(a.keys() | b.keys()), 2):
            if (a[u] - a[v]) * (b[u] - b[v]) < 0:
                if a[u] < a[v]:
                    u, v = v, u
                expected.add((u, v, 4 - a[u], 4 - b[u], 4 - a[v], 4 - b[v]))
        self.assertEqual(h.crossings(a, b, 4), sorted(expected))

    def test_reject_corruption(self):
        with TemporaryDirectory() as tmp:
            data = Path(tmp)
            (data / "roots.tsv").write_bytes((h.DATA / "roots.tsv").read_bytes())
            (data / "values_c1.tsv.gz").write_bytes(b"broken")
            with self.assertRaisesRegex(ValueError, "SHA-256 mismatch in values_c1"):
                h.run(data)

    def test_same_totals_wrong_identity(self):
        with TemporaryDirectory() as tmp:
            expected = Path(tmp) / "expected.tsv"
            expected.write_text("root\titem\nR\tx\n", encoding="utf8")
            with self.assertRaisesRegex(ValueError, "result mismatch"):
                h.verify_rows(expected, [dict(root="R", item="y")])

    def test_unresolved_edge(self):
        with self.assertRaisesRegex(ValueError, "unresolved reference"):
            h.read_graph(["actual\tr\tR\tthmInfo\t1\tmissing"], "actual")


if __name__ == "__main__":
    unittest.main()
