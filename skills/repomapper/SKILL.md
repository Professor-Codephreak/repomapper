---
name: repomapper
description: Map every repository of a GitHub organization or user with repomapper — snapshot it gently from the GitHub API (fetch), sort the repositories into categories (org config), and build a map for people (index.html, <org>.html, styled.css, app.js, server.js), machines (llms.txt, an XML catalogue, data/*.json) and programs (dapp.mjs), plus REPOMAP.md and a CSV per account. Use when the user asks to map, catalogue, inventory or document the repositories of a GitHub org or user, to build or update a "repo map" or llms.txt of repositories, to find forks whose upstream was deleted or blocked, or says "repomapper", "repo map", "map the org", "bankon.xml", "dapp.mjs". Worked examples: bankonme (frozen, 452 repos) and interplanetaryfilesystem (active, 77 repos).
---

# repomapper

repomapper lives at https://github.com/cryptoAGI/repomapper. Read its `USAGE.md` for the full reference;
this skill is the working procedure. Python standard library only; `fetch` needs an authenticated `gh`;
`serve` needs Node.

## Procedure

1. **Find or clone the tool.** Use an existing checkout if there is one; otherwise
   `gh repo clone cryptoAGI/repomapper`. Run it as `./repomapper.py <command>` from the checkout,
   or `python3 -m repomapper` with the checkout on `PYTHONPATH`.

2. **Work in a folder of its own** (e.g. `maps/`) holding `site.json`, one `<org>/repomapper.json`
   per account, `snapshots/` and the output `site/`. The checkout's `examples/` folder is the model.

3. **Fetch once, gently.** `repomapper fetch <owner> --out snapshots --pace 1.5`. About one call per
   100 repositories for REST, the same for GraphQL, plus one per repository GraphQL omits. Never loop
   fetches; never lower `--pace` below 1.0 without being asked. If the user has said to go slowly or not
   to trigger rate limits, use `--pace 2` and fetch one account per turn.

4. **Private repositories stay out.** `fetch` drops them unless `--include-private` is passed. Do not
   pass it for anything that will be published; say how many were left out, never their names.

5. **Configure.** `repomapper init <owner>` writes a starter config. Sort with `pattern` (regex on the
   lower-cased name, then the description) for large accounts and `repos` (exact names, checked first)
   for small ones or for corrections. Set `"describe": false` on a pattern that matches common words
   in descriptions (`tor` matches "repository"). Keep the category order meaningful: it is the display
   order and the matching order.

6. **Build and check.** `repomapper build site.json`. Read the summary line per account. Then check:
   - no repository fell into `default_category` by accident (list them from `data/<org>.json`);
   - the facts you will repeat (counts, first and last repository, blocked, deleted upstreams) match
     `llms.txt`, which is computed, never written by hand;
   - the pages render: `repomapper serve site` and open them, or a headless browser `--dump-dom` and
     count the tiles.

7. **Publish only where asked**, and only public data. Before linking a repository from a public page,
   check it is public (`gh api repos/<owner>/<name> --jq .visibility`): a link to a private repository
   is a 404 for readers.

## Rules

- **Facts come from the data.** Never write a count, date or "first/last" from memory: run the build
  and read `llms.txt` or `data/<org>.json`. Dates are the account's copy, not the upstream project;
  forks' push dates are inherited from upstream.
- **Frozen accounts are read-only.** A map of a frozen account lives outside it (e.g. a `cryptoAGI/<org>`
  repository); never commit into the mapped account itself unless the user asks.
- **Blocked is not deleted.** A repository that REST lists and GraphQL omits is checked once; GitHub
  either says it is blocked (with a date) or it is `hidden`. Report it as such, not as a lost upstream.
- **File extensions**: `dapp.mjs` is the production module; `app.js` stays a classic script because
  browsers refuse ES modules from `file://`; `server.js` is a plain Node script. Code that handles
  financial or sensitive data belongs in `.ts`/`.tsx` — repomapper handles only public metadata.
- **Snapshots are the record.** Commit them with the map so anyone can rebuild it offline.

## Files a build writes

`index.html` (hub) · `<org>.html` · `styled.css` · `app.js` · `server.js` · `dapp.mjs` · `llms.txt` ·
the XML catalogue (name and root element from `site.json`, e.g. `bankon.xml` / `<bankon>`) ·
`data/<org>.json` and `data/<org>.js` · `<org>/REPOMAP.md` · `<org>/<org>-repomap.csv`.

## Examples

```bash
cd examples
../repomapper.py build site.json        # offline: snapshots are included
../repomapper.py serve site             # http://127.0.0.1:8080/
python3 -m unittest discover -s ../tests
```

- **bankonme**: frozen since 2022-09-04; 452 repositories, 23 original, 58 forks whose upstream was
  deleted, `cgminer-binaries` blocked since 2016-03-07; sorted by patterns.
- **interplanetaryfilesystem**: active; 77 public repositories, 2 original, 13 forks whose upstream is
  archived; one private repository left out; sorted by exact lists.
