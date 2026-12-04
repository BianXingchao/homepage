#!/usr/bin/env python3
"""Build the homepage from the .toml files in this folder.

Writes index, research, publications and experience pages for English (site root),
Chinese (zh/) and Korean (ko/), and sitemap.xml. Edit the .toml files, never the
generated .html files. Python 3.11 or newer, standard library only:

    python _source/build.py

Preview from the repository root with  python -m http.server 8000  and open
http://localhost:8000/ . Commit the .toml changes together with the regenerated pages.
"""

import datetime
import html
import json
import re
import tomllib
from pathlib import Path

SRC = Path(__file__).resolve().parent
ROOT = SRC.parent
SITE_URL = "https://bianxingchao.github.io/homepage/"
CHOOSER_URL = "https://bianxingchao.github.io/"  # language chooser at the domain root
LANGS = ("en", "zh", "ko")
FOLDER = {"en": "", "zh": "zh/", "ko": "ko/"}
HREFLANG = {"en": "en", "zh": "zh-Hans", "ko": "ko"}
LANG_NAME = {"en": "EN", "zh": "中文", "ko": "한국어"}
PAGES = ("index", "research", "publications", "experience")
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
ME = "Xingchao Bian"
esc = html.escape


def load(name):
    with open(SRC / f"{name}.toml", "rb") as f:
        return tomllib.load(f)


SITE = load("site")
PUBS = load("publications")
NEWS = load("news")["item"]
RESEARCH = load("research")
EXPERIENCE = load("experience")
PAPERS = {p["key"]: p for p in PUBS["paper"]}
PERSON = SITE["person"]

# Applied in <head> before the page is drawn: marks JavaScript as available and
# restores a light/dark choice the visitor made earlier (otherwise the system setting applies).
THEME_SCRIPT = ('document.documentElement.className="js";'
                'try{var t=localStorage.getItem("theme");'
                'if(t==="light"||t==="dark")document.documentElement.dataset.theme=t}catch(e){}')

ICONS = {
    "cv": '<path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/><path d="M14 3v5h5M12 11v6m-3-3 3 3 3-3"/>',
    "email": '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3 7 9 6 9-6"/>',
    "scholar": '<path d="m2 9 10-5 10 5-10 5z"/><path d="M6 11v5c0 1.5 2.7 3 6 3s6-1.5 6-3v-5"/>',
    "orcid": '<circle cx="12" cy="12" r="9.5"/><path d="M8.5 10.5v6M11.5 8.5v8h1.8a4 4 0 0 0 0-8z"/><circle class="fill" cx="8.5" cy="7.6" r="1"/>',
    "github": ('<path class="fill" transform="scale(1.5)" d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 '
               '0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 '
               '1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15'
               '-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27.68 0 1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82'
               '.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93'
               '-.01 2.2 0 .21.15.46.55.38A8.013 8.013 0 0 0 16 8c0-4.42-3.58-8-8-8z"/>'),
    "sun": '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>',
    "moon": '<path d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5z"/>',
}


def icon(name):
    return f'<svg class="icon icon-{name}" viewBox="0 0 24 24" aria-hidden="true" focusable="false">{ICONS[name]}</svg>'


def tr(value, lang):
    """Text for one language. key.en / key.zh / key.ko tables fall back to en; plain values are shared."""
    if isinstance(value, dict):
        return value.get(lang, value["en"])
    return value


def ui(key, lang):
    return tr(SITE["ui"][key], lang)


def url(lang, page):
    """Public (canonical) address of a page."""
    return SITE_URL + FOLDER[lang] + ("" if page == "index" else page + ".html")


def up(lang):
    """Relative path from a page of this language to the site root."""
    return "../" if FOLDER[lang] else ""


def local(path):
    """A file of the site, checked to exist so that a typo in a .toml file stops the build."""
    if not (ROOT / path).is_file():
        raise SystemExit(f"build.py: file not found: {path}")
    return path


def show_date(value, lang):
    year, _, month = str(value).partition("-")
    if not month:
        return {"en": year, "zh": f"{year} 年", "ko": f"{year}년"}[lang]
    m = int(month)
    return {"en": f"{MONTHS[m - 1]} {year}", "zh": f"{year} 年 {m} 月", "ko": f"{year}년 {m}월"}[lang]


