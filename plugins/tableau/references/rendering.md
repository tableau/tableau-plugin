# Render published Tableau content

Render the published or target Tableau view using the least expensive path
that satisfies the user’s intent. Reuse workbook IDs, view IDs, and URLs
already resolved during the current task.

## Choose the render path

Rendering: use a static image. Reuse workbook IDs, view IDs, and URLs already
resolved during the current task.

1. Static image.
   Give the user the full direct `/t/SITE/views/...` URL as a Markdown
   hyperlink, e.g. `[<view name>](https://HOST/t/SITE/views/WORKBOOK/VIEW?...)`,
   then call `get-view-image` once with `viewId` (the resolved
   view LUID) and `format: "PNG"` and handle the result as described in
   [Download the PNG immediately](#download-the-png-immediately).

## Download the PNG immediately

`get-view-image` returns either an inline image or a
`resource_link` holding a short-lived presigned URL. The URL expires quickly,
so any delay between receiving it and fetching it can lose the render.

- **Before calling**, pick the output path, e.g.
  `<temp-dir>/<view-luid>.png`, so nothing is left to work out afterwards.
- **Inline image:** it's already in the chat; don't download it.
- **`resource_link`:** downloading it is the very next action. Don't call
  any other tool, read a reference file, write to the user, or reason about
  the result first. Download with a direct HTTP client, not a browser:

  ```bash
  curl -sSfL -o "<temp-dir>/<view-luid>.png" "<url>"
  ```

  If `curl` isn't available, use
  `python3 -c "import sys,urllib.request; urllib.request.urlretrieve(sys.argv[1], sys.argv[2])" "<url>" "<temp-dir>/<view-luid>.png"`.
  Run the download in the shell (the host's bash or code-execution tool).
  Never pass the URL to a built-in web fetch tool: the presigned URL is
  about 2,000+ characters and the host's fetch rejects it as too long. If no
  shell tool is available, or both `curl` and Python fail, treat the PNG
  path as failed instead of trying a fetch tool.
- **After downloading**, check the file is a non-empty image, then show it
  to the user: embed it in the reply as a Markdown image that uses its absolute path, e.g. `![<view name>](/absolute/path/to/render.png)`, so the user sees the picture.
- **If the download fails because the URL expired**, call
  `get-view-image` once more and download the new URL
  straight away. This is the only exception to calling it once. If that also
  fails, treat the PNG path as failed.

## Resolve the target view

Prefer IDs and URLs returned by the current task’s publish result.

When `publish-workbook` returns a list of views:

1. Select the view whose name matches the worksheet or dashboard created or
   edited for the user.
2. Use that view’s LUID directly.
3. Do not search for the workbook or list its views again.

If the publish result contains only a workbook and default-view ID, use the
default view unless the user requested another named view.

Search or list views only when the current task has not already resolved the
target view.

## Build a direct view URL

Convert a Tableau application-shell URL:

`https://HOST/#/site/SITE/views/WORKBOOK/VIEW`

to:

`https://HOST/t/SITE/views/WORKBOOK/VIEW`

Preserve URLs already using `/t/SITE/views/...` or `/views/...`.

For Pulse metric URLs such as:

`https://HOST/pulse/site/SITE/metrics/METRIC_ID`

preserve the URL unchanged.

For a specific view, merge these query parameters before any fragment:

- `:showVizHome=no`
- `:embed=yes`
- `:toolbar=no`
- `:tabs=no`

Example:

`https://HOST/t/SITE/views/WORKBOOK/VIEW?:showVizHome=no&:embed=yes&:toolbar=no&:tabs=no`

Use `:tabs=yes` only when intentionally rendering a tabbed workbook rather
than one specific view.

## Failure handling

- Attempt each available render path at most once.
- Use this fallback order:
  hyperlink plus `get-view-image` PNG.
- Do not retry tools that report unknown, unavailable, or disabled.
- If the PNG also fails, still give the direct URL hyperlink and briefly
  identify which rendering capabilities were unavailable.
- Do not let rendering failure obscure a successful workbook publication.

## Success criteria

Rendering is complete when one of the following is true:

- the user has the direct URL as a hyperlink and a PNG of the view shown in
  the chat; or
- every render path failed and the user has the direct URL hyperlink with a
  concise explanation.

Report the rendered view’s name and preserve the workbook LUID, view LUID,
project LUID, and direct URL for follow-up edits.
