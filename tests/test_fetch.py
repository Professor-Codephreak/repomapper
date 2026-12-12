"""fetch must keep only what the account owns, and name no private repository (offline, fake API)."""
import json, os, shutil, sys, tempfile, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from repomapper.fetch import fetch  # noqa: E402


def repo(owner, name, private=False):
    return {"name": name, "owner": {"login": owner}, "private": private, "fork": False, "permissions": {"admin": True},
            "created_at": "2024-01-01T00:00:00Z", "pushed_at": "2024-01-01T00:00:00Z", "description": None,
            "language": None, "stargazers_count": 0}


class FakeApi:
    calls = 0

    def __init__(self, kind):
        self.kind, self.asked = kind, []

    def json(self, *args, ok_codes=(0,)):
        self.calls += 1
        self.asked.append(" ".join(args))
        path = args[0]
        if path == "graphql":
            nodes = [{"name": "mine", "isPrivate": False, "parent": None},
                     {"name": "my-secret", "isPrivate": True, "parent": None}]
            return 0, {"data": {"repositoryOwner": {"repositories": {
                "pageInfo": {"hasNextPage": False, "endCursor": None}, "nodes": nodes}}}}
        if path in ("users/alice", "orgs/alice"):
            return 0, {"login": "alice", "type": self.kind, "public_repos": 1}
        if "/repos?" in path:
            listing = [repo("alice", "mine"), repo("bob", "not-mine")]
            return 0, listing + ([repo("alice", "my-secret", private=True)] if self.kind == "Organization" else [])
        raise AssertionError(path)


class Fetch(unittest.TestCase):
    def check(self, kind):
        out = tempfile.mkdtemp(prefix="repomapper-fetch-")
        try:
            api, log = FakeApi(kind), []
            d = fetch("alice", out=out, api=api, log=log.append)
            text = ""
            for f in os.listdir(d):
                with open(os.path.join(d, f)) as fh:
                    text += fh.read()
            self.assertIn('"mine"', text)
            self.assertNotIn("not-mine", text, "a repository of another account reached the snapshot")
            self.assertNotIn("my-secret", text, "a private repository name reached the snapshot")
            self.assertNotIn('"permissions"', text)
            self.assertNotIn("my-secret", "\n".join(log), "a private repository name was printed")
            self.assertIn("alice: 1 private left out", log)
            return api
        finally:
            shutil.rmtree(out)

    def test_user(self):
        api = self.check("User")
        self.assertTrue(any("type=owner" in a for a in api.asked))
        self.assertTrue(any("ownerAffiliations:[OWNER]" in a for a in api.asked))

    def test_organization(self):
        self.check("Organization")

    def test_fork_of_a_gone_fork_is_traced_to_the_original(self):
        class Api(FakeApi):
            def json(self, *args, ok_codes=(0,)):
                path, names = args[0], ("second-hand", "orphan")
                if path == "graphql" and "r0:repository" in args[2]:
                    return 1, {"data": {"r0": None, "r1": {"isArchived": True}}, "errors": [{}]}  # dead/root, live/root
                if path == "graphql":
                    return 0, {"data": {"repositoryOwner": {"repositories": {"pageInfo": {"hasNextPage": False, "endCursor": None},
                               "nodes": [{"name": n, "isPrivate": False, "parent": None} for n in names]}}}}
                if "/repos?" in path:
                    return 0, [dict(repo("alice", n), fork=True) for n in names]
                if path.startswith("repos/alice/"):
                    root = "live/root" if path.endswith("second-hand") else "dead/root"
                    return 0, {"parent": {"full_name": "gone/fork"}, "source": {"full_name": root}}
                return super().json(*args, ok_codes=ok_codes)
        out = tempfile.mkdtemp(prefix="repomapper-fetch-")
        try:
            with open(os.path.join(fetch("alice", out=out, api=Api("User"), log=lambda *a: None), "graph.json")) as f:
                second, orphan = json.load(f)
            self.assertEqual((second["parent"], second["parent_archived"], second["via"]), ("live/root", True, "gone/fork"))
            self.assertEqual((orphan["parent"], orphan["lost"]), ("", "dead/root"))
        finally:
            shutil.rmtree(out)


if __name__ == "__main__":
    unittest.main()
