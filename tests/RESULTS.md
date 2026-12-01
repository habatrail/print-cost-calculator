# Test results

Run on 2026-11-30 against `index.html` in Chromium (Playwright). Each result is checked against figures worked out separately in `tests/run_tests.py`, not read back from the page's own code.

**106 checks: 100 passed, 5 failed, 1 for review.** 28 are normal use and 78 are edge cases.

## Findings

1. **Negative numbers are accepted in some fields and lower the price.** A rate of -15 in the Print rate list gives -$90.00 for a 24 x 36. In Cutting, a negative path length, feed, plunge count or time per plunge is used in the math (for example, path -48 drops the sheet total from $24.96 to $13.92). Every other number field already treats negatives as 0. Suggested fix: treat negatives as 0 in these fields too, and flag them like a zero feed is flagged.
2. **For review: changing units does not convert numbers already entered.** Switching length from in to mm keeps 48 as 48, so it now means 48 mm and the sheet total drops from $36.00 to $30.03. This is fine if units are picked first, but you may prefer the page to convert existing values, or to warn.
3. Everything else passed, including the dollar math for both calculators, yield and rotation, partly filled last sheets, spoilage, full-sheet billing, the 20% minimum markup, whole-job material, speeds and feeds from RPM x flutes x chip load, tool change counting, very large and very small jobs, blank and zero inputs, typed HTML being shown as plain text, saving and reset, copy summaries, and phone to desktop layouts with no sideways scrolling.

Not covered: the Google web font could not load in the offline test browser, so fallback fonts were used. Clipboard copy was tested with permission granted; some browsers may still block it.

## All checks

### Print, Simple

| Result | Type | Check | Expected | Actual |
|---|---|---|---|---|
| PASS | normal | 24 x 36 at Standard $15 | $90.00 | $90.00 |
| PASS | normal | 48 x 96 at Complex $20 | $640.00 | $640.00 |
| PASS | normal | 24 x 24 at Simple $10 | $40.00 | $40.00 |
| PASS | edge | Tiny 0.5 x 0.5 at $10 | $0.02 | $0.02 |
| PASS | edge | Huge 1000 x 1000 at $15 | $104,166.67 | $104,166.67 |
| PASS | edge | Width 0 | $0.00 | $0.00 |
| PASS | edge | Width 0: no NaN/Infinity/undefined shown | none | none |
| PASS | edge | Blank width and height | $0.00 | $0.00 |
| PASS | edge | Blank inputs: no NaN/Infinity/undefined shown | none | none |
| PASS | edge | Negative width (-24) | $0.00 (negatives ignored) | $0.00 |
| PASS | edge | Rate set to $0 | $0.00 | $0.00 |
| FAIL | edge | Negative rate (-15) | $0.00 or rejected | -$90.00 (Negative rates are accepted and give a negative price) |
| PASS | edge | HTML typed into a rate name is shown as text | no injected element | none |
| PASS | edge | Delete every rate | 1 rate left, delete disabled | 1 left, disabled=True |
| PASS | edge | After deleting rates: no NaN/Infinity/undefined shown | none | none |
| PASS | normal | Add a rate selects it | 4 rates, new one selected | 4 rates, selected index 3 |

### Print, Detailed

