"""repomapper command line.

  repomapper fetch <owner> [--host github|huggingface] [--mode casual|intense|dangerous] [--pace SECONDS]
                           [--out snapshots] [--include-private]
  repomapper init  <owner> [--host github|huggingface] [--out <owner>/repomapper.json]
  repomapper build <site.json> [--out DIR]
  repomapper serve [DIR] [--port 8080]
"""
import argparse, json, os, shutil, subprocess, sys

from . import __version__
from .build import build
from . import fetch as github, hf
from .pace import DEFAULT_MODE, MODES

HOSTS = {"github": "github", "huggingface": "huggingface", "hf": "huggingface"}


def cmd_init(a):
    path = a.out or os.path.join(a.owner, "repomapper.json")
    if os.path.exists(path):
        sys.exit(f"{path} exists; not overwriting it")
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    host = HOSTS[a.host]
    site = "huggingface.co" if host == "huggingface" else "github.com"
    cfg = {"org": a.owner, **({"host": host} if host != "github" else {}), "status": "auto",
           "summary": f"Every public repository of {a.owner}.",
           "intro": f'Every public repository in <a href="https://{site}/{a.owner}">{site}/{a.owner}</a>. '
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
    p = argparse.ArgumentParser(prog="repomapper", description="Map every repository of a GitHub or Hugging Face account.")
    p.add_argument("--version", action="version", version=f"repomapper {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True)

    f = sub.add_parser("fetch", help="snapshot an account (GitHub needs an authenticated gh; Hugging Face needs nothing)")
    f.add_argument("owner")
    f.add_argument("--host", choices=HOSTS, default="github", help="where the account is (default: github)")
    f.add_argument("--mode", choices=MODES, default=DEFAULT_MODE, help="how hard to press the API: " + "; ".join(
        f"{n} = {m.gap:g} s apart, keeps {m.reserve * 100:.0f}%% of the rate limit" for n, m in MODES.items())
        + f" (default: {DEFAULT_MODE})")
    f.add_argument("--out", default="snapshots", help="snapshots folder (default: snapshots)")
    f.add_argument("--pace", type=float, help="seconds between API calls, instead of the mode's own")
    f.add_argument("--include-private", action="store_true", help="keep private repositories (left out by default; Hugging Face needs HF_TOKEN)")

    i = sub.add_parser("init", help="write a starter config for an account")
    i.add_argument("owner")
    i.add_argument("--host", choices=HOSTS, default="github")
    i.add_argument("--out", help="config path (default: <owner>/repomapper.json)")

    b = sub.add_parser("build", help="build the maps a site config names")
    b.add_argument("site", help="site config, e.g. examples/site.json")
    b.add_argument("--out", help="output folder (default: the site config's \"out\")")

    s = sub.add_parser("serve", help="view a built site with its server.js (node)")
    s.add_argument("dir", nargs="?", default="site")
    s.add_argument("--port", type=int, default=8080)

    a = p.parse_args(argv)
    if a.cmd == "fetch":
        host = HOSTS[a.host]
        if host == "github" and not shutil.which("gh"):
            sys.exit("repomapper fetch needs the GitHub CLI (gh), logged in: gh auth login")
        try:
            (hf if host == "huggingface" else github).fetch(a.owner, out=a.out, include_private=a.include_private,
                                                            pace=a.pace, mode=a.mode)
        except (RuntimeError, ValueError) as e:
            sys.exit(f"repomapper: {e}")
    elif a.cmd == "init":
        cmd_init(a)
    elif a.cmd == "build":
        build(a.site, out=a.out)
    elif a.cmd == "serve":
        cmd_serve(a)


if __name__ == "__main__":
    main()