def section_head(title, more=""):
    return f'<div class="section-head"><h2>{title}</h2>{more}</div>'


# ---------------------------------------------------------------- page frame

def profile_jsonld(lang):
    ld = SITE["jsonld"]
    return {
        "@context": "https://schema.org",
        "@type": "ProfilePage",
        "inLanguage": HREFLANG[lang],
        "mainEntity": {
            "@type": "Person",
            "@id": SITE_URL + "#person",
            "name": ME,
            "alternateName": tr(ld["alternate_name"], lang),
            "url": SITE_URL,
            "image": SITE_URL + PERSON["photo"],
            "jobTitle": tr(PERSON["role"], lang),
            "affiliation": {
                "@type": "CollegeOrUniversity",
                "name": tr(ld["affiliation"], lang),
                "alternateName": "SKKU",
                "url": ld["affiliation_url"],
            },
            "knowsAbout": tr(ld["knows_about"], lang),
            "sameAs": [PERSON["github"], PERSON["orcid"], PERSON["scholar"]],
        },
    }


def head(lang, page):
    meta = SITE["pages"][page]
    r = up(lang)
    alternates = "".join(f'\n<link rel="alternate" hreflang="{HREFLANG[l]}" href="{url(l, page)}">' for l in LANGS)
    x_default = CHOOSER_URL if page == "index" else url("en", page)
    jsonld = ""
    if page == "index":
        data = json.dumps(profile_jsonld(lang), ensure_ascii=False, indent=2)
        jsonld = f'\n<script type="application/ld+json">\n{data}\n</script>'
    return f"""<!DOCTYPE html>
<!-- Generated by _source/build.py from the .toml files in _source/. Edit those and rebuild; do not edit this file. -->
<html lang="{HREFLANG[lang]}" class="no-js">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(tr(meta["title"], lang))}</title>
<meta name="description" content="{esc(tr(meta["description"], lang))}">
<meta name="author" content="{esc(tr(PERSON["full_name"], lang))}">
<link rel="canonical" href="{url(lang, page)}">{alternates}
<link rel="alternate" hreflang="x-default" href="{x_default}">
<meta name="theme-color" content="#ffffff" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#0f1823" media="(prefers-color-scheme: dark)">
<script>{THEME_SCRIPT}</script>
<link rel="preload" href="{r}fonts/inter-latin-wght-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{r}css/style.css">
<link rel="apple-touch-icon" sizes="180x180" href="{r}personal-picture.jpg">
<link rel="icon" type="image/jpeg" sizes="32x32" href="{r}personal-picture-32x32.jpg">
<link rel="icon" type="image/jpeg" sizes="16x16" href="{r}personal-picture-16x16.jpg">
<link rel="manifest" href="{r}site.webmanifest">{jsonld}
</head>"""


def header(lang, page):
    r = up(lang)
    links = []
    for p in PAGES:
        current = ' aria-current="page"' if p == page else ""
        links.append(f'<li><a href="{p}.html"{current}>{ui("nav_" + p, lang)}</a></li>')
    links.append(f'<li><a href="{r}{local(tr(PERSON["cv"], lang))}">{ui("nav_cv", lang)}</a></li>')
    languages = []
    for l in LANGS:
        current = ' aria-current="page"' if l == lang else ""
        languages.append(f'<a href="{r}{FOLDER[l]}{page}.html" hreflang="{HREFLANG[l]}" lang="{HREFLANG[l]}"{current}>{LANG_NAME[l]}</a>')
    return f"""<body>
<a class="skip-link" href="#main">{ui("skip", lang)}</a>
<header class="site-header">
<div class="container header-bar">
<a class="brand" href="index.html">{tr(PERSON["name"], lang)}</a>
<button class="menu-toggle" type="button" aria-expanded="false" aria-controls="site-nav">{ui("menu", lang)}</button>
<nav id="site-nav" class="site-nav" aria-label="{ui("nav_label", lang)}">
<ul class="nav-links">{"".join(links)}</ul>
<div class="nav-tools">
<span class="lang-switch">{"".join(languages)}</span>
<button class="theme-toggle" type="button" aria-label="{ui("theme", lang)}" title="{ui("theme", lang)}">{icon("moon")}{icon("sun")}</button>
</div>
</nav>
</div>
</header>"""