| Result | Type | Check | Expected | Actual |
|---|---|---|---|---|
| PASS | normal | 12 x 12 on 48 x 96, qty 100 | 21 up, $328.26/sheet, 5 sheets, printing $1,641.31 | 21 up, $328.26/sheet, 5 sheets, printing $1,641.31 |
| PASS | normal | 4 x 6 on 13 x 19, qty 500 | 8 up, $22.14/sheet, 66 sheets, printing $1,452.64 | 8 up, $22.14/sheet, 66 sheets, printing $1,452.64 |
| PASS | normal | 24 x 36 on 48 x 96, qty 7 | 3 up, $274.71/sheet, 3 sheets, printing $732.55 | 3 up, $274.71/sheet, 3 sheets, printing $732.55 |
| PASS | normal | 18 x 24 with 0.5 in gutter | 6 up, $276.60/sheet, 7 sheets, printing $1,936.21 | 6 up, $276.60/sheet, 7 sheets, printing $1,936.21 |
| PASS | edge | Spoilage 0 | 21 up, $328.26/sheet, 5 sheets, printing $1,563.15 | 21 up, $328.26/sheet, 5 sheets, printing $1,563.15 |
| PASS | edge | Quantity of 1 | 21 up, $328.26/sheet, 1 sheets, printing $31.26 | 21 up, $328.26/sheet, 1 sheets, printing $31.26 |
| PASS | edge | Quantity 1,000,000 | 21 up, $328.26/sheet, 50000 sheets, printing $16,413,085.94 | 21 up, $328.26/sheet, 50000 sheets, printing $16,413,085.94 |
| PASS | edge | Piece bigger than sheet: no NaN/Infinity/undefined shown | none | none |
| PASS | edge | Piece bigger than sheet (60 x 100 on 48 x 96) | 0 up, warning, $0.00 | Piece does not fit on this sheet. / $0.00 |
| PASS | edge | Piece exactly the sheet size, no bleed or margin | 1 up | 48 × 96 in sheet, 1 up, 100 pcs on 100 sheets before spoilage |
| PASS | edge | Piece 0.001 in too big after bleed | 0 up | 48 × 96 in sheet, 0 up |
| PASS | edge | Manual yield higher than fits (50 vs 21) | warning shown | Calculated layout fits 21. Your yield is higher than a straight grid allows; check the imposition. |
| PASS | edge | Manual yield 0: no NaN/Infinity/undefined shown | none | none |
| PASS | edge | Manual yield 0 | $0.00 per piece, no crash | $0.00 |
| PASS | normal | Manual yield 10 used for price | $156.32 | $156.32 |
| PASS | edge | Quantity 0 | asks for pieces needed | Enter pieces needed for job totals |
| PASS | edge | Quantity 0: no NaN/Infinity/undefined shown | none | none |
| PASS | edge | Fractional quantity 10.7 | treated as 10 (11 printed with 5% spoilage) | 11 (10 + 5% spoilage) |
| PASS | normal | Full sheet billing | $480.00/sheet, printing $2,400.00 | $480.00, $2,400.00 |
| PASS | normal | Material $10 + 35% per sheet | $13.50/sheet, $67.50 for 5 sheets | $13.50, $67.50 |
| PASS | edge | Markup below 20% (15%) | raised to 20%: $12.00 + warning | $12.00 / $10.00 + 20% = $12.00 per sheet. Markup below 20% is raised to 20%. |
| PASS | edge | Markup left blank | uses 20%: $12.00 | $12.00 |
| PASS | normal | Final material $300 for whole job | $60.00/sheet over 5 sheets, $300.00 job | $60.00, $300.00 |
| PASS | edge | Whole-job material with no quantity | asks for quantity | $0.00 + 20% = $0.00 for the job. Enter pieces needed to spread this across sheets. |
| PASS | edge | Whole-job material, qty 0: no NaN/Infinity/undefined shown | none | none |
| PASS | edge | Quantity 1,000,000: no NaN/Infinity/undefined shown | none | none |
| PASS | edge | Quantity 1,000,000 preview stays light | 4 sheets drawn, under 3,000 shapes | 116 shapes |
| PASS | edge | 0.1 x 0.1 piece: no NaN/Infinity/undefined shown | none | none |
| PASS | edge | Tiny 0.1 in piece on 48 x 96 (over 450,000 up) | page stays responsive, preview capped | 1513 shapes drawn, 48 × 96 in sheet, 453625 up, 10 pcs on 1 sheet before spoilage |

### Print, General

