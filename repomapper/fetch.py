"""Snapshot a GitHub organization (or user) from the GitHub API, gently.

Writes <out>/<owner>/:
  owner.json    the account: login, name, description, homepage, created_at, type
  repos.json    the REST listing of repositories the account owns (public only, unless include_private)
  graph.json    [{name, parent, parent_archived}] from GraphQL: the upstream of every fork
  hidden.json   [{name, status, since}] repositories the REST API lists but GraphQL does not
                (status "blocked" when GitHub has blocked the repository, with the date)
  snapshot.json {owner, taken (UTC ISO time), api calls, private_included}

Uses the gh CLI (authenticated) for every call. Calls are paced (default 1 s apart) and few:
one per 100 repositories for REST, the same for GraphQL, one per hidden repository.
"""
import datetime, json, os, subprocess, time


class Api:
    def __init__(self, pace=1.0, log=print):
        self.pace, self.log, self.calls, self._last = pace, log, 0, 0.0

    def _wait(self):
        gap = time.monotonic() - self._last
        if self._last and gap < self.pace:
            time.sleep(self.pace - gap)
        self._last = time.monotonic()

    def gh(self, *args, ok_codes=(0,)):
        self._wait()
        self.calls += 1
        p = subprocess.run(["gh", "api", *args], capture_output=True, text=True)
        if p.returncode not in ok_codes:
            raise RuntimeError(f"gh api {' '.join(args)}: {p.stderr.strip() or p.stdout.strip()}")
        return p

    def json(self, *args, ok_codes=(0,)):
        p = self.gh(*args, ok_codes=ok_codes)
        return p.returncode, (json.loads(p.stdout) if p.stdout.strip() else None)


# ownerAffiliations OWNER: for a user, GitHub otherwise adds repositories the user only collaborates on.
GRAPH = """query($owner:String!,$after:String){repositoryOwner(login:$owner){repositories(first:100,after:$after,
ownerAffiliations:[OWNER]){pageInfo{hasNextPage endCursor} nodes{name isPrivate parent{nameWithOwner isArchived}}}}}"""


def fetch(owner, out="snapshots", include_private=False, pace=1.0, log=print, api=None):
    api = api or Api(pace=pace, log=log)
    _, acct = api.json(f"users/{owner}")
    kind = "orgs" if acct.get("type") == "Organization" else "users"
    if kind == "orgs":
        _, acct = api.json(f"orgs/{owner}")
    log(f"{owner}: {acct.get('type')}, {acct.get('public_repos')} public repositories")

    # An organization lists all it holds; a user is asked only for repositories it owns ("all" would add
    # repositories of other accounts). Either way, keep only what this account itself owns.
    listing = f"orgs/{owner}/repos?type=all" if kind == "orgs" else f"users/{owner}/repos?type=owner"
    if include_private and kind == "users":
        listing = "user/repos?affiliation=owner&visibility=all"  # private ones: only for your own account
    repos, page = [], 1
    while True:
        _, batch = api.json(f"{listing}&per_page=100&page={page}")
        repos += [r for r in batch if r["owner"]["login"].lower() == owner.lower()]
        if len(batch) < 100:
            break
        page += 1
    private = [r["name"] for r in repos if r.get("private")]
    if not include_private:
        repos = [r for r in repos if not r.get("private")]
    for r in repos:
        r.pop("permissions", None)  # the fetching account's own access rights, not part of the map
    log(f"{owner}: {len(repos)} repositories listed")

    graph, after = [], None
    while True:
        args = ["graphql", "-f", f"query={GRAPH}", "-F", f"owner={owner}"] + (["-F", f"after={after}"] if after else [])
        _, res = api.json(*args)
        conn = res["data"]["repositoryOwner"]["repositories"]
        for n in conn["nodes"]:
            p = n.get("parent") or {}
            if n.get("isPrivate"):
                private.append(n["name"])
            graph.append({"name": n["name"], "parent": p.get("nameWithOwner", ""), "parent_archived": bool(p.get("isArchived"))})
        if not conn["pageInfo"]["hasNextPage"]:
            break
        after = conn["pageInfo"]["endCursor"]
    seen = {g["name"] for g in graph}
    # The snapshot names nothing the listing does not: GraphQL may see private repositories too.
    listed = {r["name"] for r in repos}
    graph = [g for g in graph if g["name"] in listed]
    left_out = len(set(private) - listed)
    if left_out:
        log(f"{owner}: {left_out} private left out")

    hidden = []
    for r in repos:
        if r["name"] in seen:
            continue
        code, body = api.json(f"repos/{owner}/{r['name']}", ok_codes=(0, 1))
        block = (body or {}).get("block") if isinstance(body, dict) else None
        if block:
            hidden.append({"name": r["name"], "status": "blocked", "since": block.get("created_at", "")[:10],
                           "reason": block.get("reason", "")})
        else:
            hidden.append({"name": r["name"], "status": "hidden", "since": ""})
    for h in hidden:
        log(f"{owner}: {h['name']} is {h['status']}" + (f" since {h['since']}" if h["since"] else ""))

    d = os.path.join(out, owner)
    os.makedirs(d, exist_ok=True)
    keep = ("login", "name", "description", "blog", "created_at", "type", "public_repos", "html_url")
    files = {
        "owner.json": {k: acct.get(k) for k in keep},
        "repos.json": repos,
        "graph.json": graph,
        "hidden.json": hidden,
        "snapshot.json": {"owner": owner, "taken": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
                          "api_calls": api.calls, "private_included": include_private},
    }
    for name, obj in files.items():
        with open(os.path.join(d, name), "w") as f:
            json.dump(obj, f, indent=1, ensure_ascii=False)
            f.write("\n")
    log(f"{owner}: snapshot written to {d} ({api.calls} API calls)")
    return d
