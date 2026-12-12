"""Build repository maps from snapshots and configs, for accounts on GitHub and on Hugging Face.

A site config (JSON) names the maps to build:
  {"title": "...", "intro": "...", "xml": "maps.xml", "snapshots": "snapshots", "out": "site",
   "orgs": ["bankonme/repomapper.json", ...]}
Each org config (JSON) says how to read one owner:
  {"org": "bankonme", "status": "frozen"|"active"|"auto", "summary": "...", "intro": "<html>", "footer": "<html>",
   "source": "https://...", "notes": ["..."], "default_category": "Other",
   "categories": [{"name": "...", "pattern": "regex", "describe": true, "repos": ["exact-name", ...]}]}
A Hugging Face account adds "host": "huggingface"; its "repos" may say "space/name" where a model, dataset and Space
share a name, and "key" renames its files when a GitHub account of the same name is on the same site.
Paths in a site config are relative to that file.

Output, in <out>/:
  index.html, <org>.html, styled.css, app.js, dapp.mjs, server.js   the maps for people (and a viewer)
  <xml>, llms.txt                                                   the maps for machines
  data/<org>.json, data/<org>.js                                    the data (json; js for file://)
  <org>/REPOMAP.md, <org>/<org>-repomap.csv                         the map as Markdown and CSV
"""
import collections, csv, datetime, html, json, os, re, shutil
import xml.etree.ElementTree as ET

GH = "https://github.com/"
HOSTS = {
    "github": {"name": "GitHub", "site": "github.com", "base": GH, "lang": "Language", "langs": "languages",
               "api": "GitHub REST and GraphQL APIs"},
    "huggingface": {"name": "Hugging Face", "site": "huggingface.co", "base": "https://huggingface.co/",
                    "lang": "Task or SDK", "langs": "tasks and SDKs", "api": "Hugging Face Hub API"},
}
PREFIX = {"dataset": "datasets/", "space": "spaces/"}  # a model's address has no prefix
HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATES = os.path.join(HERE, "templates")


def repo_url(cfg, r):
    return f"{HOSTS[cfg['host']]['base']}{PREFIX.get(r.get('t'), '')}{cfg['org']}/{r['n']}"


def hosts_of(cfgs):
    """The hosts a site draws on, e.g. "GitHub and Hugging Face"."""
    return " and ".join(h["name"] for k, h in HOSTS.items() if any(c["host"] == k for c in cfgs))


# ---------------------------------------------------------------- reading
def load_json(p):
    with open(p) as f:
        return json.load(f)


def categorizer(cfg):
    cats = cfg.get("categories", [])
    default = cfg.get("default_category", "Other")
    exact = {}
    for c in cats:
        for n in c.get("repos", []):
            if n in exact and exact[n] != c["name"]:
                raise ValueError(f"{n} is listed in two categories: {exact[n]}, {c['name']}")
            exact[n] = c["name"]
    rules = [(c["name"], re.compile(c["pattern"]), c.get("describe", True)) for c in cats if c.get("pattern")]

    def cat(name, desc, kind=""):
        if f"{kind}/{name}" in exact:
            return exact[f"{kind}/{name}"]
        if name in exact:
            return exact[name]
        low = name.lower()
        for c, rx, _ in rules:
            if rx.search(low):
                return c
        d = (desc or "").lower()
        for c, rx, use in rules:
            if use and rx.search(d):
                return c
        return default

    order = [c["name"] for c in cats]
    if default not in order:
        order.append(default)
    return cat, order


def hf_records(snapdir, cfg):
    """Hugging Face: the same fields as GitHub's, plus t type, li licence, bm base models, dl downloads, g gated."""
    repos = load_json(os.path.join(snapdir, "repos.json"))
    graph = {(g["type"], g["name"]): g for g in load_json(os.path.join(snapdir, "graph.json"))}
    cat, order = categorizer(cfg)
    out = []
    for r in repos:
        g = graph.get((r["type"], r["name"]))
        desc = r["description"]
        if not desc and r["type"] == "model" and (r["task"] or r["base_model"]):  # the Hub has no model descriptions: say what the listing knows
            desc = f"{(r['task'] or 'model').replace('-', ' ')}{' model' if r['task'] else ''}"
            desc = desc[0].upper() + desc[1:] + (f"; base model {', '.join(r['base_model'])}" if r["base_model"] else "")
        x = {"n": r["name"], "c": cat(r["name"], desc, r["type"]), "d": desc, "o": g is None,
             "u": g["parent"] if g and g["parent_status"] == "found" else "", "l": r["task"] or r["sdk"],
             "cr": r["created_at"][:10], "ts": r["created_at"][:19] + "Z", "p": (r["modified_at"] or "")[:10],
             "s": r["likes"], "t": r["type"], "li": r["license"], "bm": r["base_model"]}
        if g and not x["u"]:
            x["w"] = g["parent"] or True  # no link: the upstream is gone or private, or the card names none
        if r["downloads"] is not None:
            x["dl"] = r["downloads"]
        if r["gated"]:
            x["g"] = True
        out.append(x)
    out.sort(key=lambda x: (order.index(x["c"]), x["n"].lower(), x["t"]))
    return out, [c for c in order if any(x["c"] == c for x in out)]


