#!/usr/bin/env python3
"""Build arcbos.com. Standard library only.

    python3 _tools/build.py            write pages into the repository root
    python3 _tools/build.py --out DIR  write them somewhere else
"""
import argparse, html, json, re
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "_src"
SITE = json.loads((SRC / "site.json").read_text("utf-8"))
PAGES = {"home": "/", "snowbot": "/snowbot/", "technology": "/technology/", "pilot": "/pilot/",
         "company": "/company/", "contact": "/contact/", "privacy": "/privacy/", "terms": "/terms/"}
HTML_LANG = {"en": "en", "zh": "zh-CN"}


def fill(text):
    """Replace {variables} from site.json. An unknown name is an error."""
    return re.sub(r"\{(\w+)\}", lambda m: SITE[m[1]], text)


def esc(text):
    text = html.escape(fill(text), quote=False)
    email = SITE["email"]
    return text.replace(email, f'<a href="mailto:{email}">{email}</a>')


def lead(text):
    """'Chassis and drive. Tracks, ...' becomes a bold lead and the rest."""
    head, rest = re.match(r"(.+?[.。：])\s*(.*)", text, re.S).groups()
    return f"<strong>{esc(head)}</strong> {esc(rest)}"


class Page:
    def __init__(self, name, lang):
        self.name, self.lang = name, lang
        strings = json.loads((SRC / f"{lang}.json").read_text("utf-8"))
        self.text, self.common = strings[name], strings["common"]

    def url(self, path):
        return path if self.lang == "en" else "/zh" + path

    # Template tags. Each returns HTML.
    def tag(self, m):
        kind, _, arg = m[1].partition(":")
        t = self.text
        if not arg and kind in t:
            return esc(t[kind])
        if kind == "c":
            return esc(self.common[arg])
        if kind == "u":
            return self.url(arg)
        if kind == "attr":
            return html.escape(fill(t[arg]))
        if kind == "mailto":
            return html.escape(SITE[f"pilot_mailto_{self.lang}"])
        if kind == "cards":
            key, n = arg.split(",")
            return "".join(f'<li class="card"><h3>{esc(t[f"{key}.{i}.title"])}</h3><p>{esc(t[f"{key}.{i}"])}</p></li>'
                           for i in range(1, int(n) + 1))
        if kind == "leads":
            key, names = arg.split(",", 1)
            names = names.split(",")
            if len(names) == 1 and names[0].isdigit():
                names = [str(i) for i in range(1, int(names[0]) + 1)]
            return "".join(f'<li class="is-{n}">{lead(t[f"{key}.{n}"])}</li>' for n in names)
        if kind == "list":
            key, n = arg.split(",")
            return "".join(f'<li>{esc(t[f"{key}.{i}"])}</li>' for i in range(1, int(n) + 1))
        if kind == "table":
            rows = [t["status.head"]] + [t[f"status.{i}"] for i in range(1, int(arg) + 1)]
            cells = [[esc(c) for c in r.rsplit(" / ", 1)] for r in rows]
            body = "".join(f'<tr role="row"><th role="rowheader" scope="row">{a}</th><td role="cell">{b}</td></tr>'
                           for a, b in cells[1:])
            return ('<table role="table"><thead role="rowgroup"><tr role="row">'
                    f'<th role="columnheader" scope="col">{cells[0][0]}</th><th role="columnheader" scope="col">{cells[0][1]}</th>'
                    f'</tr></thead><tbody role="rowgroup">{body}</tbody></table>')
        if kind == "faq":
            return "".join(f'<div><dt>{esc(t[f"question.{i}"])}</dt><dd>{esc(t[f"answer.{i}"])}</dd></div>'
                           for i in range(1, int(arg) + 1))
        if kind == "contacts":
            out = []
            for i in range(1, int(arg) + 1):
                body, subject = re.fullmatch(r"(.+?)\s*(?:Subject: |主题：)(.+)", t[f"other.{i}"]).groups()
                href = f'mailto:{SITE["email"]}?subject={quote(subject)}'
                label = t[f"other.{i}"][len(body):].strip()
                out.append(f'<li>{esc(body)} <a href="{href}">{esc(label)}</a></li>')
            return "".join(out)
        if kind == "sections":
            return "".join(f'<section><h2>{esc(t[f"{i}.title"])}</h2><p>{esc(t[f"{i}.text"])}</p></section>'
                           for i in range(1, int(arg) + 1))
        raise KeyError(f"{self.name}: unknown tag {m[0]}")

    def render(self, template):
        return re.sub(r"\{\{(.+?)\}\}", self.tag, template)

    def nav(self):
        items = []
        for i, name in enumerate(("snowbot", "technology", "pilot", "company", "contact"), 1):
            here = ' aria-current="page"' if name == self.name else ""
            items.append(f'<li><a href="{self.url(PAGES[name])}"{here}>{esc(self.common[f"nav.{i}"])}</a></li>')
        return "".join(items)

    def build(self):
        layout = (SRC / "layout.html").read_text("utf-8")
        body = self.render((SRC / "pages" / f"{self.name}.html").read_text("utf-8").strip())
        canonical = SITE["base_url"] + self.url(PAGES[self.name])
        extra = ""
        if self.name == "home":
            data = {"@context": "https://schema.org", "@type": "Organization", "name": "ARCBOS",
                    "url": SITE["base_url"] + "/", "email": SITE["email"], "legalName": SITE[f"legal_{self.lang}"]}
            extra = f'<script type="application/ld+json">{json.dumps(data, ensure_ascii=False)}</script>\n'
        menu_open, menu_close = self.common["menu"].split(" / ")
        privacy, terms = self.common["footer.links"].split(" · ")
        slots = {"LANG": HTML_LANG[self.lang], "CANONICAL": canonical, "EXTRA": extra, "NAV": self.nav(), "MAIN": body,
                 "MENU_OPEN": menu_open, "MENU_CLOSE": menu_close, "PRIVACY": esc(privacy), "TERMS": esc(terms)}
        out = self.render(re.sub(r"%%(\w+)%%", lambda m: m[0] if m[1] == "MAIN" else slots[m[1]], layout))
        return out.replace("%%MAIN%%", body)


