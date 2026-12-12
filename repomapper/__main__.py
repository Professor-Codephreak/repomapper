"""repomapper command line.

  repomapper fetch <owner> [--out snapshots] [--pace 1.0] [--include-private]
  repomapper init  <owner> [--out <owner>/repomapper.json]
  repomapper build <site.json> [--out DIR]
  repomapper serve [DIR] [--port 8080]
"""
import argparse, json, os, shutil, subprocess, sys

from . import __version__
from .build import build
from .fetch import fetch


def cmd_init(a):
    path = a.out or os.path.join(a.owner, "repomapper.json")
    if os.path.exists(path):
        sys.exit(f"{path} exists; not overwriting it")
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    cfg = {"org": a.owner, "status": "auto",
           "summary": f"Every public repository of {a.owner}.",
           "intro": f'Every public repository in <a href="https://github.com/{a.owner}">github.com/{a.owner}</a>. '
                    "Tiles are repositories; orange tiles are its own.",
           "default_category": "Other",
           "categories": [{"name": "Example category", "pattern": "example|demo", "describe": True, "repos": []}]}
    with open(path, "w") as f:
        json.dump(cfg, f, indent=2)
        f.write("\n")
    print(f"wrote {path}: edit its categories, then list it in a site config's \"orgs\"")


def cmd_serve(a):
    d = os.path.abspath(a.dir)
    if not os.path.isfile(os.path.join(d, "server.js")):
        sys.exit(f"no server.js in {d}: build a site first")
    if not shutil.which("node"):
        sys.exit("node is not installed; open index.html directly, or use any static server")
    env = dict(os.environ, PORT=str(a.port))
    sys.exit(subprocess.call(["node", os.path.join(d, "server.js")], env=env))


def main(argv=None):
    p = argparse.ArgumentParser(prog="repomapper", description="Map every repository of a GitHub organization or user.")
    p.add_argument("--version", action="version", version=f"repomapper {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True)

    f = sub.add_parser("fetch", help="snapshot an account from the GitHub API (needs an authenticated gh)")
    f.add_argument("owner")
    f.add_argument("--out", default="snapshots", help="snapshots folder (default: snapshots)")
    f.add_argument("--pace", type=float, default=1.0, help="seconds between API calls (default: 1.0)")
    f.add_argument("--include-private", action="store_true", help="keep private repositories (left out by default)")

    i = sub.add_parser("init", help="write a starter config for an account")
    i.add_argument("owner")
    i.add_argument("--out", help="config path (default: <owner>/repomapper.json)")

    b = sub.add_parser("build", help="build the maps a site config names")
    b.add_argument("site", help="site config, e.g. examples/site.json")
    b.add_argument("--out", help="output folder (default: the site config's \"out\")")

    s = sub.add_parser("serve", help="view a built site with its server.js (node)")
    s.add_argument("dir", nargs="?", default="site")
    s.add_argument("--port", type=int, default=8080)

    a = p.parse_args(argv)
    if a.cmd == "fetch":
        if not shutil.which("gh"):
            sys.exit("repomapper fetch needs the GitHub CLI (gh), logged in: gh auth login")
        fetch(a.owner, out=a.out, include_private=a.include_private, pace=a.pace)
    elif a.cmd == "init":
        cmd_init(a)
    elif a.cmd == "build":
        build(a.site, out=a.out)
    elif a.cmd == "serve":
        cmd_serve(a)


if __name__ == "__main__":
    main()
