"""repomapper: map every repository of a GitHub organization or user.

Snapshot an account from the GitHub API (fetch), then build a map for people (index.html, <org>.html,
styled.css, app.js), for machines (llms.txt, an XML catalogue, data/*.json) and for programs (dapp.mjs),
with server.js to view it. Python standard library only; fetching uses the gh CLI.
"""
__version__ = "0.1.1"