| Result | Type | Check | Expected | Actual |
|---|---|---|---|---|
| PASS | normal | Inputs, rates and view kept after reload | ('7', '33', '22', 'detailed') | ('7', '33', '22', 'detailed') |
| PASS | normal | Reset restores defaults | width 4, rate $20 | ('4', '20') |
| PASS | normal | Copy quote summary | contains sheet, rate and job total | Piece: 12 × 12 in (bleed 0.13 in) / Sheet: 48 × 96 in, 21 up / Rate: Standard $15.00/ft² on printed area / Printing per full sheet: $328.26 / Material: $0.00 ba |

### Cutting, Simple

| Result | Type | Check | Expected | Actual |
|---|---|---|---|---|
| PASS | normal | 96 in at 200 in/min, $90/hr | $0.72, 0.480 min | $0.72, 29 s |
| PASS | normal | 8 ft at 200 in/min (unit change) | $0.72, 0.480 min | $0.72, 29 s |
| PASS | normal | 2438.4 mm at 84.67 mm/s (metric) | $0.72, 0.480 min | $0.72, 29 s |
| PASS | normal | 96 in at 10 ft/min | $1.20, 0.800 min | $1.20, 48 s |
| PASS | normal | 96 in at 3.33 in/s, $120/hr | $0.96, 0.480 min | $0.96, 29 s |
| PASS | edge | Very slow: 96 in at 0.001 in/min | $144,000.00, 96000.000 min | $144,000.00, 1600 h |
| PASS | edge | Speed 0 | $0.00 and asks for a speed | $0.00 / Enter a cut speed |
| PASS | edge | Speed 0: no NaN/Infinity/undefined shown | none | none |
| PASS | edge | Blank inputs: no NaN/Infinity/undefined shown | none | none |
| PASS | edge | Blank inputs | $0.00 | $0.00 |
| PASS | edge | Negative length | $0.00 | $0.00 |

### Cutting, Detailed

| Result | Type | Check | Expected | Actual |
|---|---|---|---|---|
| PASS | normal | Defaults, one sheet | $36.00 | $36.00 |
| PASS | normal | Full run, 100 pieces | $219.50, 9 sheets | $219.50, 9 sheets |
| PASS | normal | Full run, 25 pieces | $65.56, 3 sheets | $65.56, 3 sheets |
| PASS | edge | Full run, 5 pieces | $23.31, 1 sheets | $23.31, 1 sheets |
| PASS | edge | Full run, 12 pieces | $36.00, 1 sheets | $36.00, 1 sheets |
| PASS | edge | Full run, 1 pieces | $16.06, 1 sheets | $16.06, 1 sheets |
| PASS | edge | Full run, 5000 pieces | $10,324.75, 417 sheets | $10,324.75, 417 sheets |
| PASS | edge | 5000 pieces: no NaN/Infinity/undefined shown | none | none |
| PASS | edge | Over 12 sheets groups the job bar | grouped full sheets block | 416 full sheets |
| PASS | edge | Full run, quantity 0 | asks for pieces needed | Enter pieces needed for job totals |
| PASS | edge | Full run qty 0: no NaN/Infinity/undefined shown | none | none |
| PASS | edge | Pieces per sheet 0: no NaN/Infinity/undefined shown | none | none |
| PASS | edge | Pieces per sheet 0 | treated as 1: $16.06 | $16.06 |
| PASS | edge | Same tool name twice (different case and spaces) | 0 tool changes, $35.25 | 0, 0 s, $35.25 |
| PASS | normal | Tools A, B, A | 2 tool changes, $42.02 | 2, 1 min, $42.02 |
| PASS | edge | Feed 0 on a pass | warning, only plunge time counted: $29.79 | Enter a feed to time this pass. / $29.79 |
| PASS | edge | Feed 0: no NaN/Infinity/undefined shown | none | none |
| PASS | edge | Chip load mode with 0 flutes | warning on that pass | Enter a feed to time this pass. |
| PASS | edge | 0 flutes: no NaN/Infinity/undefined shown | none | none |
| PASS | edge | Passes 0 | treated as 1: $30.48 | $30.48 |
| FAIL | edge | Negative path length (-48) | treated as 0: $24.96 | $13.92 / Feed 180 in/min. 0 s per piece, 2 passes. (Negative value is used in the math and lowers the price) |
| FAIL | edge | Negative feed (-80) | treated as 0: $29.79 | $23.58 / Feed -80 in/min. 0 s per piece. (Negative value is used in the math and lowers the price) |
| FAIL | edge | Negative plunges (-6) | treated as 0: $34.20 | $32.40 / Feed 80 in/min. 15 s per piece. (Negative value is used in the math and lowers the price) |
| FAIL | edge | Negative time per plunge (-2) | treated as 0: $34.20 | $30.60 / Feed 80 in/min. 9 s per piece. (Negative value is used in the math and lowers the price) |
| PASS | edge | Rapids 0% | $33.75 | $33.75 |
| PASS | edge | All handling times and operator rate 0 | machine cutting only: $20.25 | $20.25 |
| PASS | edge | Zero handling: no NaN/Infinity/undefined shown | none | none |
| PASS | edge | Delete every tool pass | 1 pass left, delete disabled | 1 left, disabled=True |
| PASS | edge | One pass left: no NaN/Infinity/undefined shown | none | none |
| PASS | edge | HTML typed into a tool name is shown as text | no injected element | none |
| NOTE | edge | Switch length unit from in to mm | review: numbers kept or converted? | path stays 48, total $36.00 -> $30.03 (Existing numbers are not converted: 48 in becomes 48 mm, so the price drops. Expected if units are chosen first; worth a decision.) |