def footer(lang):
    return f"""<footer class="site-footer">
<div class="container">
<p>© {datetime.date.today().year} {esc(tr(PERSON["full_name"], lang))}</p>
<p>{tr(PERSON["address"], lang)} · <a href="mailto:{PERSON["email"]}">{PERSON["email"]}</a></p>
</div>
</footer>
<script src="{up(lang)}js/site.js" defer></script>
</body>
</html>
"""


def page_header(lang, page):
    meta = SITE["pages"][page]
    lead = tr(meta["lead"], lang).format(
        scholar=PERSON["scholar"], orcid=PERSON["orcid"], cv=up(lang) + tr(PERSON["cv"], lang))
    return f'<header class="page-header">\n<h1>{tr(meta["heading"], lang)}</h1>\n<p class="lead">{lead}</p>\n</header>'


# ---------------------------------------------------------------- shared pieces

def authors_html(authors):
    names = [f'<strong class="me">{a}</strong>' if a == ME else a for a in authors]
    if len(names) <= 2:
        return " and ".join(names)
    return ", ".join(names[:-1]) + ", and " + names[-1]


def citation_html(p):
    prefix = "In " if p["type"] == "conference" else ""
    note = f' ({p["note"]})' if p.get("note") else ""
    return f'{prefix}<em>{p["venue"]}</em>, {p["details"]}, {p["year"]}.{note}'


def pub_item(p, lang):
    r = up(lang)
    key = p["key"]
    doi = f'https://doi.org/{p["doi"]}'
    thumb = ""
    if p.get("image"):
        thumb = f'<div class="pub-thumb"><img src="{r}{local(p["image"])}" alt="{esc(tr(p["image_alt"], lang))}" loading="lazy"></div>\n'
    links = [f'<a href="{doi}">DOI</a>']
    if p.get("pdf"):
        links.append(f'<a href="{p["pdf"]}">PDF</a>')
    bibtex = ""
    if p.get("bibtex"):
        entry = (ROOT / local(p["bibtex"])).read_text(encoding="utf-8").strip()
        links.append(f'<a href="{r}{p["bibtex"]}" data-bibtex="bib-{key}" aria-controls="bib-{key}" aria-expanded="false">BibTeX</a>')
        bibtex = f'\n<pre class="bibtex" id="bib-{key}" hidden>{esc(entry)}</pre>'
    if p.get("project"):
        links.append(f'<a href="research.html#{p["project"]}">{ui("project", lang)}</a>')
    css = "pub has-thumb" if thumb else "pub"
    return f"""<li class="{css}" id="{key}">
{thumb}<div class="pub-body">
<p class="pub-venue"><span class="tag">{p["venue_short"]}</span></p>
<h3 class="pub-title"><a href="{doi}">{p["title"]}</a></h3>
<p class="pub-authors">{authors_html(p["authors"])}</p>
<p class="pub-citation">{citation_html(p)}</p>
<p class="pub-links">{"".join(links)}</p>{bibtex}
</div>
</li>
"""


def cv_item(e, lang):
    text = f'\n<p>{tr(e["text"], lang)}</p>' if e.get("text") else ""
    return f"""<li class="cv-item">
<p class="cv-when">{tr(e["when"], lang)}</p>
<div class="cv-what">
<h3>{tr(e["org"], lang)}</h3>
<p class="cv-role">{tr(e["role"], lang)}</p>{text}
</div>
</li>
"""


# ---------------------------------------------------------------- pages

