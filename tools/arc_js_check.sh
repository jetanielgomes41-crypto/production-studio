#!/bin/sh
# Syntax check of the page script: a single typo stops the whole screen, so it runs before every build.
cd "$(dirname "$0")/.." && python3 - <<'PY'
import re
s = open("templates/arc_index.html", encoding="utf-8").read()
open("/tmp/_page_check.js", "w").write("\n".join(re.findall(r"<script>(.*?)</script>", s, re.S)))
PY
node --check /tmp/_page_check.js && node --check static/arc_i18n.js && echo "page script OK"
