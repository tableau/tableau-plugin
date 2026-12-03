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
