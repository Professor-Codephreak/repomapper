# repomapper

> **Professor Codephreak's version**, forked from [cryptoAGI/repomapper](https://github.com/cryptoAGI/repomapper).
> It carries the map of [github.com/Professor-Codephreak](https://github.com/Professor-Codephreak): 109 public
> repositories, 34 of them original. → **[codephreak/](codephreak/README.md)** · [REPOMAP.md](codephreak/REPOMAP.md)
>
> For the organizations as well as the account, see **[orgmap](https://github.com/Professor-Codephreak/orgmap)**,
> the map of all of Professor Codephreak's organizations and repositories.

**Map every repository of a GitHub organization or user**: one tile per repository, grouped by
category, a searchable catalogue, and the same map for machines and programs.

```bash
./repomapper.py fetch bankonme --out snapshots      # snapshot the account, gently (gh CLI)
./repomapper.py build site.json                     # build the maps, offline
./repomapper.py serve site                          # view them: http://127.0.0.1:8080/
```

| For | Files |
|---|---|
| people | `index.html` (hub) · `<org>.html` (one map each) · `styled.css` · `app.js` · `server.js` |
| machines | `llms.txt` · an XML catalogue (e.g. `bankon.xml`) · `data/<org>.json` |
| programs | `dapp.mjs`, an ES module for browsers and Node: `await loadMap('<org>')` |
| documents | `<org>/REPOMAP.md` · `<org>/<org>-repomap.csv` |

What it finds on its own: original repositories and forks, each fork's upstream, forks whose upstream
was **deleted** (the copy may be the last public one), upstreams that are **archived**, and repositories
**blocked by GitHub**, with the date. Private repositories are left out unless asked for.

## Examples

Both are real, included with their snapshots, and rebuilt by the tests:

| Account | Status | Repositories | Sorted by |
|---|---|---:|---|
| [bankonme](https://github.com/bankonme) | frozen since 2022-09-04 | 452 | patterns |
| [interplanetaryfilesystem](https://github.com/interplanetaryfilesystem) | active | 77 | exact lists |

```bash
cd examples && ../repomapper.py build site.json && ../repomapper.py serve site
```

## Documentation

- **[USAGE.md](USAGE.md)**: running repomapper, both examples step by step, configs, outputs
- **[skills/repomapper/SKILL.md](skills/repomapper/SKILL.md)**: the repomapper skill for Claude Code;
  install with `mkdir -p ~/.claude/skills && cp -r skills/repomapper ~/.claude/skills/`

## Layout

```
repomapper.py              run from a checkout: ./repomapper.py <command>
repomapper/
  __main__.py              the command line: fetch, init, build, serve
  fetch.py                 GitHub API snapshot (gh CLI, paced, private repositories left out)
  build.py                 configs + snapshots → site, XML, llms.txt, REPOMAP.md, CSV
  templates/               styled.css · app.js · dapp.mjs · server.js
examples/
  site.json                the two maps, bankon.xml, the hub
  bankonme/repomapper.json
  interplanetaryfilesystem/repomapper.json
  snapshots/               the GitHub API snapshots both maps are built from
  site/                    the built output
skills/repomapper/SKILL.md the skill
tests/test_examples.py     python3 -m unittest discover -s tests
```

## Requirements

Python 3.9+ (standard library only). [GitHub CLI](https://cli.github.com), logged in, to fetch.
Node 18+ to serve or to use `dapp.mjs` from Node.

## License

[BANKON](LICENSE): repomapper is [MIT](LICENSE.MIT), including the templates copied into the sites it builds.
The BANKON name and marks are reserved. Mapped repositories keep their own licences.

---

Maps made with repomapper: [cryptoAGI/bankonme](https://github.com/cryptoAGI/bankonme) ·
[cryptoAGI/interplanetaryfilesystem](https://github.com/cryptoAGI/interplanetaryfilesystem)