def records(snapdir, cfg):
    if cfg["host"] == "huggingface":
        return hf_records(snapdir, cfg)
    repos = load_json(os.path.join(snapdir, "repos.json"))
    graph = {g["name"]: g for g in load_json(os.path.join(snapdir, "graph.json"))}
    hidden = {h["name"]: h for h in load_json(os.path.join(snapdir, "hidden.json"))}
    cat, order = categorizer(cfg)
    out = []
    for r in repos:
        g = graph.get(r["name"], {})
        h = hidden.get(r["name"], {})
        x = {"n": r["name"], "c": cat(r["name"], r.get("description")), "d": " ".join((r.get("description") or "").split()),
             "o": not r["fork"], "u": g.get("parent", ""), "l": r.get("language") or "",
             "cr": r["created_at"][:10], "ts": r["created_at"], "p": (r.get("pushed_at") or "")[:10],
             "s": r.get("stargazers_count", 0)}
        if h.get("status") == "blocked":
            x["b"] = h.get("since") or True
        if g.get("parent_archived"):
            x["a"] = True
        if g.get("via"):
            x["v"] = g["via"]
        if g.get("lost"):
            x["w"] = g["lost"]
        out.append(x)
    out.sort(key=lambda x: (order.index(x["c"]), x["n"].lower()))
    used = [c for c in order if any(x["c"] == c for x in out)]
    return out, used


def stats(rs):
    orig = [r for r in rs if r["o"]]
    blocked = [r for r in rs if r.get("b")]
    gone = [r for r in rs if not r["o"] and not r["u"] and not r.get("b") and r.get("w") is not True]
    arch = [r for r in rs if r.get("a")]
    by_ts = sorted(rs, key=lambda r: r["ts"])
    return dict(orig=orig, blocked=blocked, gone=gone, arch=arch, first=by_ts[0], last=by_ts[-1],
                years=collections.Counter(r["cr"][:4] for r in rs),
                days=collections.Counter(r["cr"] for r in rs).most_common(3),
                cats=collections.Counter(r["c"] for r in rs))


# ---------------------------------------------------------------- pages
FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com">\n'
         '<link href="https://fonts.googleapis.com/css2?family=Outfit:wght@500;600&family=Inter:wght@400;500;600&display=swap" rel="stylesheet">')
STACK = ("<script>new MutationObserver(()=>{for(const c of document.querySelectorAll('.stack td:not([data-l])')){let i=0,p=c;"
         "while(p=p.previousElementSibling)i+=p.colSpan;c.dataset.l=c.closest('table').rows[0].cells[i]?.textContent"
         ".replace(/[↑↓]/g,'').trim()||''}}).observe(document,{childList:true,subtree:true})</script>")
esc = html.escape
BOARD = ('<section class="band" id="tools"><div class="in">\n<h2>The tools</h2>\n'
         '<div id="board"></div>\n</div></section>\n')
BOARD_JS = '\n<script src="board.js"></script>'
THEME = '\n<link rel="stylesheet" href="theme.css">'
LOGO = ('<a class="made" href="https://github.com/cryptoAGI/repomapper"><img src="gfx/repomapper-logo.svg" alt="repomapper" '
        'width="210" height="135" loading="lazy"></a>')


