from pathlib import Path
import tempfile
import unittest
from dispatch import HEADER, check, run


class TestDispatch(unittest.TestCase):
    def test_examples(self):
        rows = run(Path(__file__).parent / "fixtures" / "dispatch.csv")
        self.assertEqual([r["result"] for r in rows],
                         ["pass", "fail", "fail", "review", "fail", "fail", "pass", "pass"])
        self.assertEqual(rows[1]["reasons"], ["delivery"])
        self.assertEqual(rows[5]["reasons"], ["ticket", "delivery"])

    def test_delayed(self):
        for tickets, delivered, expected in [
            ("T-8", "D-1", "review"), ("T-8", "D-1|D-2", "fail"),
            ("", "", "review"), ("T-2|T-3", "", "fail")
        ]:
            row = dict(zip(HEADER, ["a", tickets, delivered, "no"]))
            self.assertEqual(check(row)["result"], expected)

    def test_missing(self):
        self.assertEqual(check(dict(zip(HEADER, ["x", "", "", "yes"])))["reasons"],
                         ["missing_ticket", "missing_delivery"])

    def test_input_validation(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "log.csv"
            for data in ["", "a,T,N", "a,T,N,no,1", "a,T|,N,yes", "a,T,N,0",
                         "a,T,N,yes\na,V,L,no", ",T,N,no"]:
                path.write_text(",".join(HEADER) + "\n" + data, encoding="utf-8-sig")
                with self.assertRaises(ValueError):
                    run(path)
            path.write_text("case,case,delivery_ids,complete\nx,T,N,yes", encoding="utf-8")
            with self.assertRaises(ValueError):
                run(path)
