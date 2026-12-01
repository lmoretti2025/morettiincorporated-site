#!/usr/bin/env python3
"""Build the real URLs the site also answers on, out of index.html.

The site itself is one page with hash routes (#scores/gatorville, #music,
#about). Search engines treat all of that as a single URL, so a film's
page can't rank on its own. This writes a real page per route -

    /scores/gatorville/        /scores/this-is-the-house/
    /scores/like-little-earthquakes/
    /music/                    /about/

- each a copy of index.html carrying its own <title>, description,
canonical and link-preview tags, and (for a film) only that film's
section plus its own structured data. A <base href="/"> keeps every
relative asset and hash link in the copy pointing at the root, so the
single page app still runs on them, and window.__ROUTE__ tells script.js
which route to open on.

index.html stays the one source of truth: edit it, then run

    python3 tools/build-pages.py

from the site folder. Pages are overwritten wholesale, never hand-edited.
"""
import os
import re
import sys

SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ORIGIN = "https://morettiincorporated.com"
BUILT_MARK = "<!-- built by tools/build-pages.py from index.html - do not edit -->"

# a film page: everything that differs from index.html's own head, plus
# the Movie structured data Google reads for film credits
FILMS = [
    {
        "slug": "gatorville",
        "name": "Gatorville",
        "year": "2025",
        "director": "Freddie Gluck",
        "poster": "assets/img/posters/gatorville.jpg",
        "title": "Gatorville (2025) - original score by Luca Moretti",
        "description": (
            "Original score by Luca Moretti for Gatorville, directed by Freddie Gluck. "
            "Siblings Lily and Bodhi diverge at the dawn of a life beyond their home, a "
            "Colorado alligator sanctuary. Grand Jury Prize, IFFBoston 2026."
        ),
        "sameAs": ["https://gatorvillefilm.com/", "https://vimeo.com/1244254462"],
    },
    {
        "slug": "this-is-the-house",
        "name": "This is the House: If I Don’t See You, I Love You",
        "year": "2026",
        "director": "Claudia Owusu",
        "poster": "assets/img/posters/this-is-the-house.jpg",
        "title": "This is the House (2026) - original score by Luca Moretti",
        "description": (
            "Original score by Luca Moretti for This is the House: If I Don’t See You, "
            "I Love You, directed by Claudia Owusu - a Ghanaian-American father and "
            "daughter duo."
        ),
        "sameAs": [
            "https://www.claudiaowusu.com/films-2/"
            "this-is-the-house-if-i-dont-see-you-i-love-you"
        ],
    },
    {
        "slug": "like-little-earthquakes",
        "name": "like little earthquakes",
        "year": "2026",
        "director": None,
        "poster": "assets/img/posters/like-little-earthquakes.jpg",
        "title": "like little earthquakes (2026) - original score by Luca Moretti",
        "description": (
            "Original score by Luca Moretti for like little earthquakes (2026)."
        ),
        "sameAs": [],
    },
]

# the other two hash routes, which are just index.html under their own name
SECTIONS = [
    {
        "path": "music",
        "route": "music",
        "title": "Music - moretti incorporated",
        "description": (
            "Music by Luca Moretti: Piano Demo Tapes I, singles and releases."
        ),
        "image": "assets/img/og-image.jpg",
    },
    {
        "path": "about",
        "route": "about",
        "title": "About - Luca Moretti - moretti incorporated",
        "description": (
            "Luca Moretti is a creative working across image and sound. Member of the "
            "GOODBYE ASSOCIATION, producer, musician, filmmaker, pianist."
        ),
        "image": "assets/img/og-image.jpg",
    },
]


def sub_once(html, pattern, replacement, what):
    out, n = re.subn(pattern, lambda m: replacement, html, count=1)
    if n != 1:
        sys.exit("build-pages: expected exactly one %s in index.html, found %d" % (what, n))
    return out


