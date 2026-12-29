# Changelog

Versions are git tags (`vX.Y.Z`); install one with
`poetry add "git+https://github.com/pamfilico/crawlfast-sdk-python.git#vX.Y.Z"`. The version is also in
`pyproject.toml` and `crawlfast_sdk.__version__`: change all three together.

## v0.6.0

- `read_pages("socials", …)`: the social accounts a website links to (Facebook, Instagram, LinkedIn, YouTube, TikTok, X), with
  on how many pages. Share buttons, plugins and posts are left out.

## v0.5.0

- `read_pages("metadata", …)`: what each saved page tells search engines: title, description, headings, canonical link,
  languages, structured data, the questions its FAQ answers. `homepage_only` and `one_language` work as for text.

## v0.4.0

- `queue_sitemap_read(url=… | website_id=…)` and `sitemap_read(read_id)`: a website's sitemap and the languages it is in,
  read by crawlfast's machines; nothing is crawled. `website_sitemap(website_id)`: what crawlfast keeps of it.
- `read_pages("text", …, one_language=True)`: one address per page, the English one when there is one.

## v0.3.0

- `read_pages("text", …)`: the words on each saved page; `homepage_only` reads only homepages.

## v0.2.0

- `pulse()`: is the crawling moving (tasks that wait or run, nodes online).

## v0.1.0

- `CrawlfastService(api_url, api_key, operator_secret)`: `look_up_websites`, `website_status`, `read_pages`.
