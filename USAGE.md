# Using repomapper

repomapper maps every repository of a GitHub or Hugging Face account. It works in two steps:

1. **fetch**: take a snapshot of the account from the GitHub or Hugging Face API, once, gently.
2. **build**: turn snapshots and configs into a map for people, machines and programs, offline, as often as you like.

The three examples below are real and included in this repository, snapshots and all:
[bankonme](https://github.com/bankonme), a frozen archive of 452 repositories from 2014–2022;
[interplanetaryfilesystem](https://github.com/interplanetaryfilesystem), an active IPFS development archive of 77; and
[PYTHAI](https://huggingface.co/PYTHAI) on Hugging Face, 25 models, 8 datasets and 7 Spaces.

- [Requirements](#requirements)
- [Quick start: the three examples](#quick-start-the-three-examples)
- [Example 1: bankonme](#example-1-bankonme)
- [Example 2: interplanetaryfilesystem](#example-2-interplanetaryfilesystem)
- [Example 3: PYTHAI on Hugging Face](#example-3-pythai-on-hugging-face)
- [Mapping your own account](#mapping-your-own-account)
- [Configs](#configs)
- [What a build writes](#what-a-build-writes)
- [Using the output](#using-the-output)
- [As a Python module](#as-a-python-module)
- [Fetching gently](#fetching-gently)

## Requirements

- Python 3.9 or later (tested with 3.12), standard library only.
- To **fetch from GitHub**: the [GitHub CLI](https://cli.github.com), logged in (`gh auth login`). GraphQL, which gives each fork's upstream, needs authentication.
- To **fetch from Hugging Face**: nothing more. Public repositories are read without logging in.
- To **serve** the result: Node 18 or later. Not needed to build, or to open the pages from disk.

Run repomapper from a checkout with `./repomapper.py <command>` or `python3 -m repomapper <command>`.

## Quick start: the three examples

The snapshots are already in `examples/snapshots/`, so this works offline:

```bash
cd examples
../repomapper.py build site.json
../repomapper.py serve site          # http://127.0.0.1:8080/
```

```
bankonme: 452 repositories, 23 original, 14 upstream deleted, 73 upstream archived, 1 blocked, 16 categories, frozen
interplanetaryfilesystem: 77 repositories, 2 original, 0 upstream deleted, 13 upstream archived, 0 blocked, 10 categories, active
PYTHAI: 40 repositories, 20 original, 0 upstream gone, 0 upstream archived, 0 blocked, 7 categories, active
built site: index.html, bankonme.html, interplanetaryfilesystem.html, PYTHAI.html, bankon.xml, llms.txt, dapp.mjs, server.js
```

`examples/site.json` names the maps and the shared files:

```json
{
  "title": "bankon repository maps",
  "xml": "bankon.xml",
  "xml_root": "bankon",
  "snapshots": "snapshots",
  "out": "site",
  "orgs": ["bankonme/repomapper.json", "interplanetaryfilesystem/repomapper.json", "PYTHAI/repomapper.json"]
}
```

## Example 1: bankonme

A frozen archive: 452 repositories, 2014-04-15 to 2022-09-04, gathered as the source library of bankonmeOS.

**Fetch** (73 API calls, about three minutes in casual mode):

```bash
../repomapper.py fetch bankonme --out snapshots
```
```
bankonme: Organization, 452 public repositories
bankonme: 452 repositories listed
bankonme: 58 forks of a repository that is gone: the original project remains for 44
bankonme: cgminer-binaries is blocked since 2016-03-07
bankonme: snapshot written to snapshots/bankonme (73 API calls)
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
(2022-09-04) the last; 14 forks have outlived their upstream. Another 44 were forked from a copy that is
gone, but the original project remains, and the map links to that.

## Example 2: interplanetaryfilesystem

An active archive: 77 public repositories from 2022-06-07 on, about IPFS and the distributed web.

**Fetch** (4 API calls):

```bash
../repomapper.py fetch interplanetaryfilesystem --out snapshots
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

## Example 3: PYTHAI on Hugging Face

An active account: 40 public repositories from 2026-09-02 on. Models, datasets and Spaces share one map.

**Fetch** (44 API calls, about a minute and a half in casual mode):

```bash
../repomapper.py fetch PYTHAI --host huggingface --out snapshots
```
```
PYTHAI: 25 models listed
PYTHAI: 8 datasets listed
PYTHAI: 7 spaces listed
PYTHAI: the Hub counts 8 spaces; 1 not in the public listing, left out
PYTHAI: 20 copies: 20 upstream found, 0 upstream gone or private, 0 whose card names no upstream
PYTHAI: snapshot written to snapshots/huggingface/PYTHAI (44 API calls)
```

**Forks.** The Hub keeps no record of them. repomapper takes a repository as a copy when its name says so (`fork`,
`mirror`, `copy`, `clone`, `duplicate`) or a Space has `duplicated_from`, then reads its card for a line such as
"fork of [owner/name](https://huggingface.co/owner/name)" and checks once that the upstream is still there. A copy whose
name and card say nothing is counted as original. `base_model` is kept as its own field, because it names what a model was
trained from: `granite-4.2-3b-fork` is a copy of `ibm-granite/granite-4.2-3b`, whose base is `ibm-granite/granite-4.1-3b-base`.

**Config**: [`examples/PYTHAI/repomapper.json`](examples/PYTHAI/repomapper.json) sets `"host": "huggingface"`. Its own
work is sorted by exact lists and its forks by pattern:

```json
{
  "org": "PYTHAI",
  "host": "huggingface",
  "categories": [
    { "name": "Agents & improvement loops", "repos": ["model/SAVANTE", "space/savante", "savante-loop", "jaimla-loop"] },
    { "name": "Forks: language & multimodal models", "pattern": "-fork$", "describe": false }
  ]
}
```

On the Hub a model, a dataset and a Space may share a name; write `model/name`, `dataset/name` or `space/name` to say which.

**Result**: 7 categories; 20 originals and 20 forks, every fork traced to its upstream.

## Mapping your own account

```bash
mkdir mymaps && cd mymaps
../repomapper.py fetch my-org --out snapshots          # snapshot (add --host huggingface for the Hub)
../repomapper.py init my-org                           # writes my-org/repomapper.json (same --host)
# edit my-org/repomapper.json: categories, intro, summary
cat > site.json <<'EOF'
{ "title": "My repository maps", "xml": "maps.xml", "orgs": ["my-org/repomapper.json"] }
EOF
../repomapper.py build site.json
../repomapper.py serve site
```

Build as often as you edit: only `fetch` uses the network.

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
| `theme` | | A stylesheet of your own, loaded after `styled.css` (written as `theme.css`) |
| `lead` | | A file of HTML shown under the hub's header |
| `orgs` | | The org configs, in menu order |

**Org config**:

| Key | Meaning |
|---|---|
| `org` | The account name, as fetched |
| `host` | `github` (default) or `huggingface` |
| `key` | The name of this map's files and its name in `dapp.mjs` (default: `org`). Needed only when two accounts on one site share a name |
| `status` | `frozen`, `active`, or `auto` (frozen when nothing was created in two years) |
| `summary` | One plain sentence for the hub card |
| `intro`, `footer` | HTML for the page's header and footer |
| `lead` | A file of HTML (relative to this config) shown under the page's header |
| `layout` | `board` adds tabs, accordion panels, sorting and a kit to drag tools into, above the tiles. Give each category a `group`: the tab it goes under |
| `source` | Where the map is kept, linked from the page, the XML and `llms.txt` |
| `notes` | Extra lines for this account in `llms.txt` |
| `categories` | In display order: `name`, and any of `pattern` (regex on the lower-cased name, then the description), `describe` (default `true`; `false` keeps the pattern off descriptions), `group` (its tab on a board), `repos` (exact names, checked first; on Hugging Face also `type/name`) |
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
| `board.js` | people | The board's script, when a map uses that layout |
| `gfx/repomapper-logo.svg` | people | The repomapper logo, shown in the footer |
| `dapp.mjs` | programs | ES module: `loadMap`, `loadAll`, `stats`, `repoURL`, `ORGS`, `SNAPSHOT` |
| `<org>/REPOMAP.md`, `<org>/<org>-repomap.csv` | people | The map as Markdown and as a spreadsheet |

Repository fields in the data: `n` name, `c` category, `d` description, `o` original, `u` upstream
`owner/name`, `l` language, `cr` created date, `ts` created time, `p` last push, `s` stars,
`b` date GitHub blocked it, `a` upstream archived, `v` the repository it was forked from when that one is gone (`u` is then
the original project), `w` an upstream that is gone. Hugging Face adds `t` type, `li` licence, `bm` base models,
`dl` downloads in the last 30 days, `g` gated, and `w`, the upstream a copy names that is gone or private (`true` when its
card names none); there `l` is the task or SDK, `s` is likes and `p` the last change.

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

## As a Python module

With the checkout on `PYTHONPATH`, the commands are also functions:

| Function | Does |
|---|---|
| `repomapper.fetch.fetch(owner, out="snapshots", include_private=False, pace=None, log=print, mode="casual")` | Snapshot a GitHub account; returns the snapshot's folder |
| `repomapper.hf.fetch(...)`, same arguments | Snapshot a Hugging Face account |
| `repomapper.build.build(site_path, out=None, log=print)` | Build a site; returns its folder |

`log` takes one line of text at a time: pass `lambda *a: None` for silence. A fetch that fails raises `RuntimeError`;
its subclass `repomapper.pace.Throttled` means the host asked for a longer wait than the mode allows.

The bottleneck works for any other API. Give it a function that makes one request and returns a `Reply`:

```python
from repomapper.pace import Bottleneck, Reply

neck = Bottleneck("casual")

def request():
    res = my_client.get("/things")
    return Reply(res.json(), res.status, throttled=res.status == 429)

things = neck.call("things", request).value      # "things" names the rate limit the call counts against
```

`Reply` also takes `remaining`, `limit`, `reset_in` and `retry_after` (in seconds) when the host gives them; the share
kept free needs the first three.

## Fetching gently

Calls are few. **GitHub**: one REST call per 100 repositories, one GraphQL call per 100, one per repository GraphQL leaves
out, one per fork whose parent is gone, and two for the account; bankonme's 452 repositories took 73. **Hugging Face**: one call per 100 models, datasets or
Spaces, one or two for the account, and two per copy (its card and its upstream).

Every call goes through one bottleneck, one at a time, never in parallel. `--mode` sets how hard it presses:

| Mode | Between calls | Rate limit left unspent | Retries | Longest wait |
|---|---:|---:|---:|---:|
| `casual` (default) | 2 s | 50% | 2 | 15 min |
| `intense` | 0.5 s | 20% | 4 | 1 h |
| `dangerous` | none | 0% | 5 | 1 h |

- **casual** suits nearly every account.
- **intense** is for a large account when nothing else is using the limit.
- **dangerous** spends the whole limit as fast as the host answers. Your other tools share that limit, and a host may
  restrict an account or address that calls this fast. It prints a warning when it starts.

The unspent share is read from the host's own rate limit headers. When a mode reaches it, the run waits for the limit to
reset, or stops if that is longer than the mode's longest wait. Every mode obeys `Retry-After`, `dangerous` included.
A run that stops writes no snapshot and leaves the earlier one as it was.

`--pace SECONDS` replaces the time between calls and keeps the rest of the mode. Snapshots are plain JSON, so commit them
and rebuild without the network.

**Private repositories** are left out on both hosts. `--include-private` keeps them; on Hugging Face it needs `HF_TOKEN`
in the environment, the only case in which a token is read or sent.
