# Using repomapper

repomapper maps every repository of a GitHub organization or user. It works in two steps:

1. **fetch**: take a snapshot of the account from the GitHub API, once, gently.
2. **build**: turn snapshots and configs into a map for people, machines and programs, offline, as often as you like.

The two examples below are real and included in this repository, snapshots and all:
[bankonme](https://github.com/bankonme), a frozen archive of 452 repositories from 2014–2022, and
[interplanetaryfilesystem](https://github.com/interplanetaryfilesystem), an active IPFS development archive of 77.

- [Requirements](#requirements)
- [Quick start: the two examples](#quick-start-the-two-examples)
- [Example 1: bankonme](#example-1-bankonme)
- [Example 2: interplanetaryfilesystem](#example-2-interplanetaryfilesystem)
- [Mapping your own account](#mapping-your-own-account)
- [Configs](#configs)
- [What a build writes](#what-a-build-writes)
- [Using the output](#using-the-output)
- [Fetching gently](#fetching-gently)

## Requirements

- Python 3.9 or later (tested with 3.12), standard library only.
- To **fetch**: the [GitHub CLI](https://cli.github.com), logged in (`gh auth login`). GraphQL, which gives each fork's upstream, needs authentication.
- To **serve** the result: Node 18 or later. Not needed to build, or to open the pages from disk.

Run repomapper from a checkout with `./repomapper.py <command>` or `python3 -m repomapper <command>`.

## Quick start: the two examples

The snapshots are already in `examples/snapshots/`, so this works offline:

```bash
cd examples
../repomapper.py build site.json
../repomapper.py serve site          # http://127.0.0.1:8080/
```

```
bankonme: 452 repositories, 23 original, 58 upstream deleted, 68 upstream archived, 1 blocked, 16 categories, frozen
interplanetaryfilesystem: 77 repositories, 2 original, 0 upstream deleted, 13 upstream archived, 0 blocked, 10 categories, active
built site: index.html, bankonme.html, interplanetaryfilesystem.html, bankon.xml, llms.txt, dapp.mjs, server.js
```

`examples/site.json` names both maps and the shared files:

```json
{
  "title": "bankon repository maps",
  "xml": "bankon.xml",
  "xml_root": "bankon",
  "snapshots": "snapshots",
  "out": "site",
  "orgs": ["bankonme/repomapper.json", "interplanetaryfilesystem/repomapper.json"]
}
```

## Example 1: bankonme

A frozen archive: 452 repositories, 2014-04-15 to 2022-09-04, gathered as the source library of bankonmeOS.

**Fetch** (about 13 API calls, 1.5 s apart):

```bash
../repomapper.py fetch bankonme --out snapshots --pace 1.5
```
```
bankonme: Organization, 452 public repositories
bankonme: 452 repositories listed
bankonme: cgminer-binaries is blocked since 2016-03-07
bankonme: snapshot written to snapshots/bankonme (13 API calls)
```

repomapper noticed on its own that `cgminer-binaries` is listed by the REST API but missing from GraphQL,
asked GitHub why, and recorded that GitHub has blocked it under its terms of service since 2016-03-07.

**Config**: [`examples/bankonme/repomapper.json`](examples/bankonme/repomapper.json) sorts the repositories
with **patterns**: regular expressions tried in order against each repository's name, then its description.

```json
{
  "org": "bankonme",
  "status": "frozen",
  "default_category": "General Dev Tools & Frameworks",
  "categories": [
    { "name": "bankonme Home", "repos": [".github.io"] },
    { "name": "Ripple / XRP Ledger", "pattern": "ripple|xrp|blobvault|validator|market-maker" },
    { "name": "Privacy, Tor, Anonymity & Encrypted Comms", "pattern": "(^|[-._])tor([-._2]|$)|torstatus|onion|…", "describe": false },
    { "name": "Bitcoin Wallets", "pattern": "wallet|electrum|multibit|…", "repos": ["coinomi-android", "coinpunk", "cold-storage", "…"] }
  ]
}
```

`"describe": false` keeps a pattern off descriptions: `tor` would otherwise match "reposi**tor**y".
`"repos"` pins exact names to a category, ahead of every pattern.

**Result**: 16 categories; `bitcoinz` (2014-04-15 16:55:44 UTC) is the first repository and `quorum`
(2022-09-04) the last; 58 forks have outlived their upstream.

## Example 2: interplanetaryfilesystem

An active archive: 77 public repositories from 2022-06-07 on, about IPFS and the distributed web.

**Fetch** (4 API calls):

```bash
../repomapper.py fetch interplanetaryfilesystem --out snapshots --pace 1.5
```
```
interplanetaryfilesystem: Organization, 77 public repositories
interplanetaryfilesystem: 77 repositories listed
interplanetaryfilesystem: 1 private left out
interplanetaryfilesystem: snapshot written to snapshots/interplanetaryfilesystem (4 API calls)
```

The account has one private repository. repomapper leaves private repositories out of the snapshot,
and so out of every map, unless you pass `--include-private`. It also maps only what the account itself
owns: for a user, GitHub would otherwise add repositories of other accounts the user collaborates on.

**Config**: [`examples/interplanetaryfilesystem/repomapper.json`](examples/interplanetaryfilesystem/repomapper.json)
sorts by **exact lists** only, which suits a small account you know well:

```json
{
  "org": "interplanetaryfilesystem",
  "status": "active",
  "default_category": "Other",
  "categories": [
    { "name": "DeltaVerse & PYTHAI lineage", "repos": [".github", "lightspeed", "deltasearch", "deltaverse", "persssist", "agregore-browser"] },
    { "name": "IPFS implementations & tools", "repos": ["helia", "ipfs-desktop", "ipfs-webui", "…"] },
    { "name": "ar.io & the permaweb", "repos": ["ar-io-sdk", "wayfinder"] }
  ]
}
```

With exact lists, a repository nobody listed falls to `default_category`; the tests check that none did.

**Result**: 10 categories; 2 originals (`.github`, `lightspeed`); 13 forks whose upstream is archived, drawn
as striped tiles; no deleted upstreams, so the page hides that filter.

## Mapping your own account

```bash
mkdir mymaps && cd mymaps
../repomapper.py fetch my-org --out snapshots          # snapshot
../repomapper.py init my-org                           # writes my-org/repomapper.json
# edit my-org/repomapper.json: categories, intro, summary
cat > site.json <<'EOF'
{ "title": "My repository maps", "xml": "maps.xml", "orgs": ["my-org/repomapper.json"] }
EOF
../repomapper.py build site.json
../repomapper.py serve site
```

Build as often as you edit: only `fetch` talks to GitHub.

## Configs

**Site config** (paths relative to it):

| Key | Default | Meaning |
|---|---|---|
| `title` | `Repository maps` | The hub's title and the menu's home link |
| `intro` | | HTML under the hub's title |
| `llms_summary` | | The summary line of `llms.txt` |
| `xml` | `repomap.xml` | File name of the XML catalogue |
| `xml_root` | `repomap` | Root element of the XML catalogue |
| `snapshots` | `snapshots` | Where `fetch` wrote the snapshots |
| `out` | `site` | Output folder (`build --out` overrides it) |
| `orgs` | | The org configs, in menu order |

**Org config**:

| Key | Meaning |
|---|---|
| `org` | The GitHub login, as fetched |
| `status` | `frozen`, `active`, or `auto` (frozen when nothing was created in two years) |
| `summary` | One plain sentence for the hub card |
| `intro`, `footer` | HTML for the page's header and footer |
| `source` | Where the map is kept, linked from the page, the XML and `llms.txt` |
| `notes` | Extra lines for this account in `llms.txt` |
| `categories` | In display order: `name`, and any of `pattern` (regex on the lower-cased name, then the description), `describe` (default `true`; `false` keeps the pattern off descriptions), `repos` (exact names, checked first) |
| `default_category` | Where an unmatched repository goes (default `Other`) |

## What a build writes

| File | For | What it is |
|---|---|---|
| `index.html` | people | The hub: one card per account with figures and every tile |
| `<org>.html` | people | One map: tiles by category, and a searchable, sortable catalogue |
| `styled.css` | people | The one stylesheet, light and dark |
| `app.js` | people | The page script. A classic script, so pages also open from disk |
| `server.js` | people | A small pure-Node static server: `node server.js` |
| `llms.txt` | machines | The historical reference, in the [llms.txt](https://llmstxt.org) format |
| `<xml>` | machines | Every catalogue as XML |
| `data/<org>.json` | machines | One object per repository |
| `data/<org>.js` | the pages | The same data as a script, for `file://` |
| `dapp.mjs` | programs | ES module: `loadMap`, `loadAll`, `stats`, `ORGS`, `SNAPSHOT` |
| `<org>/REPOMAP.md`, `<org>/<org>-repomap.csv` | people | The map as Markdown and as a spreadsheet |

Repository fields in the data: `n` name, `c` category, `d` description, `o` original, `u` upstream
`owner/name`, `l` language, `cr` created date, `ts` created time, `p` last push, `s` stars,
`b` date GitHub blocked it, `a` upstream archived.

## Using the output

**View** it: open `index.html` from disk, or `node server.js` in the folder (or `repomapper serve <folder>`).
`PORT` and `HOST` change where it listens; the default is `127.0.0.1:8080`.

**Program** against it, in a browser served over http or in Node:

```js
import { loadMap, stats } from './dapp.mjs';
const { meta, repos } = await loadMap('interplanetaryfilesystem');
console.log(meta.status, stats(repos));   // active { repositories: 77, original: 2, ... }
```

**Feed** it to machines: point them at `llms.txt` first; it names every other file.

## Fetching gently

`fetch` makes one REST call per 100 repositories, one GraphQL call per 100, one call per repository GraphQL
leaves out, and two for the account: bankonme's 452 repositories took 13 calls. Calls are spaced by `--pace`
seconds (default 1.0). Snapshots are plain JSON, so commit them and rebuild without the network.
