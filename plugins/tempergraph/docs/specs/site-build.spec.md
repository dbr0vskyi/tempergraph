# Site build

## Purpose

How the project site is built from its sources into a static site, and what the build refuses to publish: a page that holds a placeholder nobody filled, a link or a fragment that leads nowhere, a resource loaded from another host (but the site's analytics beacon), a page without the metadata that search engines and AI agents read, or a page that `llms.txt` does not list. Every page passes the same checks, and any problem fails the build.

## Depends on

- `release-content.spec.md`: the release content of a version and when it is consistent (RLC)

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

### SBD-B8 A release post from release content

WHEN a release has a date in `site/blog/releases.json` and release content ([RLC](release-content.spec.md)) THE build SHALL render its post as the summary, the highlights, the steps to take when upgrading and one line per note, with each full note folded in a `<details>` the lines link to.

- GIVEN a release with a date and consistent release content in its notes WHEN the build runs THEN its post leads with the summary and holds one folded full note for each note
- GIVEN a release with a date, notes that hold no `release` and a consistent written content file WHEN the build runs THEN its post is made from the file in the same way

### SBD-B9 A problem in the release content of a release

WHEN a release that has a date has release content that is not consistent ([RLC](release-content.spec.md)), has release content in its notes with no `title` or no `intro`, or is from 0.11.1 on and has no release content, THE build SHALL report a problem that names the version and the fault.

- GIVEN release content in which a note has no line WHEN the build runs THEN it reports that note
- GIVEN a release from 0.11.1 on with a date and no release content WHEN the build runs THEN it reports the version and the missing content
- GIVEN release content in the notes of a release with no `title` WHEN the build runs THEN it reports the missing title

### SBD-B10 The title and the intro of a release post

WHEN a release that has a date has release content THE build SHALL take the title and the intro of its post from the `title` and the `intro` of the content or, when the content is a written content file, which holds neither, from the release's record in `site/blog/releases.json`.

- GIVEN release content in the notes with a `title` and an `intro` and a record in `site/blog/releases.json` that holds other ones WHEN the build runs THEN the post has the title and the intro of the notes
- GIVEN a written content file and a record that holds a `title` and an `intro` WHEN the build runs THEN the post has those of the record

### SBD-B11 An older release without release content

WHEN a release before 0.11.1 that has a date has no release content THE build SHALL render its post from its change notes, with the title, the intro and the summary of its record in `site/blog/releases.json`.

- GIVEN a release before 0.11.1 with a record and no release content WHEN the build runs THEN its post is made from its notes and its record and the build reports no problem for it

### SBD-B12 A version without a date

WHEN an engine version has change notes and `site/blog/releases.json` holds no date for it THE build SHALL leave the version out of the blog and report no problem about it.

- GIVEN an engine version with change notes and no record in `site/blog/releases.json` WHEN the build runs THEN the blog holds no post for it and the build reports no problem about it
- GIVEN an engine version with change notes and a record in `site/blog/releases.json` that holds a date WHEN the build runs THEN the blog holds its post

### SBD-B13 A fault of any shape in release content is a problem

WHEN the release content of a release that has a date, in its notes or in a written content file, is not consistent ([RLC](release-content.spec.md)), whichever part is at fault and whatever shape that part has, THE build SHALL end by reporting each fault as a problem that names the version and the fault, never by a stack trace.

- GIVEN release content in the notes whose `upgrade` holds an item that is not an object WHEN the build runs THEN it prints a problem that names the version and the item, exits with status 1 and prints no stack trace
- GIVEN a written content file with a step that has no `text` WHEN the build runs THEN it prints a problem that names the version and the step, exits with status 1 and prints no stack trace
- GIVEN release content whose every part has its shape and that is consistent WHEN the build runs THEN it reports no problem for that release

## Acceptance criteria

- SBD-AC1 (SBD-B1): On a site with a page that still holds `{site}` after the build, the build reports that page and `{site}`
- SBD-AC2 (SBD-B2): On a site with a link to a page the build did not write, the build reports the page and the link
- SBD-AC3 (SBD-B3): On a site with a link to a fragment that no element of the linked page has as its `id`, the build reports the page and the fragment
- SBD-AC4 (SBD-B4): On a site with a page whose `script` loads from another host, the build reports the page and the address
- SBD-AC9 (SBD-B4): Every page of the built site loads the analytics beacon once, and the build reports nothing for it while it still reports a `script` from any other host
- SBD-AC5 (SBD-B5): On a site with an indexable page whose canonical link names another address, the build reports the canonical link
- SBD-AC6 (SBD-B6): On a site with an indexable page that `llms.txt` does not link, the build reports the page
- SBD-AC7 (SBD-B7): On a site with one problem, the build prints it on its error stream and exits with status 1
- SBD-AC8 (SBD-B8, SBD-B9): On a release with release content in which a note has no line, the build reports that note; on one from 0.11.1 on with no release content, it reports the missing content
- SBD-AC9 (SBD-B10): On a release whose notes hold a `title` and an `intro`, the post holds them, and on one with a written content file, the post holds the title and the intro of its record
- SBD-AC10 (SBD-B11): A release before 0.11.1 with no release content is rendered from its change notes and its record, and the build reports no problem for it
- SBD-AC11 (SBD-B12): On a site with an engine version that has change notes and no date, the build writes no post for it and reports no problem about it
- SBD-AC12 (SBD-B13): For each fault that makes release content not consistent in the definition of `release-content.spec.md`, among them a step that is not an object, a step with no `text` and a release with no summary, in the notes and in a written content file, the build prints a problem that names the version and the fault, exits with status 1 and prints no stack trace
