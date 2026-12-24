# Print and cut cost calculator

A single-page tool for quoting print jobs by square footage.

**[Open the calculator](https://habatrail.github.io/print-cost-calculator/)**

- **Simple view:** piece width and height plus a complexity rate per sq ft gives the printing cost per piece.
- **Detailed view:** adds bleed and gutter, material sheet size with automatic or manual yield, a sheet layout preview, quantity and spoilage, printing scaled to the area actually printed, and material cost (base cost plus a 20% minimum markup, or a final cost, per sheet or per job).

A second tab covers cutting by linear footage:

- **Simple view:** cut length, cut speed and an hourly rate gives cut time and cost per cut.
- **Detailed view:** multiple tool passes, each with its own path length, passes, plunges and a feed entered directly or worked out from RPM × flutes × chip load; job setup, load time per sheet, pull time per piece, tool changes and a rapids allowance; separate machine and operator rates; and a timeline of one sheet cycle and the whole job.

Rates and inputs are saved in the browser's local storage.

## Use it

Open `index.html` in any browser, or publish it with GitHub Pages:
Settings > Pages > Deploy from a branch > `main` / root.
