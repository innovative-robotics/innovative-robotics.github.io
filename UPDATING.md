# How to update the website

The whole site is **one scrolling page**. Everything you see on it comes from
a few plain-text files in the [`_data`](_data) folder. You never need to touch
HTML. After you save a change, GitHub rebuilds the site automatically and it is
live in about a minute.

## Two ways to edit

**A. Directly on GitHub (no setup).** Open a file below on github.com, click
the pencil icon, make your change, and press **Commit changes**.

**B. With forms in Pages CMS (optional, free).** Go to
<https://app.pagescms.org>, sign in with GitHub, and pick this repository. You
get forms for people, publications, news, etc., and can upload photos by
dragging them in. Saving there commits to GitHub for you. (The forms are set up
in [`.pages.yml`](.pages.yml).)

## Where everything lives

| To change...                                   | Edit this file                                 |
| ---------------------------------------------- | ---------------------------------------------- |
| Section text, headings, menu labels, order     | [`_data/sections.yaml`](_data/sections.yaml)   |
| Team members and alumni                        | [`_data/people.yaml`](_data/people.yaml)       |
| Publications                                   | [`_data/sources.yaml`](_data/sources.yaml)     |
| YouTube videos                                 | [`_data/videos.yaml`](_data/videos.yaml)       |
| Media / press items                            | [`_data/news.yaml`](_data/news.yaml)           |
| Lab space and facilities                       | [`_data/resources.yaml`](_data/resources.yaml) |
| Funding logos                                  | [`_data/funding.yaml`](_data/funding.yaml)     |
| Lab name, email, footer icons                  | [`_config.yaml`](_config.yaml)                 |
| Team group names and their order               | [`_data/roles.yaml`](_data/roles.yaml)         |
| Colors and fonts                               | top of [`assets/css/site.css`](assets/css/site.css) |

Every file starts with a short comment explaining its fields.

## Common tasks

### Add a new lab member
1. Upload their photo to [`images/members`](images/members) (on GitHub:
   **Add file → Upload files**). Square photos look best. No photo? Skip this:
   the site shows their initials instead.
2. In `_data/people.yaml`, copy an existing person's block, paste it in, and
   change the details:
   ```yaml
   - name: Jane Doe
     role: phd
     title: PhD Student
     photo: images/members/jdoe.jpg
     bio: Jane is a 1st year PhD student working on soft robots.
   ```

### Someone graduates
Change their `role:` to `alumni`. They move to the Alumni list.

### Highlighted undergrads
Undergraduates are listed in `_data/undergrads.yaml` (Pages CMS: **Highlighted
undergrads**), separately from the photo cards in `people.yaml`. Each has a
`name`, `years` (e.g. "2023–2026"), a list of `highlights`, and optionally
`now` (where they went next).

### Publications are added automatically
Every Monday the **Auto Cite** GitHub Action looks up all of Petras's papers in
[OpenAlex](https://openalex.org) (by the ORCID in `people.yaml`) and adds any
new ones to `_data/sources.yaml`, marked `auto: true`. When it adds a paper it
opens a GitHub issue assigned to Petras (GitHub emails it) with a link to the
paper and a reminder to upload an image. Preprints are included (marked
`preprint: true`) and hidden automatically once the published version shows up.
Datasets and papers with no DOI are skipped. You can also run it any time from the Actions tab
(Auto Cite, then "Run workflow").

To keep a paper off the site, set `hidden: true` on its entry (in Pages CMS,
tick **Hide this paper on the website**). Don't delete the entry, or it will be
added back the next week.

### Add a publication by hand
For a paper OpenAlex doesn't know about, add its DOI to `_data/sources.yaml`:
```yaml
- id: 10.1109/LRA.2023.3290796
```
That's it. The **Auto Cite** GitHub Action looks up the title, authors, venue
and date and adds the paper to the site a few minutes later. You can
optionally add an `image`, `tags`, and `extra-links` (paper PDF, video, etc.);
see the existing entries for examples. Don't edit `citations.yaml` by hand;
it's generated.

To give a paper a picture, upload a file to
[`images/publications`](images/publications) and point to it:
```yaml
- id: 10.1109/LRA.2023.3290796
  image: /images/publications/tower.jpg
```
In Pages CMS, open **Publications (add a DOI)**, pick the paper, and use the
**Image** field to upload a picture. (A picture hosted on another site goes in
**Image web address** instead; the Image field only accepts uploaded files.) The picture shows a few minutes after
the Auto Cite action runs.

### Each person's Publications button
The button shows that person's 3 newest and 3 most cited papers. For anyone
with an ORCID in `people.yaml`, these come from [OpenAlex](https://openalex.org)
(a free, open index of research papers) and cover everything linked to their
ORCID, not just this site's list:
```yaml
  links:
    orcid: 0000-0002-8528-4449
```
The **Person Publications** GitHub Action refreshes them every Monday and
whenever `people.yaml` changes, or on demand: **Actions → Person Publications →
Run workflow**. No account or key is needed. Tip: people should make sure their
papers are attached to their ORCID record (orcid.org); OpenAlex picks them up
from there and from publishers.

For people without an ORCID, the button shows papers from this site's own
publication list (`sources.yaml`), matched by author name. If someone publishes under a different spelling, add
it to their entry in `people.yaml`:
```yaml
  also_published_as: ["P. Swissler"]
```

Citation counts (used for each person's "most cited" list) are refreshed from
[OpenAlex](https://openalex.org) every Monday. To refresh now, open the
**Actions** tab, pick **Auto Cite**, and click **Run workflow**.

### Add a video
Add the YouTube code (the part after `v=` in the address) to `_data/videos.yaml`.

### Add a news item
Add a block at the top of `_data/news.yaml` with a `title`, `link`, and
optionally `source` and `date` (like `2026-12-10`).

### Funding award numbers
To list award numbers under a sponsor's logo, add them to that sponsor in
`_data/funding.yaml` (Pages CMS: **Funding**, then **Award numbers**):
```yaml
- name: National Science Foundation
  awards:
    - CMMI-2345678
```
Leave out dollar amounts.

### Hide, show, or reorder a section
In `_data/sections.yaml`, set `hidden: true` to hide a section, or move its
whole block up or down to reorder. The "Open Positions" section is already
there, hidden; set `hidden: false` when you are recruiting.

### Writing text
Text fields understand Markdown: `**bold**`, `*italic*`,
`[link text](https://example.com)`. Leave a blank line between paragraphs.
In YAML, keep the indentation the same as the lines around it; if a line
contains a colon followed by a space, wrap the text in quotes.

### Dates in the footer
The footer shows two dates, both set automatically. Nothing to edit:
- **Site last updated** moves to today whenever you change anything on the
  site (a Pages CMS edit, an upload, a merged pull request). The
  **Site Updated** GitHub Action writes it to `_data/site_updated.yaml`.
  The weekly publication refreshes don't count as an update.
- **Publications last refreshed** is the last time the **Person Publications**
  action fetched everyone's papers from OpenAlex (every Monday). It's stored
  in `_data/publications_refreshed.yaml`.

## If something breaks
If the site stops updating after an edit, it's almost always a YAML
indentation mistake. Open the **Actions** tab on GitHub to see the failed build
and the file/line it complains about, or just undo your last commit.

## Previewing locally (optional, for developers)
```sh
bundle install
bundle exec jekyll serve
```
Then open <http://localhost:4000>.