def redirect(target):
    url = SITE["base_url"] + target.split("#")[0]
    return (f'<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<title>ARCBOS</title>\n'
            f'<link rel="canonical" href="{url}">\n<meta http-equiv="refresh" content="0; url={target}">\n'
            f'<meta name="viewport" content="width=device-width,initial-scale=1">\n</head>\n<body>\n'
            f'<p>This page has moved. <a href="{target}">{SITE["base_url"]}{target}</a></p>\n</body>\n</html>\n')


def outputs():
    """Every generated file as {relative path: text}."""
    files, urls = {}, []
    for lang in SITE["languages"]:
        for name in PAGES:
            page = Page(name, lang)
            path = page.url(PAGES[name])
            files[path.lstrip("/") + "index.html"] = page.build()
            urls.append(SITE["base_url"] + path)
    for old, new in SITE["redirects"].items():
        files[old.lstrip("/") + ("index.html" if old.endswith("/") else "")] = redirect(new)
    files["404.html"] = Page("notfound", "en").render((SRC / "404.html").read_text("utf-8"))
    files["robots.txt"] = f'User-agent: *\nAllow: /\n\nSitemap: {SITE["base_url"]}/sitemap.xml\n'
    files["sitemap.xml"] = ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                            + "".join(f"  <url><loc>{u}</loc></url>\n" for u in urls) + "</urlset>\n")
    return files


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=ROOT)
    out = ap.parse_args().out
    files = outputs()
    for rel, text in files.items():
        (out / rel).parent.mkdir(parents=True, exist_ok=True)
        (out / rel).write_text(text, "utf-8")
    print(f"wrote {len(files)} files")
