# Claude Public

* Available connectors and plugins

https://claude.ai/directory?q=tableau
https://claude.com/marketplace/connectors/tableau
https://claude.com/marketplace/plugins/tableau

* Login Salesforce SSO. Submit a plugin in Claude Directory: https://claude.ai/directory/manage

## Install Plugin in Claude CLI

* Refresh marketplace content

```
claude plugin marketplace update anthropic-plugin-directory
```

* Find plugin

```
claude plugin list --available --json | grep pluginId | grep -i tableau
      "pluginId": "tableau@anthropic-plugin-directory",
```

* Install plugin

```
claude plugin install tableau@anthropic-plugin-directory
```

* List installed files

```
find ~/.claude/plugins/cache/anthropic-plugin-directory/tableau
```

## Install Plugin in Claude Desktop

* Open Claude Desktop
* Select Plugins. Search tableau
* Select Tableau Connector & Skills. Select Add.
* Select Connect. It opens a browser tab to login to Tableau Cloud Site
* Login and approve MCP permissions
* Select Connect and open desktop app

## Tests

Executed in Claude 19.9903.1 (f254c3) 2026-12-10, Tableau Plugin v1.3.0 (Dec 1), Claude Sonnet 5.5

* Test 1: Show me the Superstore sales dashboard
    * Skills: tableau-content-viewer
    * Shows static image of dashboard
    * Shows link to open dashboard in Tableau Cloud
* Test 2: Recommend a dashboard design to track KPI of Superstore Datasource
    * Skills: tableau-dashboard-advisor
    * Shows section Brief. It includes Audience, Decisions, Target, Layout
    * Shows table "What the datasource supports" with columns Needed For, Field, Status
    * Shows table "KPI hierarchy (top band)" with columns KPI, Definition, Comparison, Favorable
    * Shows table "Layout (single page, 12-column grid)" with columns Zone, Size, Content
    * Test 2.1: Build markdown handoff spec
        * Outputs superstore_kpi_dashboard_spec.md with sections
            * Brief
            * Data evidence
            * Question map
            * KPI hierarchy (Page 1, top band)
            * Layout
            * Controls and actions
            * Visual system
            * Responsive behavior
            * Implementation notes
            * Risks and open decisions
    * Test 2.2: Render visual wireframe
        * Outputs html page 1 and 2
        * Opens browser tab. Select page 1 or 2 to view rendered page
    * Test 2.3: Build implementation checklist
        * Outputs superstore_implementation_checklist.md with sections
            * Decisions to confirm before building
            * Data validation
            * Calculations and parameters
            * Page 1 worksheets
            * Page 2 worksheets (Diagnostics)
            * Dashboard layout
            * Filters and actions
            * Visual system
            * Testing
            * Conditional work (only if the field is supplied)
            * Publish and handoff
* Test 3: Evaluate data quality of Superstore Datasource
    * Skills: tableau-data-quality-sentinel
    * Shows Overall score: 92.5 / 100 (A-)
    * Shows table with columns Domain, Score, Grade, Findings
    * Shows Findings metadata.no_source_description, metadata.no_tags, metadata.uncertified
    * Shows Quick wins
    * Shows Not assessed
* Test 4: Critique Overview dashboard in Superstore workbook
    * Skills: tableau-viz-critique
    * Shows Score: 6.6 / 10 — “Data With Its Shirt Tucked In”
    * Shows table with columns Domain, Score, Evidence
    * Shows Recommendations
* Test 5: Create a workbook from the Superstore datasource with a bar chart of Sales by Sub-Category, sorted descending
    * Skills: tableau-workbook-authoring
    * Uses the chart catalog template ranking-ordered-bar instead of hand-writing the workbook XML 
    * Publishes a new workbook to Personal Space
    * Shows static image of a bar chart with one bar per sub-category, sorted from highest to lowest sales 
    * Shows link to open the workbook in Tableau Cloud
    * Test 5.1: Add Region as a color breakdown
        * Updates the same workbook (same link) without searching for it again
        * Shows bars stacked and colored by Region, still sorted descending
    * Test 5.2: Add a filter on Category
        * Republishes with a multi-select Category filter, all values included by default
        * Region colors and sort are kept
    * Test 5.3: Add a dashboard with a Sales KPI and the bar chart, where clicking a bar filters the KPI
        * Builds the KPI from the kpi-text catalog template
        * Adds a dashboard to the same workbook with the KPI and the bar chart
        * Clicking a bar filters the KPI to that sub-category; clearing the selection restores the total
        * Shows dashboard image and link
* Test 6: Copy the Superstore workbook in project Samples to my Personal Space as "Superstore Copy"
    * Skills: tableau-workbook-authoring
    * Copies the named workbook, not one created earlier in the session
    * Publishes as a new workbook; the original is unchanged
    * Copy has the same views as the original
    * Shows link to the copied workbook
