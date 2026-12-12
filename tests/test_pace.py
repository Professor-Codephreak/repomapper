"""The bottleneck: gap, reserve, throttling and retries, on a fake clock (no waiting, no network)."""
import os, sys, unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from repomapper.fetch import parse_gh  # noqa: E402
from repomapper.pace import DEFAULT_MODE, MODES, Bottleneck, Reply, Throttled  # noqa: E402


class Pace(unittest.TestCase):
    def neck(self, mode=DEFAULT_MODE, **kw):
        self.now, self.slept, self.log = 100.0, [], []

        def sleep(s):
            self.slept.append(s)
            self.now += s
        return Bottleneck(mode, log=self.log.append, clock=lambda: self.now, sleep=sleep, **kw)

    def test_default_is_casual_and_modes_are_ordered(self):
        self.assertEqual(DEFAULT_MODE, "casual")
        c, i, d = (MODES[m] for m in ("casual", "intense", "dangerous"))
        self.assertTrue(c.gap > i.gap > d.gap and c.reserve > i.reserve > d.reserve)

    def test_gap(self):
        for mode, gaps in (("casual", [2.0, 2.0]), ("intense", [0.5, 0.5]), ("dangerous", [])):
            n = self.neck(mode)
            for _ in range(3):
                n.call("core", lambda: Reply(1, 200))
            self.assertEqual(self.slept, gaps, mode)

    def test_pace_overrides_the_gap_only(self):
        n = self.neck("casual", gap=5)
        self.assertEqual((n.rules.gap, n.rules.reserve), (5, 0.5))
        for bad in (-1, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                self.neck(gap=bad)

    def test_only_dangerous_warns(self):
        for mode, lines in (("casual", 0), ("intense", 0), ("dangerous", 1)):
            self.neck(mode)
            self.assertEqual(len(self.log), lines, mode)

    def test_reserve(self):
        for mode, waits in (("casual", True), ("intense", False), ("dangerous", False)):
            n = self.neck(mode)
            n.call("api", lambda: Reply(1, 200, remaining=200, limit=500, reset_in=60))
            n.call("api", lambda: Reply(1, 200))
            self.assertEqual(max(self.slept, default=0) > 50, waits, mode)

    def test_budgets_are_separate(self):
        n = self.neck()
        n.call("graphql", lambda: Reply(1, 200, remaining=0, limit=5000, reset_in=600))
        n.call("core", lambda: Reply(1, 200))
        self.assertEqual(self.slept, [2.0])

    def test_every_mode_obeys_retry_after(self):
        for mode in MODES:
            n, answers = self.neck(mode), [Reply(0, 429, True, retry_after=30), Reply("ok", 200)]
            self.assertEqual(n.call("api", lambda: answers.pop(0)).value, "ok")
            self.assertGreaterEqual(sum(self.slept), 30, mode)

    def test_stops_rather_than_wait_too_long_or_retry_for_ever(self):
        n = self.neck()
        with self.assertRaises(Throttled):
            n.call("core", lambda: Reply(0, 403, True, retry_after=3000))
        self.assertEqual((n.calls, self.slept), (1, []))
        n = self.neck()
        with self.assertRaises(Throttled):
            n.call("core", lambda: Reply(0, 429, True, retry_after=1))
        self.assertEqual(n.calls, MODES["casual"].retries + 1)

    def test_server_errors_are_retried_then_returned(self):
        n = self.neck()
        self.assertEqual(n.call("api", lambda: Reply(0, 503)).status, 503)
        self.assertEqual(n.calls, 3)

    def test_parse_gh(self):
        self.assertEqual(parse_gh('HTTP/2.0 200 OK\r\nX-Ratelimit-Remaining: 9\r\n\r\n{"a":"b\\n\\nc"}'),
                         (200, {"x-ratelimit-remaining": "9"}, '{"a":"b\\n\\nc"}'))


if __name__ == "__main__":
    unittest.main()