def home(lang):
    r = up(lang)
    note = tr(PERSON["name_note"], lang)
    note = f'\n<p class="profile-name-note">{note}</p>' if note else ""
    links = [
        (r + local(tr(PERSON["cv"], lang)), "cv", ui("download_cv", lang)),
        ("mailto:" + PERSON["email"], "email", PERSON["email"]),
        (PERSON["scholar"], "scholar", ui("scholar", lang)),
        (PERSON["orcid"], "orcid", "ORCID"),
        (PERSON["github"], "github", "GitHub"),
    ]
    links = "".join(f'<li><a href="{href}">{icon(i)}<span>{label}</span></a></li>' for href, i, label in links)
    home_text = SITE["home"]
    bio = "\n".join(f"<p>{p}</p>" for p in tr(home_text["bio"], lang))
    areas = "".join(f'<li><h3>{tr(a["name"], lang)}</h3><p>{tr(a["text"], lang)}</p></li>' for a in home_text["areas"])
    selected = "".join(pub_item(p, lang) for p in PUBS["paper"] if p.get("selected"))
    platforms = "".join(f"""<li class="platform">
<h3>{p["name"]}</h3>
<p>{tr(p["text"], lang)}</p>
</li>
""" for p in home_text["platforms"])
    news = "".join(f'<li><span class="news-date">{show_date(n["date"], lang)}</span><span class="news-text">{tr(n["text"], lang)}</span></li>\n'
                   for n in NEWS)
    more_research = f'<a class="more" href="research.html">{ui("more_research", lang)}</a>'
    more_pubs = f'<a class="more" href="publications.html">{ui("more_publications", lang)}</a>'
    return f"""<main id="main" class="container home">
<aside class="profile">
<img class="profile-photo" src="{r}{local(PERSON["photo"])}" width="480" height="640" alt="{esc(tr(PERSON["name"], lang))}">
<div class="profile-text">
<h1 class="profile-name">{tr(PERSON["name"], lang)}</h1>{note}
<p class="profile-role">{tr(PERSON["role"], lang)}</p>
<p>{tr(PERSON["department"], lang)}<br>{tr(PERSON["university"], lang)}</p>
<p><a href="{PERSON["lab_url"]}">{tr(PERSON["lab"], lang)}</a></p>
<p>{ui("advisor", lang)}<a href="{PERSON["advisor_url"]}">{tr(PERSON["advisor"], lang)}</a></p>
</div>
<ul class="profile-links">{links}</ul>
</aside>
<div class="home-main">
<section class="bio" aria-label="{ui("about", lang)}">
{bio}
</section>
<section id="research-areas">
{section_head(ui("research_areas", lang), more_research)}
<ul class="areas">{areas}</ul>
</section>
<section id="selected-publications">
{section_head(ui("selected_publications", lang), more_pubs)}
<ol class="pub-list">
{selected}</ol>
</section>
<section id="research-platforms">
{section_head(ui("research_platforms", lang))}
<ul class="platforms">
{platforms}</ul>
</section>
<section id="news">
{section_head(ui("news", lang))}
<ol class="news">
{news}</ol>
</section>
</div>
</main>"""


def project(p, lang, themes):
    r = up(lang)
    tags = "".join(f"<li>{tr(themes[t]['name'], lang)}</li>" for t in p.get("themes", []))
    tags = f'\n<ul class="project-tags">{tags}</ul>' if tags else ""
    figure = ""
    if p.get("figure"):
        figure = f"""<figure class="project-figure">
<img src="{r}{local(p["figure"])}" alt="{esc(tr(p["figure_alt"], lang))}" loading="lazy">
<figcaption>{tr(p["figure_caption"], lang)}</figcaption>
</figure>
"""
    items = tr(p["contributions"], lang)
    contributions = items[0] if len(items) == 1 else "<ul>" + "".join(f"<li>{c}</li>" for c in items) + "</ul>"
    related = "".join(f'<li><a href="publications.html#{k}">{PAPERS[k]["title"]}</a> ({PAPERS[k]["venue_short"]})</li>'
                      for k in p["publications"])
    related = f'<ul class="related">{related}</ul>'
    facts = [("background", tr(p["background"], lang)), ("problem", tr(p["problem"], lang)),
             ("approach", tr(p["approach"], lang)), ("contributions", contributions),
             ("platforms", tr(p["platforms"], lang)), ("related_publications", related)]
    rows = "\n".join(f"<dt>{ui(k, lang)}</dt><dd>{v}</dd>" for k, v in facts)
    return f"""<article class="project" id="{p["id"]}">
<header class="project-head">
<p class="status status-{p["status"]}">{tr(p["status_text"], lang)}</p>
<h3 class="project-title">{tr(p["title"], lang)}</h3>{tags}
</header>
{figure}<dl class="project-facts">
{rows}
</dl>
</article>
"""


