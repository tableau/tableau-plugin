# Tableau

Explore Tableau content and create or modify Tableau workbooks and data apps
from Quick, through Tableau's hosted MCP server.

## What it does

This plugin connects Quick to your Tableau Cloud or Tableau Server site and
adds skills for common Tableau work: finding and showing existing views and
dashboards, creating and publishing workbooks and data apps, and reviewing
dashboard design and datasource quality. Each skill's `SKILL.md` describes
what it covers.

## How to use it

Ask Quick in plain language, for example:

- "Show me the Superstore sales dashboard."
- "Add a monthly profit trend to the Regional Sales workbook and republish it."
- "Build a data app that shows our top 10 accounts by pipeline."
- "Critique the Executive Overview dashboard."

Quick picks the matching skill and calls the Tableau MCP tools it needs.

## Setup

* Download and Install AWS Quick Desktop from https://aws.amazon.com/quick/desktop/
* Go to browser. Login to Tableau Cloud Site and keep the tab opened
* Open AWS Quick Desktop
* In the left menu. Select Customize, Plugins, Browse All. Search "Tableau" and install the plugin
* In the left menu. Select Customize, Connectors.
    * In the list of installed connectors. Select Tableau, Sign In. It opens browser.
    * Login to AWS Quick Web. It redirects to a page requesting to approve permissions. Select Allow.
    * It redirects to AWS Quick Web. Select Open AWS Quick Desktop
    * Tableau connector status is "Connected and ready to use with your agents"

## Plugin development

Follow instructions if you are working on features and bug fixes for the next version of the plugin

* Do not install the public connector and the public plugin from Setup section
* Install dependencies: `python3 -m pip install -r build/requirements.txt`
* Build plugin: `python3 build/build.py quick`. It writes output to `./dist/quick`

### 1. Add the connector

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

### 2. Add the skills

Open **Customize > Skills**, choose **Create**, then **From file**, and select `tableau-skills.zip`. Validate that one
zip installs every skill in it.

To share the skills with your team, choose **Publish** and **Share** on each one. People you
share with also need the connector. Note: it fails to publish tableau-workbook-authoring
because the file is too large.

### 3. Update the skills

Rebuild with `python3 build/build.py quick`, then open each skill, choose **Edit**, replace its files with the new
folder, and **Publish**. Everyone you shared it with moves to the new version.
