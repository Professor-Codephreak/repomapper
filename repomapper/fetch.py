"""Snapshot a GitHub organization (or user) from the GitHub API, gently.

Writes <out>/<owner>/:
  owner.json    the account: login, name, description, homepage, created_at, type
  repos.json    the REST listing of repositories the account owns (public only, unless include_private)
  graph.json    [{name, parent, parent_archived}] from GraphQL: the upstream of every fork
  hidden.json   [{name, status, since}] repositories the REST API lists but GraphQL does not
                (status "blocked" when GitHub has blocked the repository, with the date)
  snapshot.json {owner, taken (UTC ISO time), api calls, private_included}

Uses the gh CLI (authenticated) for every call. Calls are few and go through the bottleneck in pace.py
(default mode casual: 2 s apart, half the rate limit left unspent):
one per 100 repositories for REST, the same for GraphQL, one per hidden repository.
"""
import datetime, json, os, subprocess, time

from .pace import DEFAULT_MODE, Bottleneck, Reply


def parse_gh(out):
    """Split `gh api -i` output into (status, headers, body)."""
    head, _, body = out.replace("\r\n", "\n").partition("\n\n")
    first, *rest = head.split("\n")
    if not first.startswith("HTTP/"):
        return 0, {}, out
    headers = {k.strip().lower(): v.strip() for k, _, v in (x.partition(":") for x in rest)}
    return int(first.split()[1]), headers, body


def _int(v):
    return int(v) if v is not None and v.isdigit() else None


class Api:
    def __init__(self, pace=None, log=print, mode=DEFAULT_MODE):
        self.neck = Bottleneck(mode, gap=pace, log=log)

    @property
    def calls(self):
        return self.neck.calls

    def gh(self, *args, ok_codes=(0,)):
        def request():
            p = subprocess.run(["gh", "api", "-i", *args], capture_output=True, text=True)
            status, h, body = parse_gh(p.stdout)
            p.stdout = body
            left, reset = _int(h.get("x-ratelimit-remaining")), _int(h.get("x-ratelimit-reset"))
            # GitHub throttles with 429, with 403, or (GraphQL) with 200 and an error in the body.
            said = (body + p.stderr).lower()
            throttled = status == 429 or (p.returncode != 0 and status in (200, 403)
                                          and (left == 0 or "retry-after" in h or "rate limit" in said))
            return Reply(p, status, throttled, left, _int(h.get("x-ratelimit-limit")),
                         max(0, reset - time.time()) if reset else None, _int(h.get("retry-after")))
        p = self.neck.call("graphql" if args[0] == "graphql" else "core", request).value
        if p.returncode not in ok_codes:
            raise RuntimeError(f"gh api {' '.join(args)}: {p.stderr.strip() or p.stdout.strip()}")
        return p

    def json(self, *args, ok_codes=(0,)):
        p = self.gh(*args, ok_codes=ok_codes)
        return p.returncode, (json.loads(p.stdout) if p.stdout.strip() else None)


# ownerAffiliations OWNER: for a user, GitHub otherwise adds repositories the user only collaborates on.
GRAPH = """query($owner:String!,$after:String){repositoryOwner(login:$owner){repositories(first:100,after:$after,
ownerAffiliations:[OWNER]){pageInfo{hasNextPage endCursor} nodes{name isPrivate parent{nameWithOwner isArchived}}}}}"""


def fetch(owner, out="snapshots", include_private=False, pace=None, log=print, api=None, mode=DEFAULT_MODE):
    api = api or Api(pace=pace, log=log, mode=mode)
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