def head_for(html, *, url, title, description, image_url, extra_ld=""):
    html = sub_once(html, r"<title>.*?</title>",
                    "<title>%s</title>" % title, "<title>")
    html = sub_once(html, r'<meta name="description" content=".*?">',
                    '<meta name="description" content="%s">' % description,
                    "description meta")
    html = sub_once(html, r'<link rel="canonical" href=".*?">',
                    '<link rel="canonical" href="%s">' % url, "canonical link")
    html = sub_once(html, r'<meta property="og:title" content=".*?">',
                    '<meta property="og:title" content="%s">' % title, "og:title")
    html = sub_once(html, r'<meta property="og:description" content=".*?">',
                    '<meta property="og:description" content="%s">' % description,
                    "og:description")
    html = sub_once(html, r'<meta property="og:url" content=".*?">',
                    '<meta property="og:url" content="%s">' % url, "og:url")
    html = sub_once(html, r'<meta property="og:image" content=".*?">',
                    '<meta property="og:image" content="%s">' % image_url, "og:image")
    # a film's poster is portrait, so drop the 1200x630 dimensions that
    # describe the site-wide card image
    if not image_url.endswith("og-image.jpg"):
        html = re.sub(r'\s*<meta property="og:image:(?:width|height)" content="\d+">', "", html)
    # <base> has to come before anything relative that follows it
    html = sub_once(html, r'<meta charset="UTF-8">',
                    '<meta charset="UTF-8">\n<base href="/">', "charset meta")
    html = sub_once(html, r"<!DOCTYPE html>", "<!DOCTYPE html>\n" + BUILT_MARK, "doctype")
    if extra_ld:
        html = sub_once(html, r'<link rel="stylesheet" href="styles.css">',
                        extra_ld + '\n<link rel="stylesheet" href="styles.css">',
                        "stylesheet link")
    return html


def boot(html, route):
    """Open this route on load, the way a #hash would."""
    return sub_once(
        html, r'<script src="script.js"',
        '<script>window.__ROUTE__ = "%s";</script>\n<script src="script.js"' % route,
        "script.js tag")


def film_ld(film, url):
    rows = [
        '  "@context": "https://schema.org"',
        '  "@type": "Movie"',
        '  "name": "%s"' % film["name"].replace('"', '\\"'),
        '  "url": "%s"' % url,
        '  "image": "%s/%s"' % (ORIGIN, film["poster"]),
        '  "datePublished": "%s"' % film["year"],
        '  "musicBy": {"@type": "Person", "name": "Luca Moretti", "url": "%s/"}' % ORIGIN,
    ]
    if film["director"]:
        rows.append('  "director": {"@type": "Person", "name": "%s"}' % film["director"])
    if film["sameAs"]:
        rows.append('  "sameAs": [%s]' % ", ".join('"%s"' % s for s in film["sameAs"]))
    return ('<script type="application/ld+json">\n{\n'
            + ",\n".join(r.replace('  "@context"', '  "@context"', 1) for r in rows)
            + "\n}\n</script>")


def keep_only(html, slug):
    """Drop the other films' sections - this page is about one film."""
    kept = 0
    out = []
    pos = 0
    for m in re.finditer(r'<article class="score-project" data-project="([^"]+)"', html):
        end = html.index("</article>", m.start()) + len("</article>")
        if m.group(1) == slug:
            kept += 1
            continue
        out.append(html[pos:m.start()])
        pos = end
    out.append(html[pos:])
    if kept != 1:
        sys.exit("build-pages: no section for %s in index.html" % slug)
    html = "".join(out)
    # posters still on the shelf lead to the other films' own pages
    return re.sub(r'href="#scores/([a-z0-9-]+)"', r'href="/scores/\1/"', html)


def write(rel_path, html):
    path = os.path.join(SITE, rel_path, "index.html")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    print("  %-38s %6.1f KB" % (rel_path + "/index.html", len(html.encode()) / 1024))


def main():
    with open(os.path.join(SITE, "index.html"), encoding="utf-8") as f:
        index = f.read()
    if BUILT_MARK in index:
        sys.exit("build-pages: index.html looks like a built copy, not the source")

    print("building pages from index.html")
    urls = [ORIGIN + "/"]

    for film in FILMS:
        url = "%s/scores/%s/" % (ORIGIN, film["slug"])
        html = head_for(index, url=url, title=film["title"],
                        description=film["description"],
                        image_url="%s/%s" % (ORIGIN, film["poster"]),
                        extra_ld=film_ld(film, url))
        html = keep_only(html, film["slug"])
        write("scores/" + film["slug"], boot(html, "scores/" + film["slug"]))
        urls.append(url)

    for sec in SECTIONS:
        url = "%s/%s/" % (ORIGIN, sec["path"])
        html = head_for(index, url=url, title=sec["title"],
                        description=sec["description"],
                        image_url="%s/%s" % (ORIGIN, sec["image"]))
        write(sec["path"], boot(html, sec["route"]))
        urls.append(url)

    sitemap = ['<?xml version="1.0" encoding="UTF-8"?>',
               '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for u in urls:
        sitemap += ["  <url>",
                    "    <loc>%s</loc>" % u,
                    "    <changefreq>monthly</changefreq>",
                    "    <priority>%s</priority>" % ("1.0" if u.endswith(".com/") else "0.8"),
                    "  </url>"]
    sitemap.append("</urlset>")
    with open(os.path.join(SITE, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write("\n".join(sitemap) + "\n")
    print("  %-38s %d urls" % ("sitemap.xml", len(urls)))


if __name__ == "__main__":
    main()
