# Site build

## Purpose

How the project site is built from its sources into a static site, and what the build refuses to publish: a page that holds a placeholder nobody filled, a link or a fragment that leads nowhere, a resource loaded from another host (but the site's analytics beacon), a page without the metadata that search engines and AI agents read, or a page that `llms.txt` does not list. Every page passes the same checks, and any problem fails the build.

## Behaviours

### SBD-B1 A placeholder left unfilled

WHEN a built page still holds `{root}`, `{site}`, `{stat:`, `{{`, or the opening of an include, blog list or author card marker THE build SHALL report the page and the placeholder as a problem.

- GIVEN a built page that still holds `{site}` WHEN the build checks the site THEN it reports that page and `{site}`
- GIVEN a built page in which every placeholder was filled WHEN the build checks the site THEN it reports no placeholder

### SBD-B2 A link that leads nowhere

WHEN a built page links, by `href` or `src`, to a path on the site that no built file answers, or to an absolute path outside the site's base path THE build SHALL report the page and the link as a problem.

- GIVEN a link to a page that the build did not write WHEN the build checks the site THEN it reports the page and the link
- GIVEN a link to a folder that holds an `index.html` WHEN the build checks the site THEN it reports nothing for that link
- GIVEN a `mailto:` link WHEN the build checks the site THEN it reports nothing for that link

### SBD-B3 A fragment that matches nothing

WHEN a link to a built page names a `#fragment` that is the `id` of no element of that page THE build SHALL report the page and the fragment as a problem.

- GIVEN a link to a fragment that no element of the linked page has as its `id` WHEN the build checks the site THEN it reports the page and the fragment
- GIVEN a link to a fragment that an element of the linked page has as its `id` WHEN the build checks the site THEN it reports nothing for that link

### SBD-B4 A resource from another host

WHEN a built page loads a script, an image, a media source, a frame or a linked resource from an address that is not on the site THE build SHALL report the page and the address as a problem, except a `script` whose `src` is Cloudflare Web Analytics' cookieless beacon (`https://static.cloudflareinsights.com/beacon.min.js`), which the footer adds to every page to count visits.

- GIVEN a `script` whose `src` is an address on another host WHEN the build checks the site THEN it reports the page and the address
- GIVEN an `a` whose `href` is an address on another host WHEN the build checks the site THEN it reports nothing for that link
- GIVEN a `script` whose `src` is the analytics beacon WHEN the build checks the site THEN it reports nothing for it

### SBD-B5 Search and agent metadata

WHEN a built page that does not mark itself `noindex` has no title, no description, no canonical link equal to its own address, no Open Graph title, no Open Graph description, or an Open Graph URL that is not its own address THE build SHALL report each of them as a problem; a page's own address is the site's URL followed by its path without `index.html`.

- GIVEN a page whose canonical link names another address WHEN the build checks the site THEN it reports the canonical link
- GIVEN a page that marks itself `noindex` and has no description WHEN the build checks the site THEN it reports nothing for that page

### SBD-B6 The listing for agents

WHEN a built page that does not mark itself `noindex`, is not a blog post and is not the page of one command in the command reference has no link to its own address in `llms.txt` THE build SHALL report the page as a problem.

- GIVEN an indexable page of the site that `llms.txt` does not link WHEN the build checks the site THEN it reports the page
- GIVEN a blog post that `llms.txt` does not link WHEN the build checks the site THEN it reports nothing for that post

### SBD-B7 A problem fails the build

WHEN the build finds a problem THE build SHALL print it on its error stream and exit with status 1.

- GIVEN a site with one problem WHEN it is built THEN the problem is printed on the error stream and the exit status is 1
- GIVEN a site with no problem WHEN it is built THEN the exit status is 0

### SBD-B8 A release post with written content

WHEN a release has a file `site/blog/releases/<version>.json` THE build SHALL render its post as the written summary, highlights, upgrade steps and one line per note, with each full note folded in a `<details>` the lines link to, and SHALL report as a problem a note in no or in several lines, an id no note has, a breaking note or a note that needs an action that no upgrade step names, no summary, no highlight, or a line over 200 characters; WHEN a release from 0.11.1 on has no such file THE build SHALL report it as a problem; a release before 0.11.1 without the file renders as before.

- GIVEN a written file in which a note has no line WHEN the build runs THEN it reports that note
- GIVEN a release before 0.11.1 with no written file WHEN the build runs THEN it reports nothing for it and renders it as before

## Acceptance criteria

- SBD-AC1 (SBD-B1): On a site with a page that still holds `{site}` after the build, the build reports that page and `{site}`
- SBD-AC2 (SBD-B2): On a site with a link to a page the build did not write, the build reports the page and the link
- SBD-AC3 (SBD-B3): On a site with a link to a fragment that no element of the linked page has as its `id`, the build reports the page and the fragment
- SBD-AC4 (SBD-B4): On a site with a page whose `script` loads from another host, the build reports the page and the address
- SBD-AC9 (SBD-B4): Every page of the built site loads the analytics beacon once, and the build reports nothing for it while it still reports a `script` from any other host
- SBD-AC5 (SBD-B5): On a site with an indexable page whose canonical link names another address, the build reports the canonical link
- SBD-AC6 (SBD-B6): On a site with an indexable page that `llms.txt` does not link, the build reports the page
- SBD-AC7 (SBD-B7): On a site with one problem, the build prints it on its error stream and exits with status 1
- SBD-AC8 (SBD-B8): On a release with a written file in which a note has no line, the build reports that note; on one from 0.11.1 on with no written file, it reports the missing file
