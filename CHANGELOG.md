# Changelog

Versions are git tags (`vX.Y.Z`); install one with
`poetry add "git+https://github.com/pamfilico/crawlfast-sdk-python.git#vX.Y.Z"`. The version is also in
`pyproject.toml` and `crawlfast_sdk.__version__`: change all three together.

## v0.2.0

- `pulse()`: is the crawling moving (tasks that wait or run, nodes online).

## v0.1.0

- `CrawlfastService(api_url, api_key, operator_secret)`: `look_up_websites`, `website_status`, `read_pages`.
