---
paths:
  - "site/**"
  - "assets/**"
  - "plugins/tempergraph/engine/src/tempergraph/data/changelog/**"
  - ".github/workflows/pages.yml"
---

# The project site: keep search engines and AI agents in step

The site at https://tempergraph.dev/ is read by people, by search engines and by AI agents. A change to a page is not
done until what those readers get from it is true too. `python site/build.py` checks most of this and fails when
something falls behind; run it before every commit that touches the site.

## When a page is added, moved or removed

- Its `<head>` has `<!-- include: head -->`, a `<title>`, a `meta name="description"`, a `link rel="canonical"` to
  its own address (`{site}path/`), and `og:title`, `og:description` and `og:url` (the same address). The build
  checks each of these. A page that must not be indexed carries `meta name="robots" content="noindex"` instead.
- `site/llms.txt` lists it with one line saying what an agent finds there. The build fails while a page (other than a
  blog post, which the blog line covers) is missing from it.
- The sitemap, the RSS feed and the header's current-page mark are generated: never write them by hand.
- A page that links into another page's `#anchor` keeps working only while that id exists; the build checks it.

## When what the site says changes

- The JSON-LD in `site/index.html` (`SoftwareApplication`: description, version, download URL, licence) stays true to
  the README and the engine's `pyproject.toml`. Change them together.
- `site/llms.txt`'s summary paragraph and the home page's `meta description` and `og:description` say the same
  thing in different lengths; when the pitch changes, change all three.
- Figures cite their source and say what was measured; a changed figure changes everywhere it appears (home page,
  blog posts, README).
- `CITATION.cff` and `README.md` carry the site URL; a new domain or path changes them in the same change.

## When the engine is released

- A new change-note file in `plugins/tempergraph/engine/src/tempergraph/data/changelog/` becomes a blog post. Add
  its date (and, if useful, a `title` and `intro` in plain words) to `site/blog/releases.json`; the build fails
  while the date is missing. The Pages workflow runs on change notes, so the post goes live with the release.
- Every post has an author from `site/blog/authors.json`; the build fails on an unknown one. A post a person did
  not write (a release post) carries the automated author, never a person's name.

## Never

- Load a script, stylesheet, font or image from another host, or add a tracker or cookie: the build refuses
  third-party resources and the footer promises none.