### Cutting, General

| Result | Type | Check | Expected | Actual |
|---|---|---|---|---|
| PASS | normal | Tab, run size and quantity kept after reload | ('cut', 'multi', '100') | ('cut', 'multi', '100') |
| PASS | normal | Copy quote summary | contains job total | Tool passes: 1/4" compression profile, 1/8" V-bit engrave / Per piece: 10.00 ft of tool path, 1 min 8 s cutting / Job: 100 pcs on 9 sheets (12 per sheet), run t |
| PASS | normal | Reset cutting restores defaults | One sheet, 2 passes | ('single', 2) |

### General

| Result | Type | Check | Expected | Actual |
|---|---|---|---|---|
| PASS | normal | Switching tabs keeps each calculator's values | cut total unchanged at $36.00 | $36.00 |

### Layout

| Result | Type | Check | Expected | Actual |
|---|---|---|---|---|
| PASS | edge | 360px wide, print, simple: no sideways scrolling | 0 px overflow | 0 px |
| PASS | edge | 360px wide, print, detailed: no sideways scrolling | 0 px overflow | 0 px |
| PASS | edge | 360px wide, cut, simple: no sideways scrolling | 0 px overflow | 0 px |
| PASS | edge | 360px wide, cut, detailed: no sideways scrolling | 0 px overflow | 0 px |
| PASS | edge | 768px wide, print, simple: no sideways scrolling | 0 px overflow | 0 px |
| PASS | edge | 768px wide, print, detailed: no sideways scrolling | 0 px overflow | 0 px |
| PASS | edge | 768px wide, cut, simple: no sideways scrolling | 0 px overflow | 0 px |
| PASS | edge | 768px wide, cut, detailed: no sideways scrolling | 0 px overflow | 0 px |
| PASS | edge | 1440px wide, print, simple: no sideways scrolling | 0 px overflow | 0 px |
| PASS | edge | 1440px wide, print, detailed: no sideways scrolling | 0 px overflow | 0 px |
| PASS | edge | 1440px wide, cut, simple: no sideways scrolling | 0 px overflow | 0 px |
| PASS | edge | 1440px wide, cut, detailed: no sideways scrolling | 0 px overflow | 0 px |

## Running the tests again

```
pip install playwright && playwright install chromium
python3 tests/run_tests.py
```
