#!/usr/bin/env python3
"""Build arcbos.com. Standard library only.

    python3 _tools/build.py            write pages into the repository root
    python3 _tools/build.py --out DIR  write them somewhere else
"""
import argparse, datetime, hashlib, html, json, re
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "_src"
SITE = json.loads((SRC / "site.json").read_text("utf-8"))
PAGES = {"home": "/", "snowbot": "/snowbot/", "technology": "/technology/", "pilot": "/pilot/",
         "company": "/company/", "contact": "/contact/", "privacy": "/privacy/", "terms": "/terms/"}
DATES = SRC / "page-dates.json"  # when each page last changed; written by this script
PICTURES = {"home": ["lights"], "snowbot": ["still", "clearing"]}
HTML_LANG = {"en": "en", "zh": "zh-CN"}


def fill(text):
    """Replace {variables} from site.json. An unknown name is an error."""
    return re.sub(r"\{(\w+)\}", lambda m: SITE[m[1]], text)


def picture(name, alt, sizes, first):
    """A responsive product rendering. Files come from _tools/images.py."""
    def files(ext):
        return ", ".join(f"/assets/img/snowbot-{name}-{w}.{ext} {w}w" for w in (640, 960, 1280, 1672))
    load = 'fetchpriority="high"' if first else 'loading="lazy" decoding="async"'
    return (f'<picture><source type="image/avif" srcset="{files("avif")}" sizes="{sizes}">'
            f'<source type="image/webp" srcset="{files("webp")}" sizes="{sizes}">'
            f'<img src="/assets/img/snowbot-{name}-1280.jpg" srcset="{files("jpg")}" sizes="{sizes}" '
            f'width="1672" height="941" alt="{html.escape(alt)}" {load}></picture>')


