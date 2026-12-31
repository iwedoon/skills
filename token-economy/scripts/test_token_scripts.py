import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from context_size import last_context
from usage_report import bucket, cost, read, report

NOW = datetime.now(timezone.utc)


def answer(message_id, usage, model="claude-opus-5-6", when=NOW, **extra):
    return {"type": "assistant", "timestamp": when.isoformat().replace("+00:00", "Z"),
            "message": {"id": message_id, "model": model, "usage": usage}, **extra}


class TokenScriptsTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def write(self, name, *entries):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("\n".join(json.dumps(e) for e in entries) + "\nbroken line\n", encoding="utf-8")
        return path

    def test_cost_counts_each_kind_of_token(self):
        million = 1_000_000
        self.assertAlmostEqual(cost("claude-opus-5-6", {"input_tokens": million}), 4)
        self.assertAlmostEqual(cost("claude-opus-5-6[1m]", {"output_tokens": million}), 20)
        self.assertAlmostEqual(cost("claude-opus-5-6", {"cache_read_input_tokens": million}), 0.2)
        self.assertAlmostEqual(cost("claude-opus-5-6", {"cache_creation_input_tokens": million}), 5)
        self.assertAlmostEqual(cost("claude-opus-5-6", {
            "cache_creation_input_tokens": million,
            "cache_creation": {"ephemeral_1h_input_tokens": million}}), 8)

    def test_haiku_has_a_higher_rate_for_long_prompts(self):
        self.assertAlmostEqual(cost("claude-haiku-5-5", {"input_tokens": 100_000}), 0.01)
        self.assertAlmostEqual(cost("claude-haiku-5-5", {"input_tokens": 200_000}), 0.1)

    def test_unknown_model_has_no_cost(self):
        self.assertIsNone(cost("other-model", {"input_tokens": 5}))

    def test_buckets(self):
        self.assertEqual([bucket(t) for t in (49_999, 50_000, 399_999, 400_000)],
                         ["under 50k", "50-100k", "200-400k", "over 400k"])

    def test_read_deduplicates_and_joins_subagents_to_their_chat(self):
        self.write("project/chat.jsonl",
                   {"type": "user", "message": {"content": "<system-reminder>x</system-reminder> hello there"}},
                   answer("a", {"input_tokens": 1}), answer("a", {"input_tokens": 7}),
                   answer("old", {"input_tokens": 1}, when=NOW - timedelta(days=9)))
        self.write("project/chat/subagents/agent-1.jsonl", answer("b", {"input_tokens": 3}))
        answers, titles = read(self.root, NOW - timedelta(days=7))
        self.assertEqual(sorted(answers), ["a", "b"])
        self.assertEqual(answers["a"]["usage"], {"input_tokens": 7})
        self.assertEqual({a["session"] for a in answers.values()}, {"chat"})
        self.assertTrue(answers["b"]["subagent"])
        self.assertEqual(titles, {"chat": "hello there"})

    def test_broken_lines_do_not_stop_the_report(self):
        number, naive, missing = (answer(name, {"input_tokens": 1}) for name in ("number", "naive", "missing"))
        number["timestamp"] = 1767175200
        naive["timestamp"] = NOW.replace(tzinfo=None).isoformat()
        del missing["timestamp"]
        path = self.write("project/chat.jsonl", number, naive, missing)
        path.write_bytes(b"\xff\xfe bad bytes\n" + path.read_bytes())
        answers, _ = read(self.root, NOW - timedelta(days=7))
        self.assertEqual(list(answers), ["naive"])
        self.assertEqual(last_context(path), (1, "claude-opus-5-6"))

    def test_both_scripts_measure_the_context_the_same_way(self):
        path = self.write("project/chat.jsonl", answer("a", {"input_tokens": 9000, "output_tokens": 3000}))
        answers, _ = read(self.root, NOW - timedelta(days=7))
        self.assertEqual(last_context(path)[0], 12000)
        self.assertRegex(report(answers, {}, 5, False), r"max context +12k")

    def test_titles_are_hidden_by_default_and_unknown_models_are_named(self):
        answers = {"a": {"session": "chat", "model": "claude-opus-5-6", "subagent": False,
                         "usage": {"input_tokens": 1000}},
                   "b": {"session": "chat", "model": "other", "subagent": False, "usage": {"input_tokens": 1000}}}
        self.assertNotIn("private", report(answers, {"chat": "private"}, 5, False))
        self.assertIn("private", report(answers, {"chat": "private"}, 5, True))
        self.assertIn("other (1k tokens in)", report(answers, {}, 5, False))

    def test_report_with_only_unknown_models(self):
        answers = {"b": {"session": "c", "model": "other", "subagent": False, "usage": {"input_tokens": 1000}}}
        self.assertIn("Total: $0.00", report(answers, {}, 5, False))

    def test_context_ignores_sidechains_and_empty_usage(self):
        path = self.write("chat.jsonl",
                          answer("a", {"input_tokens": 10, "cache_read_input_tokens": 90}),
                          answer("b", {"input_tokens": 999}, isSidechain=True),
                          answer("c", {"input_tokens": 0}, model="<synthetic>"))
        self.assertEqual(last_context(path), (100, "claude-opus-5-6"))


if __name__ == "__main__":
    unittest.main()
