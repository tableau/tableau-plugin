## AWS Quick plugin development

Follow instructions if you are working on features and bug fixes for the next version of the plugin

* Install dependencies: `python3 -m pip install -r build/requirements.txt`
* Build plugin: `python3 build/build.py quick` outputs to `./dist/quick`. The variant argument is not used.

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

Rebuild plugin, then open each skill, choose **Edit**, replace its files with the new
folder, and **Publish**. Everyone you shared it with moves to the new version.