def aci_diagram(words, boxed):
    """Four inputs, one question, four actions. A wide drawing and a tall one; CSS shows one."""
    ins = [words[f"diagram.in.{i}"] for i in range(1, 5)]
    outs = [words[f"diagram.out.{i}"] for i in range(1, 5)]
    question = words["diagram.question"]
    if " " in question:
        head, tail = question.rsplit(" ", 2)[0], " ".join(question.rsplit(" ", 2)[1:])
    else:
        head, tail = question[:len(question) // 2], question[len(question) // 2:]
    comma = ", " if " " in question else "、"
    desc = f'{comma.join(ins)} \u2192 {question} \u2192 {comma.join(outs)}'

    def node(x, y, w, text):
        if boxed:
            return (f'<rect class="node" x="{x}" y="{y - 22}" width="{w}" height="44" rx="4"/>'
                    f'<text x="{x + w / 2:g}" y="{y + 6}" text-anchor="middle">{html.escape(text)}</text>')
        return f'<text x="{x + w / 2:g}" y="{y + 6}" text-anchor="middle">{html.escape(text)}</text>'

    def line(d):
        return f'<path class="wire" d="{d}"/>'

    def svg(kind, w, h, body):
        t = f"aci-{kind}"
        return (f'<svg class="aci {kind}" viewBox="0 0 {w} {h}" role="img" aria-labelledby="{t}-t {t}-d">'
                f'<title id="{t}-t">{html.escape(question)}</title><desc id="{t}-d">{html.escape(desc)}</desc>{body}</svg>')

    ys = (32, 92, 152, 212)
    wide = "".join(line(f"M130 {y}C190 {y} 190 122 250 122") + f'<circle class="dot" cx="130" cy="{y}" r="3"/>' for y in ys)
    wide += "".join(line(f"M470 122C530 122 530 {y} 572 {y}") + f'<path class="arrow" d="M572 {y - 5}l8 5l-8 5z"/>' for y in ys)
    wide += "".join(node(4, y, 126, t) for y, t in zip(ys, ins)) + "".join(node(580, y, 136, t) for y, t in zip(ys, outs))
    wide += ('<rect class="core" x="250" y="72" width="220" height="100" rx="4"/>'
             f'<text class="big" x="360" y="116" text-anchor="middle">{html.escape(head)}</text>'
             f'<text class="big" x="360" y="143" text-anchor="middle">{html.escape(tail)}</text>')
    spots = ((4, 26), (166, 26), (4, 84), (166, 84))
    tall = line("M160 26V164") + line("M150 26H170") + line("M150 84H170") + line("M160 264V382") + line("M150 324H170") + line("M150 382H170")
    tall += "".join(node(x, y, 150, t) for (x, y), t in zip(spots, ins))
    tall += "".join(node(x, y + 298, 150, t) for (x, y), t in zip(spots, outs))
    tall += ('<path class="arrow" d="M155 156l5 8l5-8z"/><path class="arrow" d="M155 292l5 8l5-8z"/>'
             '<rect class="core" x="40" y="164" width="240" height="100" rx="4"/>'
             f'<text class="big" x="160" y="208" text-anchor="middle">{html.escape(head)}</text>'
             f'<text class="big" x="160" y="235" text-anchor="middle">{html.escape(tail)}</text>')
    return svg("wide", 720, 244, wide) + svg("tall", 320, 408, tall)


# Line drawings for the six modules. Decorative: the text beside them carries the meaning.
MODULE_ICONS = (
    '<rect x="4" y="22" width="56" height="22" rx="11"/><circle cx="15" cy="33" r="5"/><circle cx="49" cy="33" r="5"/><path d="M26 33h12M14 22v-8h36v8"/>',
    '<path d="M6 14h52v32H6zM6 30h52"/><path d="M12 40c4 0 4-20 8-20s4 20 8 20M36 40c4 0 4-20 8-20s4 20 8 20"/>',
    '<rect x="6" y="16" width="48" height="28" rx="3"/><path d="M54 25h5v10h-5M15 23v14M24 23v14M33 23v14"/>',
    '<rect x="18" y="16" width="28" height="28" rx="2"/><path d="M26 16V8M38 16V8M26 52v-8M38 52v-8M18 24h-9M18 36h-9M55 24h-9M55 36h-9"/>',
    '<circle cx="32" cy="44" r="4"/><path d="M22 36a14 14 0 0 1 20 0M14 28a25 25 0 0 1 36 0M6 20a37 37 0 0 1 52 0"/>',
    '<path d="M38 12a12 12 0 0 0-11 16L10 45a5 5 0 0 0 7 7l17-17a12 12 0 0 0 16-14l-7 7-8-2-2-8 7-7a12 12 0 0 0-2 1z"/>',
)


def esc(text):
    # "|" marks a good place to break a Chinese heading. English text never uses it unspaced.
    text = re.sub(r"(?<=\S)\|(?=\S)|(?<= )\|(?=\S)", "<wbr>", html.escape(fill(text), quote=False))
    email = SITE["email"]
    return text.replace(email, f'<a href="mailto:{email}">{email}</a>')


def lead(text):
    """'Chassis and drive. Tracks, ...' becomes a bold lead and the rest.

    The mark after the lead is wrapped so that CSS can hide it where the lead stands on its own line.
    """
    head, mark, rest = re.match(r"(.+?)([.。：])\s*(.*)", text, re.S).groups()
    space = " " if mark == "." else ""
    return f'<strong>{esc(head)}<span class="mark">{mark}</span></strong>{space}{esc(rest)}'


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
            return html.escape(re.sub(r"(?<! )\|(?! )", "", fill(t[arg])) if self.lang == "zh" else fill(t[arg]))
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
        if kind == "modules":
            return "".join(f'<li><svg class="icon" viewBox="0 0 64 60" aria-hidden="true">{icon}</svg><p>{lead(t[f"modules.{i}"])}</p></li>'
                           for i, icon in enumerate(MODULE_ICONS, 1))
        if kind == "picture":
            name, alt, first, sizes = arg.split("|")
            return picture(name, t[alt], sizes, first == "first")
        if kind == "aci":
            return aci_diagram(self.common, arg == "boxed")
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
                space = " " if self.lang == "en" else ""
                out.append(f'<li>{esc(body)}{space}<a href="{href}">{esc(label)}</a></li>')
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
        items.append(f'<li class="language">{self.language_link()}</li>')
        return "".join(items)

    def structured_data(self, url):
        """Facts for search engines. Only what the page itself shows; no Product, Offer or Review."""
        base, t, lang = SITE["base_url"], self.text, HTML_LANG[self.lang]
        organization = {
            "@type": "Organization", "@id": base + "/#organization", "name": "ARCBOS", "url": base + "/",
            "legalName": SITE["legal_en"], "alternateName": SITE["legal_zh"], "email": SITE["email"],
            "logo": base + "/assets/logo/icon-512.png",
            "address": {"@type": "PostalAddress", "streetAddress": SITE["street"],
                        "addressLocality": SITE["city"], "addressCountry": "CN"}}
        website = {"@type": "WebSite", "@id": base + "/#website", "name": "ARCBOS", "url": base + "/",
                   "inLanguage": [HTML_LANG[x] for x in SITE["languages"]], "publisher": {"@id": base + "/#organization"}}
        kind = {"company": "AboutPage", "contact": "ContactPage", "pilot": "FAQPage"}.get(self.name, "WebPage")
        page = {"@type": kind, "@id": url + "#page", "url": url, "name": fill(t["title"]), "description": fill(t["description"]),
                "inLanguage": lang, "isPartOf": {"@id": base + "/#website"}, "about": {"@id": base + "/#organization"},
                "primaryImageOfPage": {"@type": "ImageObject", "url": f"{base}/assets/og/{self.name}-{self.lang}.png"}}
        if self.name == "pilot":
            page["mainEntity"] = [{"@type": "Question", "name": t[f"question.{i}"],
                                   "acceptedAnswer": {"@type": "Answer", "text": t[f"answer.{i}"]}} for i in range(1, 5)]
        graph = [organization, website, page]
        if self.name != "home":
            nav = {"snowbot": "nav.1", "technology": "nav.2", "pilot": "nav.3", "company": "nav.4", "contact": "nav.5"}
            name = self.common[nav[self.name]] if self.name in nav else t["heading"]
            page["breadcrumb"] = {"@id": url + "#breadcrumb"}
            graph.append({"@type": "BreadcrumbList", "@id": url + "#breadcrumb", "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "ARCBOS", "item": base + self.url("/")},
                {"@type": "ListItem", "position": 2, "name": name, "item": url}]})
        return {"@context": "https://schema.org", "@graph": graph}

    def language_link(self):
        """A link to this same page in the other language."""
        other = "zh" if self.lang == "en" else "en"
        code = HTML_LANG[other]
        return f'<a href="{Page(self.name, other).url(PAGES[self.name])}" lang="{code}" hreflang="{code}">{self.common["language"]}</a>'

    def build(self):
        layout = (SRC / "layout.html").read_text("utf-8")
        body = self.render((SRC / "pages" / f"{self.name}.html").read_text("utf-8").strip())
        canonical = SITE["base_url"] + self.url(PAGES[self.name])
        extra = alternates(PAGES[self.name], '<link rel="alternate" hreflang="{}" href="{}">\n')
        extra += f'<script type="application/ld+json">{json.dumps(self.structured_data(canonical), ensure_ascii=False)}</script>\n'
        menu_open, menu_close = self.common["menu"].split(" / ")
        privacy, terms = self.common["footer.links"].split(" · ")
        slots = {"LANGUAGE": self.language_link(), "LANG": HTML_LANG[self.lang], "CANONICAL": canonical, "PAGE": self.name, "CODE": self.lang, "BASE": SITE["base_url"],
                 "VERIFY": "".join(f'<meta name="{k}" content="{html.escape(v)}">\n' for k, v in SITE["site_verification"].items() if v),
                 "OTHER_LOCALE": {"en": "zh_CN", "zh": "en_US"}[self.lang],
                 "HEADING_FONT": {"en": "oswald-latin-600-normal", "zh": "noto-serif-sc-700-site"}[self.lang],
                 "LOCALE": {"en": "en_US", "zh": "zh_CN"}[self.lang], "EXTRA": extra, "NAV": self.nav(), "MAIN": body,
                 "MENU_OPEN": menu_open, "MENU_CLOSE": menu_close, "PRIVACY": esc(privacy), "TERMS": esc(terms)}
        out = self.render(re.sub(r"%%(\w+)%%", lambda m: m[0] if m[1] == "MAIN" else slots[m[1]], layout))
        return out.replace("%%MAIN%%", body)