def head(title, search, xmlname, body_attr="", theme=False):
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title>
<meta name="claude:search" content="{esc(search)}">
<meta name="generator" content="repomapper">
<link rel="alternate" type="text/plain" href="llms.txt" title="llms.txt">
<link rel="alternate" type="application/xml" href="{esc(xmlname)}" title="{esc(xmlname)}">
{FONTS}
<link rel="stylesheet" href="styled.css">{THEME if theme else ""}
{STACK}</head>
<body id="top"{body_attr}>
"""


def menu(site, here, orgs):
    items = [("index.html", "Maps")] + [(f"{o}.html", o) for o in orgs]
    if here != "index":
        items += [("#stacks", "Stacks"), ("#catalogue", "Catalogue")]
    items += [("llms.txt", "llms.txt"), (site["xml"], site["xml"]), ("dapp.mjs", "dapp.mjs")]
    links = "".join(
        f'<a href="{esc(h)}"' + (' aria-current="page"' if h == f"{here}.html" else "")
        + (' class="mono"' if t.endswith((".txt", ".xml", ".mjs")) else "") + f">{esc(t)}</a>" for h, t in items)
    return (f'<nav class="menu" aria-label="Maps, sections and files">\n<a class="home" href="index.html">{esc(site["title"])}</a>\n'
            f'<div class="links">{links}</div>\n</nav>\n')


def org_page(site, cfg, rs, orgs, snapshot):
    org, key, host = cfg["org"], cfg["key"], HOSTS[cfg["host"]]
    hf = cfg["host"] == "huggingface"
    board = cfg.get("layout") == "board"
    s = stats(rs)
    status = cfg["_status"]
    yrs = f"{s['first']['cr'][:4]} to {s['last']['cr'][:4]}"
    search = (f"A searchable map of every public repository in the {org} {host['name']} account, {len(rs)} repos from {yrs}"
              f"{', frozen since' if status == 'frozen' else ''}. Tiles grouped by category sit above a filterable "
              f"catalogue with descriptions, upstream forks, {host['langs']} and links, like a library catalogue.")
    intro = cfg.get("intro") or (f'Every public repository in <a href="{host['base']}{esc(org)}">{host['site']}/{esc(org)}</a>. '
                                 "Tiles are repositories; orange tiles are its own.")
    footer = cfg.get("footer") or f'Source: <a href="{host['base']}{esc(org)}">{host['site']}/{esc(org)}</a>.'
    state = (f"Frozen: no new repositories since {s['last']['cr']}." if status == "frozen"
             else "Active: the account still grows; this map is a snapshot.")
    return head(f"{org} repo map", search, site["xml"], f' data-org="{esc(key)}"', bool(site.get("theme"))) + f"""<header class="band hero"><div class="in">
{menu(site, key, orgs)}<h1>{esc(org)}: {len(rs)} repositories, mapped</h1>
<p>{intro}</p>
<div class="figs" id="figs"></div>
</div></header>
{cfg["_lead"]}{BOARD if board else ""}<section class="band" id="stacks"><div class="in">
<h2>The stacks</h2>
<div class="key"><span><s class="o"></s>Original</span><span><s></s>Fork, upstream on {host['name']}</span><span id="key-a"><s class="a"></s>Fork, upstream archived</span><span id="key-g"><s class="g"></s>Fork, {"upstream gone, private or not named" if hf else "upstream deleted or blocked"}</span><span>Click a category to filter the catalogue below.</span></div>
<div class="map" id="map"><p class="empty">Loading the repository list…</p></div>
</div></section>
<section class="band" id="catalogue" style="padding-top:0"><div class="in">
<h2>Catalogue</h2>
<div class="tools">
<input id="q" type="search" placeholder="Search name, description, upstream or {"task" if hf else "language"}" aria-label="Search repositories">
<select id="cat" aria-label="Category"><option value="">All categories</option></select>
<select id="lang" aria-label="{host['lang']}"><option value="">All {host['langs']}</option></select>
<button id="orig" type="button" aria-pressed="false">Originals only</button>
<button id="gone" type="button" aria-pressed="false">Upstream {"gone or not named" if hf else "deleted"}</button>
</div>
<div id="count"></div>
<table class="stack"><thead><tr><th data-k="n">Repository</th><th data-k="d">Description</th><th data-k="u">Forked from</th><th data-k="l">{host['lang']}</th><th data-k="cr" aria-sort="descending">Created</th></tr></thead><tbody id="rows"></tbody></table>
</div></section>
<footer class="band"><div class="in">{LOGO}{footer}<br>{state} Snapshot of the {host['name']} API taken {snapshot}. Data: <a href="data/{esc(key)}.json">data/{esc(key)}.json</a> · <a href="{esc(site['xml'])}">{esc(site['xml'])}</a> · <a href="llms.txt">llms.txt</a>. Made with repomapper.</div></footer>
<div id="tip" role="tooltip"></div>
<script src="data/{esc(key)}.js"></script>
<script src="app.js"></script>{BOARD_JS if board else ""}
</body>
</html>
"""


def hub_page(site, cfgs, snapshot):
    orgs = [c["key"] for c in cfgs]
    cards = "\n".join(f"""<article class="card" data-org="{esc(c['key'])}">
