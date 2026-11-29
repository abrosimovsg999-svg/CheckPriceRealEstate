#!/usr/bin/env python3
"""site/index.html -> site/_preview.html (обёртка, имитирующая скелет публикации)."""
import os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
s = open(os.path.join(R, "site", "index.html"), encoding="utf-8").read()
open(os.path.join(R, "site", "_preview.html"), "w", encoding="utf-8").write('<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><style>body{margin:0;font:14px system-ui}img{max-width:100%}[hidden]{display:none!important}</style></head><body>' + s + '</body></html>')
