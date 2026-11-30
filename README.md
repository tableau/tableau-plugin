# Tableau for Amazon Quick

Amazon Quick has no plugin format, so Tableau is set up in two parts:

1. a **connector** to the Tableau MCP server, which gives Quick the Tableau
   tools; and
2. the **Tableau skills**, which teach Quick how to use them.

| Path | What it is |
|---|---|
| `connector/mcp.json` | MCP server config for the connector |
| `tableau-skills.zip` | every skill below, one folder each |
| `skills/<skill>/` | the same skills, unzipped |

Each skill folder is self-contained: its `SKILL.md` plus the references and
scripts it uses.

- `tableau-about`
- `tableau-content-viewer`
- `tableau-dashboard-advisor`
- `tableau-data-app-authoring`
- `tableau-data-quality-sentinel`
- `tableau-viz-critique`
- `tableau-workbook-authoring`

## Before you begin

- **Amazon Quick on desktop.** Skills and local connectors are managed under
  **Customize**, and the skills' scripts run with Quick's **Code Execution**
  system tool. Turn that tool on under **Customize > Connectors**.

## 1. Add the Tableau connector

In Quick desktop application, open **Customize > Connectors**, choose **Create**, then **Create
local connector**, expand **Paste JSON**. Input the JSON config content displayed after this
paragraph, set the environment variable values to authenticate to your Tableau Cloud Site,
and select **Apply**. Scroll down, change **Timeout (seconds)** to 300,
select **Add MCP**. In the popup window, select **Add server**.

JSON config
```
{
  "mcpServers": {
    "Tableau": {
      "command": "npx",
      "args": ["-y", "@tableau/mcp-server@latest"],
      "env": {
        "SERVER": "https://example.online.tableau.com",
        "SITE_NAME": "",
        "PAT_NAME": "",
        "PAT_VALUE": ""
      }
    }
  }
}
```

Wait few minutes for node to start the local mcp server. Select **Tableau** in the list of connectors
to open a details page, expand **Read tools** to see a list of available mcp api functions.

The connector works only while this machine is on.

## 2. Add the skills

Open **Customize > Skills**, choose **Create**, then **From file**, and select
`tableau-skills.zip`. (VERIFY that one zip installs every skill in it. If
Quick takes one skill per upload, choose **From folder** instead and add each
folder under `skills/`.) Review each skill, then **Publish** it.

To share the skills with your team, choose **Publish** and **Share** on each one. People you
share with also need the connector. Note: it fails to publish tableau-workbook-authoring
because the file is too large.

## Try it

- `What can you do with Tableau?`
- `Show me the regional sales dashboard.`
- `Explain the largest trends in this view.`
- `Advise me on how to design an executive dashboard for regional sales performance.`
- `Review this dashboard and prioritize its three highest-impact improvements.`
- `Run a metadata quality scan on the Sales datasource.`

## Updating

Rebuild with `python3 build/build.py quick`, then open each skill, choose
**Edit**, replace its files with the new folder, and **Publish**. Everyone you
shared it with moves to the new version.
