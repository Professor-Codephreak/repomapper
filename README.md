<p align="center">
  <a href="https://github.com/cryptoAGI/repomapper"><img src="repomapper/templates/gfx/repomapper-logo.svg" alt="repomapper: repository intelligence, visualized" width="720"></a>
</p>

# repomapper

> **Professor Codephreak's version**, forked from [cryptoAGI/repomapper](https://github.com/cryptoAGI/repomapper).
> It carries the map of [github.com/Professor-Codephreak](https://github.com/Professor-Codephreak): 109 public
> repositories, 34 of them original. → **[codephreak/](codephreak/README.md)** · [REPOMAP.md](codephreak/REPOMAP.md)
>
> For the organizations as well as the account, see **[orgmap](https://github.com/Professor-Codephreak/orgmap)**,
> the map of all of Professor Codephreak's organizations and repositories.

**Map every repository of a GitHub or Hugging Face account**: one tile per repository, grouped by
category, a searchable catalogue, and the same map for machines and programs.

```bash
./repomapper.py fetch bankonme --out snapshots      # snapshot the account, gently (gh CLI)
./repomapper.py fetch PYTHAI --host huggingface --out snapshots   # or a Hugging Face account
./repomapper.py build site.json                     # build the maps, offline
./repomapper.py serve site                          # view them: http://127.0.0.1:8080/
```

| For | Files |
|---|---|
| people | `index.html` (hub) · `<org>.html` (one map each) · `styled.css` · `app.js` · `gfx/` · `server.js` |
| machines | `llms.txt` · an XML catalogue (e.g. `bankon.xml`) · `data/<org>.json` |
| programs | `dapp.mjs`, an ES module for browsers and Node: `await loadMap('<org>')` |
| documents | `<org>/REPOMAP.md` · `<org>/<org>-repomap.csv` |

What it finds on its own: original repositories and forks, each fork's upstream, forks whose upstream
was **deleted** (the copy may be the last public one), upstreams that are **archived**, and repositories
**blocked by GitHub**, with the date. Private repositories are left out unless asked for.

On **Hugging Face** it maps models, datasets and Spaces together, with each one's task or SDK, licence and base
models. The Hub keeps no record of forks, so a copy's upstream is read from its own card.

## As a module

The tool is also the Python package `repomapper`, standard library only. With this checkout on `PYTHONPATH`:

```python
from repomapper import fetch, hf
from repomapper.build import build

hf.fetch("PYTHAI", out="snapshots")                                    # Hugging Face, casual by default
fetch.fetch("Professor-Codephreak", out="snapshots", mode="casual")    # GitHub, through gh
build("site.json")                                                     # the maps, offline
```

`repomapper.pace.Bottleneck` is the bottleneck on its own, for any other API. Reference: [USAGE.md](USAGE.md#as-a-python-module).

## Modes

Every API call, to either host, goes through one bottleneck, one call at a time:

| Mode | Between calls | Rate limit left unspent | Retries | Longest wait |
|---|---:|---:|---:|---:|
| `casual` (default) | 2 s | 50% | 2 | 15 min |
| `intense` | 0.5 s | 20% | 4 | 1 h |
| `dangerous` | none | 0% | 5 | 1 h |

Set it with `fetch --mode`. Every mode waits when the host says wait. `dangerous` can spend the whole rate limit your
other tools share; see [Fetching gently](USAGE.md#fetching-gently).

## Examples

All are real, included with their snapshots, and rebuilt by the tests:

| Account | Status | Repositories | Sorted by |
|---|---|---:|---|
| [bankonme](https://github.com/bankonme) | frozen since 2022-09-04 | 452 | patterns |
| [interplanetaryfilesystem](https://github.com/interplanetaryfilesystem) | active | 77 | exact lists |
| [PYTHAI](https://huggingface.co/PYTHAI) on Hugging Face | active | 40 | exact lists and patterns |

```bash
cd examples && ../repomapper.py build site.json && ../repomapper.py serve site
```

## Documentation

- **[USAGE.md](USAGE.md)**: running repomapper, the examples step by step, configs, outputs
- **[skills/repomapper/SKILL.md](skills/repomapper/SKILL.md)**: the repomapper skill for Claude Code;
  install with `mkdir -p ~/.claude/skills && cp -r skills/repomapper ~/.claude/skills/`

## Layout

```
repomapper.py              run from a checkout: ./repomapper.py <command>
repomapper/
  __main__.py              the command line: fetch, init, build, serve
  fetch.py                 GitHub API snapshot (gh CLI, private repositories left out)
  hf.py                    Hugging Face Hub snapshot (no login needed, private repositories left out)
  pace.py                  the bottleneck: casual, intense, dangerous
  build.py                 configs + snapshots → site, XML, llms.txt, REPOMAP.md, CSV
  templates/               styled.css · app.js · dapp.mjs · server.js · gfx/repomapper-logo.svg
examples/
  site.json                the three maps, bankon.xml, the hub
  bankonme/repomapper.json
  interplanetaryfilesystem/repomapper.json
  PYTHAI/repomapper.json
  snapshots/               the API snapshots the maps are built from (Hugging Face under huggingface/)
  site/                    the built output
skills/repomapper/SKILL.md the skill
tests/                     python3 -m unittest discover -s tests
```

## Requirements

Python 3.9+ (standard library only). [GitHub CLI](https://cli.github.com), logged in, to fetch from GitHub; Hugging Face needs nothing.
Node 18+ to serve or to use `dapp.mjs` from Node.

## License

[BANKON](LICENSE): repomapper is [MIT](LICENSE.MIT), including the templates copied into the sites it builds.
The BANKON name and marks are reserved. Mapped repositories keep their own licences.

---

Maps made with repomapper: [cryptoAGI/bankonme](https://github.com/cryptoAGI/bankonme) ·
[cryptoAGI/interplanetaryfilesystem](https://github.com/cryptoAGI/interplanetaryfilesystem)
