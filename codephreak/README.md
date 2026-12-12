# Professor Codephreak repository map

Every public repository owned by [github.com/Professor-Codephreak](https://github.com/Professor-Codephreak),
mapped with [repomapper](../README.md): **109 repositories, 34 original and 75 forks**, in 11 categories.
Snapshot taken 2026-12-12 (UTC).

See also [orgmap](https://github.com/Professor-Codephreak/orgmap), the map of all of Professor Codephreak's
organizations and repositories, and its [page for this account](https://github.com/Professor-Codephreak/orgmap/blob/main/map/professor-codephreak.md).

| File | For | What it is |
|---|---|---|
| [REPOMAP.md](REPOMAP.md) | people | The map as Markdown: every repository, its category and its upstream |
| [site/](site/) | people | The browsable map: `index.html`, `Professor-Codephreak.html`, `styled.css`, `app.js` and the logo in `gfx/`; view with `node site/server.js` |
| [site/llms.txt](site/llms.txt) | machines | The reference for machines |
| [site/codephreak.xml](site/codephreak.xml) | machines | The catalogue as XML |
| [site/dapp.mjs](site/dapp.mjs) | programs | ES module: `await loadMap('Professor-Codephreak')` |
| [site.json](site.json) · [Professor-Codephreak/repomapper.json](Professor-Codephreak/repomapper.json) | repomapper | The configs: title, categories |
| [ingest.sh](ingest.sh) | people | Saves the account's public profile here as `profile.md` and `profile.json`; `--check` says whether it has moved |
| [snapshots/](snapshots/) | repomapper | The GitHub API snapshot (public repositories only) |

Rebuild it:

```bash
cd codephreak
../repomapper.py fetch Professor-Codephreak --out snapshots   # optional: a new snapshot
../repomapper.py build site.json
../repomapper.py serve site
```
