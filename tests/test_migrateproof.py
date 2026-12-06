"""Tests for MigrateProof. The end-to-end tests need a JDK 17+ on PATH."""
import io
import json
import shutil
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from migrateproof.cli import main, run_diff
from migrateproof.compare import CHANGED, INTENDED, PRESERVED, REMOVED, SKIPPED, Observation, api_changes
from migrateproof.probes import ProbeError, auto_probes, merge, parse

EX = Path(__file__).resolve().parents[1] / "migrateproof" / "examples"
V1, V2 = EX / "legacy-bank-v1.jar", EX / "legacy-bank-v2.jar"
CLAIMS = EX / "legacy-bank.claims.json"
HAS_JAVA = bool(shutil.which("java"))


class ProbeFormatTests(unittest.TestCase):
    def test_probes_file(self):
        probes = parse({"schema": "migrateproof/probes@1", "probes": [
            {"id": "p", "method": "a.B#m(int, long)", "inputs": [[1, 2], [3, 4]], "intended_change": "bug fix"}]})
        self.assertEqual((probes[0].params, probes[0].intended_change), (["int", "long"], "bug fix"))

    def test_jarproof_claims_are_reused(self):
        probes = parse(json.loads(CLAIMS.read_text()))
        self.assertEqual(len(probes), 13)
        self.assertEqual(probes[0].source, "JarProof claims")

    def test_rejections(self):
        for doc in ({"probes": []}, {"probes": [{"method": "bad", "inputs": [[1]]}]},
                    {"probes": [{"method": "a.B#m(int)", "inputs": [[1, 2]]}]}, {"schema": "x@1", "probes": [1]}):
            with self.subTest(doc=doc), self.assertRaises(ProbeError):
                parse(doc)

    def test_merge_deduplicates_inputs_per_method(self):
        a = parse({"probes": [{"method": "a.B#m(int)", "inputs": [[1], [2]], "statement": "one"}]})
        b = parse({"probes": [{"method": "a.B#m(int)", "inputs": [[2], [3]], "statement": "two", "intended_change": "fix"}]})
        m = merge(a + b)
        self.assertEqual(len(m), 1)
        self.assertEqual((m[0].inputs, m[0].intended_change), ([[1], [2], [3]], "fix"))
        self.assertIn("one", m[0].statement)

    def test_exception_messages_do_not_count_as_changes(self):
        self.assertTrue(Observation("throws", "java.lang.IllegalArgumentException", "a").same_as(
            Observation("throws", "java.lang.IllegalArgumentException", "b")))
        self.assertFalse(Observation("value", "java.lang.Integer", "1").same_as(Observation("value", "java.lang.Long", "1")))


@unittest.skipUnless(HAS_JAVA, "needs a JDK")
class AutoProbeTests(unittest.TestCase):
    def test_boundaries_come_from_the_bytecode(self):
        probes, skipped = auto_probes(V1)
        by_id = {p.id: p for p in probes}
        fee = [i[0] for i in by_id["FeeCalculator.monthlyFee(long)"].inputs]
        for boundary in (99999, 100000, 100001, 499999, 500000, 500001):
            self.assertIn(boundary, fee)
        dormant = {i[0] for i in by_id["StatusRules.classify(int,boolean)"].inputs}
        self.assertTrue({364, 365, 366} & dormant)
        self.assertEqual([i[0] for i in by_id["StatusRules.canWithdraw(AccountStatus)"].inputs], ["ACTIVE", "DORMANT", "CLOSED"])
        self.assertEqual(skipped, [])

    def test_api_changes_detect_rename(self):
        added, renames = api_changes(V1, V2)
        self.assertIn("com.legacybank.accounts.StatusRules#isWithdrawalAllowed(com.legacybank.accounts.AccountStatus)", added)
        self.assertEqual(len(renames), 1)


@unittest.skipUnless(HAS_JAVA, "needs a JDK")
class EndToEndTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        with redirect_stdout(io.StringIO()):
            cls.report = run_diff(str(V1), str(V2), [str(CLAIMS)], True, cls.tmp.name, 60, 3, 60)
        cls.by_id = {r.id: r for r in cls.report.results}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_every_planted_regression_is_found(self):
        verdicts = {k: v.verdict for k, v in self.by_id.items()}
        self.assertEqual(verdicts, {
            "AccountNumberValidator.isValid(String)": CHANGED,
            "StatusRules.classify(int,boolean)": PRESERVED,
            "StatusRules.canWithdraw(AccountStatus)": REMOVED,
            "FeeCalculator.monthlyFee(long)": PRESERVED,
            "InterestCalculator.monthlyInterest(BigDecimal,BigDecimal)": CHANGED,
            "BusinessDays.between(LocalDate,LocalDate)": CHANGED,
            "RetryPolicy.delayMillis(int)": PRESERVED,
            "TransactionIds.next()": PRESERVED,
            "FeeCalculator.annualFee(long)": SKIPPED,
        })
        self.assertFalse(self.report.passed)

    def test_evidence(self):
        rounding = self.by_id["InterestCalculator.monthlyInterest(BigDecimal,BigDecimal)"]
        pair = next(d for d in rounding.differences if d.args == ["12.00", "12.5"])
        self.assertEqual((pair.old, pair.new), ("0.12", "0.13"))
        days = self.by_id["BusinessDays.between(LocalDate,LocalDate)"]
        pair = next(d for d in days.differences if d.args == ["2026-12-07", "2026-12-14"])
        self.assertEqual((pair.old, pair.new), ("5", "6"))
        self.assertIn("isWithdrawalAllowed", self.by_id["StatusRules.canWithdraw(AccountStatus)"].reason)

    def test_reports_written(self):
        out = Path(self.tmp.name)
        data = json.loads((out / "report.json").read_text())
        self.assertEqual(data["counts"]["CHANGED"], 3)
        self.assertIn("MigrateProof report", (out / "report.html").read_text())
        self.assertTrue((out / "report.md").read_text().startswith("# MigrateProof"))

    def test_identical_jar_passes_and_intended_changes_do_not_fail(self):
        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()):
            same = run_diff(str(V1), str(V1), [], True, tmp, 60, 3, 20)
        self.assertTrue(same.passed)
        self.assertTrue(all(r.verdict == PRESERVED for r in same.results))

        probes = {"probes": [{"method": "com.legacybank.billing.InterestCalculator#monthlyInterest(java.math.BigDecimal,java.math.BigDecimal)",
                              "inputs": [["12.00", "12.5"]], "intended_change": "regulator requires half-up rounding"}]}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "p.json"
            path.write_text(json.dumps(probes))
            with redirect_stdout(io.StringIO()):
                rep = run_diff(str(V1), str(V2), [str(path)], False, tmp, 60, 3, 20)
        self.assertEqual(rep.results[0].verdict, INTENDED)
        self.assertTrue(rep.passed)

    def test_cli_strict_exit_codes(self):
        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()):
            self.assertEqual(main(["diff", str(V1), str(V1), "--out", tmp, "--strict", "--max-inputs", "10"]), 0)
            self.assertEqual(main(["diff", str(V1), str(V2), "--out", tmp, "--strict", "--max-inputs", "10"]), 1)
            self.assertEqual(main(["diff", str(V1), str(V2), "--out", tmp, "--no-auto"]), 2)


if __name__ == "__main__":
    unittest.main()