def alternates(path, form):
    """The same page in each language, plus the default for everyone else."""
    urls = {HTML_LANG[lang]: SITE["base_url"] + ("" if lang == "en" else "/zh") + path for lang in SITE["languages"]}
    return "".join(form.format(code, url) for code, url in [*urls.items(), ("x-default", urls["en"])])


def redirect(target):
    url = SITE["base_url"] + target.split("#")[0]
    return (f'<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<title>ARCBOS</title>\n'
            f'<link rel="canonical" href="{url}">\n<meta http-equiv="refresh" content="0; url={target}">\n'
            f'<meta name="viewport" content="width=device-width,initial-scale=1">\n</head>\n<body>\n'
            f'<p>This page has moved. <a href="{target}">{SITE["base_url"]}{target}</a></p>\n</body>\n</html>\n')


def heading_characters():
    """Every character the Chinese pages show in a large heading or on a share picture."""
    text = json.loads((SRC / "zh.json").read_text("utf-8"))
    found = "".join(text[name]["share"] for name in PAGES)
    for name in PAGES:
        found += "".join(re.findall(r"<h[12][^>]*>(.*?)</h[12]>", Page(name, "zh").build()))
    return set(re.sub(r"<.*?>|\s|\|", "", found))


def page_dates(pages, today=None):
    """The day each page last changed, judged by its main content. With today, record changes."""
    known = json.loads(DATES.read_text("utf-8")) if DATES.is_file() else {}
    dates = {}
    for path, text in pages.items():
        main = re.search(r"<title>.*?</title>|$", text)[0] + re.search(r"<main.*</main>", text, re.S)[0]
        mark = hashlib.sha256(main.encode()).hexdigest()[:16]
        old = known.get(path, {})
        dates[path] = old if old.get("content") == mark else {"content": mark, "changed": today or "unrecorded"}
    if today:
        DATES.write_text(json.dumps(dates, indent=2) + "\n", "utf-8")
    return {path: d["changed"] for path, d in dates.items()}