def research(lang):
    themes = {t["id"]: t for t in RESEARCH["theme"]}
    theme_items = "".join(f'<li><h3>{tr(t["name"], lang)}</h3><p>{tr(t["text"], lang)}</p></li>' for t in RESEARCH["theme"])
    current = "".join(project(p, lang, themes) for p in RESEARCH["project"] if not p.get("earlier"))
    earlier = "".join(project(p, lang, themes) for p in RESEARCH["project"] if p.get("earlier"))
    if earlier:
        earlier = f'<section id="earlier-work">\n{section_head(ui("earlier_work", lang))}\n{earlier}</section>\n'
    return f"""<main id="main" class="container page">
{page_header(lang, "research")}
<section id="themes">
{section_head(ui("research_themes", lang))}
<ul class="theme-list">{theme_items}</ul>
</section>
<section id="projects">
{section_head(ui("projects", lang))}
{current}</section>
{earlier}</main>"""


def publications(lang):
    body = ""
    for kind, label in (("conference", "conference_papers"), ("journal", "journal_papers")):
        items = "".join(pub_item(p, lang) for p in PUBS["paper"] if p["type"] == kind)
        if items:
            body += f'<section>\n{section_head(ui(label, lang))}\n<ol class="pub-list">\n{items}</ol>\n</section>\n'
    return f"""<main id="main" class="container page">
{page_header(lang, "publications")}
{body}</main>"""


def experience(lang):
    body = ""
    for key, label in (("education", "education"), ("research", "research_experience"),
                       ("teaching", "teaching"), ("other", "other_experience")):
        items = "".join(cv_item(e, lang) for e in EXPERIENCE.get(key, []))
        if items:
            body += f'<section>\n{section_head(ui(label, lang))}\n<ol class="cv-list">\n{items}</ol>\n</section>\n'
    awards = "".join(f'<li><span class="cv-when">{a["when"]}</span><span>{tr(a["text"], lang)}</span></li>\n'
                     for a in EXPERIENCE["awards"])
    languages = "".join(f"<li>{x}</li>" for x in tr(EXPERIENCE["languages"], lang))
    return f"""<main id="main" class="container page">
{page_header(lang, "experience")}
{body}<section>
{section_head(ui("awards", lang))}
<ul class="award-list">
{awards}</ul>
</section>
<section>
{section_head(ui("languages", lang))}
<ul class="inline-list">{languages}</ul>
</section>
</main>"""


RENDER = {"index": home, "research": research, "publications": publications, "experience": experience}


def main():
    today = datetime.date.today().isoformat()
    sitemap = ROOT / "sitemap.xml"
    old = dict(re.findall(r"<loc>(.*?)</loc>\s*<lastmod>(.*?)</lastmod>", sitemap.read_text(encoding="utf-8")))
    rows = []
    for lang in LANGS:
        for page in PAGES:
            text = "\n".join((head(lang, page), header(lang, page), RENDER[page](lang), footer(lang)))
            path = ROOT / FOLDER[lang] / f"{page}.html"
            changed = not path.is_file() or path.read_text(encoding="utf-8") != text
            if changed:
                path.parent.mkdir(exist_ok=True)
                path.write_text(text, encoding="utf-8", newline="\n")
            # lastmod moves only when the page itself changed
            lastmod = old.get(url(lang, page)) if not changed else None
            rows.append(f"  <url>\n    <loc>{url(lang, page)}</loc>\n    <lastmod>{lastmod or today}</lastmod>\n  </url>\n")
            print(("updated   " if changed else "unchanged ") + path.relative_to(ROOT).as_posix())
    sitemap.write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                       + "".join(rows) + "</urlset>\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