<h2><a href="{esc(c['key'])}.html">{esc(c['org'])}</a><span class="status {c['_status']}">{c['_status']}</span>{'<span class="status host">Hugging Face</span>' if c['host'] == 'huggingface' else ''}</h2>
<p>{esc(c.get('summary', ''))}</p>
<div class="figs"></div>
<div class="tiles" aria-hidden="true"></div>
<a class="go" href="{esc(c['key'])}.html">Open the {esc(c['org'])} map →</a>
</article>""" for c in cfgs)
    scripts = "".join(f'<script src="data/{esc(o)}.js"></script>\n' for o in orgs)
    search = (f"The hub of {site['title']}: repository maps of " + ", ".join(orgs) + ". Each map shows one tile per "
              "repository by category and a searchable catalogue, with llms.txt, an XML catalogue and an ES module.")
    return head(site["title"], search, site["xml"], theme=bool(site.get("theme"))) + f"""<header class="band hero"><div class="in">
{menu(site, 'index', orgs)}<h1>{esc(site['title'])}</h1>
<p>{site.get('intro', '')}</p>
</div></header>
{site["_lead"]}<section class="band"><div class="in">
<div class="cards">
{cards}
</div>
</div></section>
<section class="band" style="padding-top:0"><div class="in">
<h2>For machines and programs</h2>
<ul class="files">
<li><a href="llms.txt"><code>llms.txt</code></a><span>The historical reference for machines: key facts, timelines, categories and originals</span></li>
<li><a href="{esc(site['xml'])}"><code>{esc(site['xml'])}</code></a><span>Every catalogue as XML, one &lt;repository&gt; per repository</span></li>
<li><a href="dapp.mjs"><code>dapp.mjs</code></a><span>An ES module that loads any map in a browser or in Node</span></li>
<li><a href="data/{esc(orgs[0])}.json"><code>data/*.json</code></a><span>Each account's repositories, one JSON object per line</span></li>
</ul>
<pre class="use"><code>import {{ loadMap, stats }} from './dapp.mjs';
const {{ repos }} = await loadMap('{esc(orgs[0])}');
console.log(stats(repos));</code></pre>
</div></section>
<footer class="band"><div class="in">{LOGO}Snapshot of the {hosts_of(cfgs)} API{"s" if " and " in hosts_of(cfgs) else ""} taken {snapshot}. View locally with <code>node server.js</code>. Made with repomapper.</div></footer>
{scripts}<script src="app.js"></script>
</body>
</html>
"""


# ---------------------------------------------------------------- machines
def write_xml(path, site, cfgs, data, snapshot):
    root = ET.Element(site.get("xml_root", "repomap"), {"snapshot": snapshot, "generator": "repomapper",
                                                         "source": "; ".join(h["api"] for k, h in HOSTS.items()
                                                                             if any(c["host"] == k for c in cfgs))})
    for cfg in cfgs:
        org, rs = cfg["org"], data[cfg["key"]]
        s = stats(rs)
        a = {"login": org, "host": cfg["host"], "url": HOSTS[cfg["host"]]["base"] + org, "status": cfg["_status"], "repositories": str(len(rs)),
             "original": str(len(s["orig"])), "forks": str(len(rs) - len(s["orig"])),
             "upstream-deleted": str(len(s["gone"])), "upstream-archived": str(len(s["arch"])),
             "blocked": str(len(s["blocked"])), "first": s["first"]["ts"], "last": s["last"]["ts"],
             "page": f"{cfg['key']}.html"}
        if cfg.get("_created"):
            a["created"] = cfg["_created"]
        if cfg["_status"] == "frozen":
            a["frozen-since"] = s["last"]["cr"]
        if cfg.get("source"):
            a["map"] = cfg["source"]
        oe = ET.SubElement(root, "organization", a)
        if cfg.get("_description"):
            ET.SubElement(oe, "description").text = cfg["_description"]
        ce = ET.SubElement(oe, "categories")
        for c, n in s["cats"].most_common():
            ET.SubElement(ce, "category", {"name": c, "repositories": str(n)})
        for r in rs:
            ra = {"name": r["n"], "url": repo_url(cfg, r), "category": r["c"],
                  "kind": "original" if r["o"] else "fork", "created": r["ts"]}
            if r["u"]:
                ra.update({"upstream": r["u"], "upstream-url": HOSTS[cfg["host"]]["base"] + r["u"]})
            elif not r["o"]:
                ra["upstream"] = ("not named" if r["w"] is True else f"gone or private: {r['w']}") if r.get("w") \
                    else ("blocked" if r.get("b") else "deleted")
            if r.get("b") and r["b"] is not True:
                ra["blocked-since"] = r["b"]
            if r.get("a"):
                ra["upstream-archived"] = "true"
            if r.get("v"):
                ra["forked-from-gone"] = r["v"]
            if r["l"]:
                ra["task-or-sdk" if r.get("t") else "language"] = r["l"]
            if r.get("t"):
                ra["type"] = r["t"]
                if r["li"]:
                    ra["licence"] = r["li"]
                if r["bm"]:
                    ra["base-model"] = " ".join(r["bm"])
            re_ = ET.SubElement(oe, "repository", ra)
            if r["d"]:
                ET.SubElement(re_, "description").text = r["d"]
    ET.indent(root)
    text = '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(root, encoding="unicode") + "\n"
    ET.fromstring(text.split("\n", 1)[1])
    with open(path, "w") as f:
        f.write(text)


def link(cfg, r):
    return f"- [{r['n']}]({repo_url(cfg, r)}): {r['t'] + ', ' if r.get('t') else ''}{r['d'] or 'no description'} (created {r['cr']})"


HF_FIELDS = ("; for Hugging Face also t type (model, dataset or space), l task or SDK, s likes, dl downloads in the last 30 days, "
             "li licence, bm base models (what a model was trained from, not what it was copied from), g gated, "
             "w true when a copy's card names no upstream")


def write_llms(path, site, cfgs, data, snapshot):
    o = [f"# {site['title']}\n",
         "> " + (site.get("llms_summary") or f"Repository maps of {', '.join(c['org'] for c in cfgs)}, read from the {hosts_of(cfgs)} API.")
         + f" Snapshot taken {snapshot}.\n",
         "This file is a historical reference for machines, generated by repomapper. Every number is computed from the "
         "data files below. Dates are UTC creation dates of each account's copy, not of the upstream project.\n",
         "## Files\n",
         f"- [{site['xml']}]({site['xml']}): every catalogue as XML, one <repository> per repository",
         "- [dapp.mjs](dapp.mjs): ES module; `import { loadMap, ORGS } from './dapp.mjs'` then "
         f"`await loadMap('{cfgs[0]['key']}')` returns {{ meta, repos }} in browsers and in Node",
         "- " + ", ".join(f"[data/{c['key']}.json](data/{c['key']}.json)" for c in cfgs)
         + ": one object per repository. Fields: n name, c category, d description, o original (true) or fork, "
           "u upstream owner/name (empty when deleted or blocked), l language, cr created date, ts created time, "
           "p last push (inherited from upstream for forks), s stars, b date GitHub blocked it, a upstream archived, v the repository it was forked from when that one is gone "
           "(u is then the original project), w an upstream that is gone or private"
         + (HF_FIELDS if any(c["host"] == "huggingface" for c in cfgs) else ""),
         "- [index.html](index.html)" + "".join(f", [{c['key']}.html]({c['key']}.html)" for c in cfgs) + ": the maps for people\n"]
    for cfg in cfgs:
        org, rs = cfg["org"], data[cfg["key"]]
        s = stats(rs)
        f, l = s["first"], s["last"]
        o.append(f"## {org}\n")
        o.append(f"- Account: {HOSTS[cfg['host']]['base']}{org}" + (f" ({cfg['_description']})" if cfg.get("_description") else "")
                 + (f", created {cfg['_created']}" if cfg.get("_created") else ""))
        o.append("- Status: " + (f"frozen since {l['cr']}; read-only history" if cfg["_status"] == "frozen"
                                 else f"active; latest repository created {l['cr']}"))
        o.append(f"- Repositories: {len(rs)} ({len(s['orig'])} original, {len(rs) - len(s['orig'])} forks)")
        if cfg["host"] == "huggingface":
            o.append(f"- Types: {types(rs)}")
        o.append(f"- First repository: {f['n']}, {f['ts'].replace('T', ' ').replace('Z', ' UTC')}")
        o.append(f"- Last repository: {l['n']}, {l['ts'].replace('T', ' ').replace('Z', ' UTC')}")
        o.append("- Created per year: " + ", ".join(f"{y} {n}" for y, n in sorted(s["years"].items())))
        o.append("- Busiest days: " + "; ".join(f"{d} ({n})" for d, n in s["days"]))
        if s["gone"]:
            o.append(f"- Forks whose upstream {'is gone from Hugging Face or private' if cfg['host'] == 'huggingface' else 'was deleted from GitHub'}: {len(s['gone'])} (the copy here may be the last public one)")
        if s["arch"]:
            o.append(f"- Forks whose upstream is archived: {len(s['arch'])}")
        for r in s["blocked"]:
            o.append(f"- Blocked by GitHub: {r['n']}" + (f" since {r['b']}" if r["b"] is not True else "")
                     + "; it cannot be opened and its upstream cannot be read")
        if cfg.get("source"):
            o.append(f"- Full map and raw data: {cfg['source']}")
        o += [f"- {n}" for n in cfg.get("notes", [])]
        o.append("\nCategories:\n")
        o += [f"- {c}: {n}" for c, n in s["cats"].most_common()]
        o.append(f"\nOriginal repositories ({len(s['orig'])}):\n")
        o += [link(cfg, r) for r in sorted(s["orig"], key=lambda r: r["n"].lower())]
        if s["gone"]:
            o.append(f"\nForks whose upstream was deleted ({len(s['gone'])}):\n")
            o += [link(cfg, r) for r in sorted(s["gone"], key=lambda r: r["n"].lower())]
        o.append("")
    if any(c.get("source") for c in cfgs):
        o.append("## Optional\n")
        o += [f"- [{c['org']} repository map]({c['source']})" for c in cfgs if c.get("source")]
    with open(path, "w") as f:
        f.write("\n".join(o) + "\n")


def types(rs):
    n = collections.Counter(r["t"] for r in rs)
    return ", ".join(f"{n[t]} {t}{'s' if n[t] != 1 else ''}" for t in ("model", "dataset", "space") if n[t])


def groups(cfg, order):
    """The board's tabs: the categories in use, under the "group" each one names."""
    of = {c["name"]: c.get("group", "More") for c in cfg.get("categories", [])}
    out = {}
    for c in order:
        out.setdefault(of.get(c, "More"), []).append(c)
    return [{"name": g, "categories": cs} for g, cs in out.items()]


def anchor(t):
    return re.sub(r"[^a-z0-9 -]", "", t.lower()).replace(" ", "-")


def write_repomap(folder, cfg, rs, order, snapshot):
    org, host = cfg["org"], HOSTS[cfg["host"]]
    hf = cfg["host"] == "huggingface"
    name = lambda r: f"[{r['n']}]({repo_url(cfg, r)})" + (f" ({r['t']})" if hf else "")
    s = stats(rs)
    os.makedirs(folder, exist_ok=True)
    rows = [{"name": r["n"], "category": r["c"], "description": r["d"], "url": repo_url(cfg, r),
             "fork": "original" if r["o"] else "fork", "upstream": r["u"],
             "note": ("blocked by GitHub" + (f" since {r['b']}" if r["b"] is not True else "")) if r.get("b")
             else ("upstream archived" if r.get("a") else ""),
             **({"type": r["t"], "task or sdk": r["l"], "licence": r["li"], "base model": " ".join(r["bm"]),
                 "created": r["cr"], "modified": r["p"], "likes": r["s"], "downloads": r.get("dl", "")} if hf else
                {"language": r["l"], "created": r["cr"], "pushed": r["p"], "stars": r["s"]})} for r in rs]
    with open(os.path.join(folder, f"{cfg['key']}-repomap.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    cell = lambda t: (t or "—").replace("|", "\\|")
    status = (f"frozen since {s['last']['cr']}" if cfg["_status"] == "frozen" else f"active; latest repository {s['last']['cr']}")
    o = [f"# {org} — Complete Repository Map\n"]
    if cfg.get("_description"):
        o.append(f"> *{cfg['_description']}*\n")
    o.append(f"**Source:** [{host['site']}/{org}]({host['base']}{org})" + (f" · **This map:** [{cfg['source'].replace('https://', '')}]({cfg['source']})" if cfg.get("source") else "") + "\n")
    o.append(f"**{len(rs)} public repositories**: {len(s['orig'])} original, {len(rs) - len(s['orig'])} forks"
             + (f" ({types(rs)})" if hf else "")
             + (f", {len(s['gone'])} whose upstream {'is gone or private' if hf else 'was deleted'}" if s["gone"] else "")
             + (f", {len(s['arch'])} whose upstream is archived" if s["arch"] else "")
             + (f", {len(s['blocked'])} blocked by GitHub" if s["blocked"] else "")
             + f". Created {s['first']['cr']} → {s['last']['cr']}; {status}. Snapshot taken {snapshot}.\n")
    o.append("Every repository name links to its copy here; every *Forked from* entry links to the upstream project.\n")
    o.append("## Index\n\n| Category | Repos |\n|---|---:|")
    o += [f"| [{c}](#{anchor(c)}) | {s['cats'][c]} |" for c in order]
    o.append(f"| [Original repositories](#original-repositories) | {len(s['orig'])} |")
    if s["gone"]:
        o.append(f"| [Forks that outlived their upstream](#forks-that-outlived-their-upstream) | {len(s['gone'])} |")
    o.append(f"\n## Original repositories\n\n| Repository | Description | {host['lang']} | Created |\n|---|---|---|---|")
    o += [f"| {name(r)} | {cell(r['d'])} | {cell(r['l'])} | {r['cr']} |" for r in sorted(s["orig"], key=lambda r: r["n"].lower())]
    o.append("\n[↑ Back to index](#index)\n")
    if s["gone"]:
        o.append(f"## Forks that outlived their upstream\n\nThe project these were forked from is no longer {"public on Hugging Face" if hf else "on GitHub"}, so the copy here may be the last public one.\n")
        o.append(f"| Repository | Description | {host['lang']} | Created |\n|---|---|---|---|")
        o += [f"| {name(r)} | {cell(r['d'])} | {cell(r['l'])} | {r['cr']} |" for r in sorted(s["gone"], key=lambda r: r["n"].lower())]
        o.append("\n[↑ Back to index](#index)\n")
    if s["blocked"]:
        o.append("### Blocked by GitHub\n")
        o += [f"- [{r['n']}]({repo_url(cfg, r)}): {r['d'] or 'no description'}. Created {r['cr']}; blocked by GitHub"
              + (f" since {r['b']}" if r["b"] is not True else "") + ". It cannot be opened, so its upstream cannot be read." for r in s["blocked"]]
        o.append("\n[↑ Back to index](#index)\n")
    for c in order:
        sub = [r for r in rs if r["c"] == c]
        o.append(f"## {c}\n\n*{len(sub)} repositories*\n\n| Repository | Description | Forked from | {"Task or SDK" if hf else "Lang"} | Created |\n|---|---|---|---|---|")
        for r in sub:
            if r["u"]:
                up = f"[{r['u']}]({host['base']}{r['u']})" + (" (archived)" if r.get("a") else "") + (f", via {r['v']} (gone)" if r.get("v") else "")
            elif r.get("w"):
                up = "not named on its card" if r["w"] is True else f"{r['w']} (gone or private)"
            else:
                up = "**original**" if r["o"] else ("blocked by GitHub" if r.get("b") else "upstream deleted")
            o.append(f"| {name(r)} | {cell(r['d'])} | {up} | {cell(r['l'])} | {r['cr']} |")
        o.append("\n[↑ Back to index](#index)\n")
    o.append(f"---\n\nGenerated by repomapper from a {host['name']} API snapshot taken {snapshot}.")
    with open(os.path.join(folder, "REPOMAP.md"), "w") as f:
        f.write("\n".join(o) + "\n")


# ---------------------------------------------------------------- build
def build(site_path, out=None, log=print):
    base = os.path.dirname(os.path.abspath(site_path))
    site = load_json(site_path)
    site.setdefault("title", "Repository maps")
    site.setdefault("xml", "repomap.xml")
    snaps = os.path.join(base, site.get("snapshots", "snapshots"))
    out = os.path.abspath(out or os.path.join(base, site.get("out", "site")))
    os.makedirs(os.path.join(out, "data"), exist_ok=True)

    def lead(folder, cfg):
        """The HTML a config's "lead" file holds, shown under the page's header."""
        if not cfg.get("lead"):
            return ""
        with open(os.path.join(folder, cfg["lead"])) as f:
            return f.read().rstrip() + "\n"

    site["_lead"] = lead(base, site)
    cfgs, data, orders, taken = [], {}, {}, []
    for rel in site["orgs"]:
        cfg = load_json(os.path.join(base, rel))
        cfg["_lead"] = lead(os.path.dirname(os.path.join(base, rel)), cfg)
        org = cfg["org"]
        key = cfg.setdefault("key", org)
        if cfg.setdefault("host", "github") not in HOSTS:
            raise SystemExit(f"{rel}: unknown host {cfg['host']}; known: {', '.join(HOSTS)}")
        if key.lower() in (k.lower() for k in data):
            raise SystemExit(f"{rel}: another map already uses {key}: give this one a \"key\" of its own")
        hf = cfg["host"] == "huggingface"
        sd = os.path.join(snaps, "huggingface", org) if hf else os.path.join(snaps, org)
        if not os.path.isdir(sd):
            raise SystemExit(f"no snapshot for {org} in {snaps}: run  repomapper fetch {org}"
                             f"{' --host huggingface' if hf else ''} --out {snaps}")
        rs, order = records(sd, cfg)
        owner = load_json(os.path.join(sd, "owner.json"))
        snap = load_json(os.path.join(sd, "snapshot.json"))
        taken.append(snap["taken"][:10])
        cfg["_description"] = cfg.get("description") or owner.get("description") or ""
        cfg["_created"] = (owner.get("created_at") or "")[:10]
        st = cfg.get("status", "auto")
        if st == "auto":
            last = max(r["ts"] for r in rs)[:10]
            age = (datetime.date.fromisoformat(snap["taken"][:10]) - datetime.date.fromisoformat(last)).days
            st = "frozen" if age > 365 * 2 else "active"
        cfg["_status"] = st
        cfgs.append(cfg)
        data[key], orders[key] = rs, order
        s = stats(rs)
        log(f"{org}: {len(rs)} repositories, {len(s['orig'])} original, {len(s['gone'])} upstream {'gone' if hf else 'deleted'}, "
            f"{len(s['arch'])} upstream archived, {len(s['blocked'])} blocked, {len(order)} categories, {st}")
    snapshot = max(taken)
    orgs = [c["key"] for c in cfgs]

    for cfg in cfgs:
        org, key, rs = cfg["org"], cfg["key"], data[cfg["key"]]
        s = stats(rs)
        meta = {"login": org, "host": cfg["host"], "base": HOSTS[cfg["host"]]["base"],
                "url": HOSTS[cfg["host"]]["base"] + org, "description": cfg["_description"], "created": cfg["_created"],
                "status": cfg["_status"], "frozenSince": s["last"]["cr"] if cfg["_status"] == "frozen" else None,
                "page": f"{key}.html", "data": f"data/{key}.json", "source": cfg.get("source", ""),
                "repos": len(rs), "snapshot": snapshot}
        if cfg.get("layout") == "board":
            meta["groups"] = groups(cfg, orders[key])
        cfg["_meta"] = meta
        body = "[\n" + ",\n".join(json.dumps(x, ensure_ascii=False) for x in rs) + "\n]"
        with open(os.path.join(out, "data", f"{key}.json"), "w") as f:
            f.write(body + "\n")
        with open(os.path.join(out, "data", f"{key}.js"), "w") as f:
            f.write("window.BANKON_MAPS=window.BANKON_MAPS||{};\n"
                    f"window.BANKON_MAPS[{json.dumps(key)}]={{meta:{json.dumps(meta, ensure_ascii=False)},repos:{body}}};\n")
        with open(os.path.join(out, f"{key}.html"), "w") as f:
            f.write(org_page(site, cfg, rs, orgs, snapshot))
        write_repomap(os.path.join(out, key), cfg, rs, orders[key], snapshot)

    with open(os.path.join(out, "index.html"), "w") as f:
        f.write(hub_page(site, cfgs, snapshot))
    for name in ("styled.css", "app.js", "server.js") + (("board.js",) if any(c.get("layout") == "board" for c in cfgs) else ()):
        shutil.copyfile(os.path.join(TEMPLATES, name), os.path.join(out, name))
    if site.get("theme"):
        shutil.copyfile(os.path.join(base, site["theme"]), os.path.join(out, "theme.css"))
    shutil.copytree(os.path.join(TEMPLATES, "gfx"), os.path.join(out, "gfx"), dirs_exist_ok=True)
    with open(os.path.join(TEMPLATES, "dapp.mjs")) as f:
        dapp = f.read()
    reg = {c["key"]: c["_meta"] for c in cfgs}
    dapp = (dapp.replace("/*@SNAPSHOT@*/''", json.dumps(snapshot))
                .replace("/*@ORGS@*/{}", json.dumps(reg, indent=2, ensure_ascii=False))
                .replace("/*@TITLE@*/", site["title"]).replace("/*@FIRST@*/", orgs[0]))
    with open(os.path.join(out, "dapp.mjs"), "w") as f:
        f.write(dapp)
    write_xml(os.path.join(out, site["xml"]), site, cfgs, data, snapshot)
    write_llms(os.path.join(out, "llms.txt"), site, cfgs, data, snapshot)
    log(f"built {os.path.relpath(out)}: index.html, " + ", ".join(f"{o}.html" for o in orgs) + f", {site['xml']}, llms.txt, dapp.mjs, server.js")
    return out