* Test 7: Build a data app on the Superstore datasource that shows monthly Profit Ratio by Region, highlighting regions below 10%
    * Prerequisites: Open Site Settings, Packages, select "Allow packages on this site"
    * Skills: tableau-data-app-authoring
    * Scaffolds the app, wires the Superstore datasource into the workbook, and writes the app code itself
    * Publishes the app as a new workbook to Personal Space
    * App shows Profit Ratio by month for each region, with a 10% reference line and months below 10% highlighted.
    * Central is below 10%. South, East, and West are above 10%
    * Shows link to the published app
    * Test 7.1: Change the theme to dark mode and add a title stating the takeaway
        * Changes only the app's code and styles, then republishes the same app (same link)
        * Title states the takeaway from the live data (e.g. which region is below 10% most often)
    * Test 7.2: Add a weather API for each region's headquarters city
        * If the site allows no external origins, doesn't publish the weather version and tells the user a site admin must allow the API's origin
        * If the origin is allowed, declares it in the app and republishes
    * Test 7.3 (new chat): Tell me about the Superstore Profit Ratio App
        * Downloads the published app and reads its Resources/.agents/ docs before answering
        * Describes what the app shows, its data source, and its limits Before running Tests 5–7, delete workbooks left over from earlier runs (Superstore Copy, the bar chart workbook, the Profit Ratio app) so name conflicts don't change the results.

### Benchmarking Tests

* Test 1: Copy Superstore workbook from project Samples to my Personal Space. In the Superstore workbook in my Personal Space, add a view ranking Sub-Categories by profit ratio (profit / sales), flag money-losing sub-categories in red, and add a reference line at the overall profit ratio.
    * Skills: tableau-workbook-authoring
    * Creates workbook Superstore in Personal Space
    * Adds view "Sub-Category Profit Ratio"
    * Shows link to open Workbook View
* Test 2: Copy workbook "World Indicators" from project Samples to my Personal Space. Using the "World Indicators" workbook in my Personal Space, add a scatter of GDP per capita vs life expectancy, color by region, size by population, add a trend line, and split into small multiples by region.
    * Skills: tableau-workbook-authoring
    * Creates workbook "World Indicators" in Personal Space.
    * Adds view "GDP vs Life Expectancy"
    * Shows link to open Workbook View
    * There is a graph per Region: Africa, Asia, Europe, Middle East, Oceania, The Americas
* Test 3: Copy Superstore workbook from project Samples to my Personal Space. In the Superstore workbook in my Personal Space, build an executive-summary dashboard with KPI tiles for Sales, Profit, and Profit Ratio plus a monthly sales trend, alongside the existing regional breakdown.
    * Skills: tableau-workbook-authoring
    * Creates workbook Superstore in Personal Space
    * Adds view "Executive Summary"
    * Shows link to open Workbook View
    * There are numbers of Sales, Profit, Profit Ratio. There is a line chart of monthly sales 2023-2027 and $0-$120,000. There is a USA map with sales by State
* Test 4: In the Bolt Bikes workbook, turn the revenue view into a dual-axis chart showing revenue as bars and order count as a line, and add a Top-N products parameter.
    * TODO: Fix test. The workbook is not found
* Test 5: In the Top Player Performance workbook, add a 'goals per 90 minutes' metric and show the top 15 players by it, filtered to a meaningful minimum of minutes played.
    * TODO: Fix test. The workbook is not found
* Test 6: Create a new workbook showing monthly Sales vs Profit as a dual-axis line, with a reference line for 3-month moving average of sales
    * Skills: tableau-workbook-authoring
    * Creates workbook "Monthly Sales vs Profit" in Personal Space
    * Shows link to open Workbook View
    * There is a line chart with a line for Profit and a line for Sales
    * There is a line chart for Sales 3-month moving average
* Test 7: Build a new HR dashboard: attrition rate by department, a headcount trend over time, and a tenure distribution.
    * TODO: Fix test. Builds a dashboard in Claude, nothing in Tableau Cloud. Not clear what is used as the input data.
* Test 8: Create a new workbook from superstore that visualizes the distribution of profit % across product categories (box plot or histogram).
    * Skills: tableau-workbook-authoring
    * Creates workbook "Superstore Profit % Distribution by Category" in Personal Space and view "Profit % Distribution"
    * There is a box plot chart with 3 values: Furniture, Office, Technology
* Test 9: Create a new workbook from the World Indicators datasource, with a filled map showing GDP by country, controlled by a Year parameter.
    * Creates workbook "World Indicators - GDP Map" in Personal Space and view "GDP by Country"
    * There is a world map with the USA in 1st place and China in 2nd place for year 2012
    * There is a Year dropdown with values 2000-2012
* Test 10
    * Prerequisites: Attach file bench/fixtures/AC10/billboard_top_100.csv
    * Prompt: Using the attached Billboard Hot 100 #1s file, analyze how song length and BPM changed by decade, genre share over time, and the artists with the most cumulative weeks at #1; compose it into a tableau dashboard.
    * Skills: tableau-workbook-authoring
    * Creates workbook "Billboard Hot 100 #1s - Length, Tempo, Genre and Dominance" and view "Billboard #1s: Length, Tempo, Genre and Chart Dominance"
    * CSV file appears as embedded data sources billboard_no1_genres and billboard_no1_songs
    * There are 4 charts: Song Length by Decade, Tempo by Decade, Genre Share by Decade, Top Artists by Weeks at Number One