def sitemap(pages, dates):
    base, out = SITE["base_url"], []
    for lang in SITE["languages"]:
        for name in PAGES:
            path = Page(name, lang).url(PAGES[name])
            out.append(f"  <url>\n    <loc>{base}{path}</loc>\n    <lastmod>{dates[path]}</lastmod>\n"
                       + alternates(PAGES[name], '    <xhtml:link rel="alternate" hreflang="{}" href="{}"/>\n')
                       + "".join(f"    <image:image><image:loc>{base}/assets/img/snowbot-{p}-1280.jpg</image:loc></image:image>\n"
                                 for p in PICTURES.get(name, []))
                       + "  </url>\n")
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"'
            ' xmlns:xhtml="http://www.w3.org/1999/xhtml" xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">\n'
            + "".join(out) + "</urlset>\n")


def outputs(today=None):
    """Every generated file as {relative path: text}."""
    files, pages = {}, {}
    for lang in SITE["languages"]:
        for name in PAGES:
            page = Page(name, lang)
            path = page.url(PAGES[name])
            pages[path] = files[path.lstrip("/") + "index.html"] = page.build()
    for old, new in SITE["redirects"].items():
        files[old.lstrip("/") + ("index.html" if old.endswith("/") else "")] = redirect(new)
    files["404.html"] = Page("notfound", "en").render((SRC / "404.html").read_text("utf-8"))
    files["robots.txt"] = f'User-agent: *\nAllow: /\n\nSitemap: {SITE["base_url"]}/sitemap.xml\n'
    files["sitemap.xml"] = sitemap(pages, page_dates(pages, today))
    files[SITE["indexnow_key"] + ".txt"] = SITE["indexnow_key"]
    return files


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=ROOT)
    out = ap.parse_args().out
    files = outputs(datetime.date.today().isoformat())
    for rel, text in files.items():
        (out / rel).parent.mkdir(parents=True, exist_ok=True)
        (out / rel).write_text(text, "utf-8")
    print(f"wrote {len(files)} files")
