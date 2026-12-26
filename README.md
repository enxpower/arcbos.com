# arcbos.com

The public website of Shanghai ARCBOS Systems Ltd. Plain static HTML, served by GitHub Pages from the root of `main`. A merge to `main` changes the live site.

This repository is public. Do not commit internal notes, unconfirmed plans, customer details or prompts, and keep them out of commit messages and branch names.

## Change the text

1. Edit `_src/en.json` and `_src/zh.json` together. Both languages must state the same facts. Shared details such as the address, email and status date are in `_src/site.json`.
2. Run `python3 _tools/build.py`.
3. Run `python3 _tools/check.py`.
4. Commit the source and the generated pages together, and open a pull request. GitHub runs the same check on every pull request.

In a Chinese heading, `|` marks a good place for a line break. It is not shown on the page.

Do not edit the generated `index.html` files. The check fails if they differ from `_src`.

## Layout

| Path | What it is |
|---|---|
| `_src/` | Text, page templates, site details and the list of old addresses that redirect |
| `_tools/` | Build and check scripts, which need only Python 3. The picture and font tools, used rarely, need more (see Pictures and Fonts) |
| `assets/` | CSS, the menu script, fonts, logo, product pictures and share pictures |
| everything else | Generated pages |

GitHub Pages does not publish folders that start with an underscore. Do not add a `.nojekyll` file, because that would publish them.

Earlier versions of this README said that a build step should live in a new repository. That rule no longer applies: the site stays here, so its address and history stay in one place, and one small script keeps the shared header, footer and metadata the same on every page.

## Rules

- Say only what is true today. Mark goals as goals and later work as later. The company owner confirms any change to product status before it is published.
- Update `status_date_en` and `status_date_zh` in `_src/site.json` whenever the project status changes.
- Every old address must keep working. Add moved pages to `redirects` in `_src/site.json`.
- `/contact/` is linked from other sites and must stay where it is.
- No analytics, cookies or third-party requests. If that changes, update the privacy page first.
- Leave `CNAME` alone.

## Search engines

- `sitemap.xml` is generated. Its dates come from `_src/page-dates.json`, which `build.py` updates only when the main content of a page changes.
- To prove ownership to Google, Bing or Baidu, put the code they give you in `site_verification` in `_src/site.json`.
- After a release is live, run `python3 _tools/indexnow.py`. It tells Bing and other IndexNow search engines which addresses to visit. Google does not use IndexNow: it reads the sitemap.
- `indexnow_key` is public by design. It only shows that the request comes from this site.

## Preview

```bash
python3 -m http.server
```

## Undo a release

Revert the merge commit with `git revert -m 1 <merge commit>`, open a pull request, merge it, then check the live pages. The site before the 2026 rebuild is commit `d944ff8`.

## Pictures

- `python3 _tools/images.py FOLDER` makes every web size of the product renderings. It needs Pillow. The company owner holds the original PNG files.
- `node _tools/share.js` makes the 1200x630 share pictures and the icons. It needs Playwright. Run it after changing a `share` text.
- Every product picture is a design rendering and must keep its visible caption at every screen width.
- `assets/logo/arcbos-logo-dark.svg` has its letters converted to outlines, so it looks the same without the font installed.

## Fonts

The Chinese heading font holds only the characters that the headings use. After changing a Chinese heading, run `python3 _tools/zh_font.py NotoSerifSC-Bold.ttf`. It needs fonttools, brotli and the full font file from Google Fonts. The check fails if a character is missing.

Oswald, Archivo, JetBrains Mono and Noto Serif SC are used under the SIL Open Font License. The licenses are in `assets/fonts/`.
