"""The Hugging Face fetcher (offline, fake Hub): only the account's own public repositories, and real upstreams."""
import json, os, shutil, sys, tempfile, unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from repomapper.hf import _ratelimit, fetch, upstream_in  # noqa: E402


def repo(name, private=False, **kw):
    return {"id": name, "private": private, "createdAt": "2026-01-01T00:00:00.000Z", "tags": [], **kw}


class FakeHub:
    calls = 0
    cards = {"alice/m-fork": "> **PYTHAI fork** of [big/m](https://huggingface.co/big/m) at commit `1`",
             "alice/gone-fork": "fork of [`big/gone`](https://huggingface.co/big/gone/tree/1)", "alice/mute-fork": "hello"}

    def json(self, path, missing_ok=False):
        return {"users/alice/overview": {"user": "alice", "numModels": 6, "numDatasets": 0, "numSpaces": 1},
                "models/big/m": {"id": "big/m"}}.get(path)

    def pages(self, path):
        if path.startswith("models?"):
            return [repo("alice/own", cardData={"base_model": "big/base"}, tags=["license:mit"]), repo("alice/m-fork"),
                    repo("alice/gone-fork"), repo("alice/mute-fork"), repo("alice/my-secret", private=True), repo("bob/not-mine")]
        return [repo("alice/own", sdk="static")] if path.startswith("spaces?") else []

    def card(self, rtype, name):
        return self.cards[name]


class HuggingFace(unittest.TestCase):
    def test_fetch(self):
        out, log = tempfile.mkdtemp(prefix="repomapper-hf-"), []
        try:
            d = fetch("alice", out=out, api=FakeHub(), log=log.append)
            self.assertEqual(d, os.path.join(out, "huggingface", "alice"))
            text = "\n".join(log)
            for name in os.listdir(d):
                with open(os.path.join(d, name)) as f:
                    text += f.read()
            self.assertNotIn("not-mine", text)
            self.assertNotIn("my-secret", text, "a private repository name was written or printed")
            with open(os.path.join(d, "graph.json")) as f:
                self.assertEqual({g["name"]: (g["parent"], g["parent_status"]) for g in json.load(f)},
                                 {"m-fork": ("big/m", "found"), "gone-fork": ("big/gone", "gone"), "mute-fork": ("", "unnamed")})
        finally:
            shutil.rmtree(out)

    def test_upstream_is_the_copied_repository(self):
        self.assertEqual(upstream_in("Pointer fork of [a/b-4.2](https://huggingface.co/a/b-4.2) x"), "a/b-4.2")
        self.assertEqual(upstream_in("mirror of [d](https://hf.co/datasets/a/d)"), "datasets/a/d")
        self.assertEqual(upstream_in("our [llama.cpp fork](https://github.com/x/y) of [z](https://example.com/a/b)"), "")

    def test_ratelimit_headers(self):
        h = {"RateLimit": '"api";r=499;t=39', "RateLimit-Policy": '"fixed window";"api";q=500;w=300'}
        self.assertEqual(_ratelimit(h), {"remaining": 499, "reset_in": 39, "limit": 500, "retry_after": None})


if __name__ == "__main__":
    unittest.main()
