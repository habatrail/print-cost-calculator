"""Browser tests for index.html. Run: python3 tests/run_tests.py
Drives the real page with Playwright (Chromium) and compares results with
values worked out independently in this file."""
import json, math, re, sys, pathlib
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
URL = (ROOT / "index.html").as_uri()
results = []

def money(txt):
    m = re.search(r"-?\$-?([\d,]+\.\d+)", txt)
    if not m: return None
    v = float(m.group(1).replace(",", ""))
    return -v if "-" in txt.split("$")[0][-1:] or txt.strip().startswith("-") else v

def r2(x): return math.floor(x * 100 + 0.5) / 100

def record(area, name, kind, expected, actual, ok, note=""):
    results.append(dict(area=area, name=name, kind=kind, expected=str(expected), actual=str(actual),
                        status=("PASS" if ok is True else "FAIL" if ok is False else ok), note=note))

class P:
    def __init__(s, browser, w=1200):
        s.ctx = browser.new_context(viewport={"width": w, "height": 1000})
        s.ctx.grant_permissions(["clipboard-read", "clipboard-write"])
        s.pg = s.ctx.new_page(); s.errors = []
        s.pg.on("pageerror", lambda e: s.errors.append(str(e)))
        s.pg.on("console", lambda m: s.errors.append(m.text) if m.type == "error" and "Failed to load resource" not in m.text else None)
        s.pg.goto(URL); s.pg.wait_for_timeout(150)
    def tab(s, t): s.pg.click(f"input[name=tab][value={t}] + span")
    def view(s, v): s.pg.click(f"input[name=view][value={v}] + span")
    def radio(s, n, v): s.pg.click(f"input[name={n}][value={v}] + span")
    def fill(s, sel, v):
        sel = sel if sel[0] in "#[" else "#" + sel
        s.pg.fill(sel, str(v))
    def sel(s, id, v): s.pg.select_option("#" + id, v)
    def t(s, sel): return s.pg.inner_text(sel if sel[0] in "#." else "#" + sel)
    def rows(s, tb):
        out = {}
        for tr in s.pg.query_selector_all(f"#{tb} tr"):
            tds = tr.query_selector_all("td")
            if len(tds) == 2: out[tds[0].inner_text().strip()] = tds[1].inner_text().strip()
        return out
    def op(s, i, k, v): s.pg.fill(f'#ops [data-o="{i}"][data-k="{k}"]', str(v))
    def close(s): s.ctx.close()

def noNaN(p, area, name):
    body = p.pg.inner_text("body")
    bad = [w for w in ("NaN", "Infinity", "undefined") if w in body]
    record(area, name + ": no NaN/Infinity/undefined shown", "edge", "none", bad or "none", not bad)

def run(b):
    # ================= PRINT SIMPLE =================
    A = "Print, Simple"
    def ps(w, h, tier=None, rate=None):
        p = P(b)
        if tier is not None: p.pg.click(f'#tiers input[name=tier][value="{tier}"]')
        if rate is not None: p.pg.fill('#tiers [data-i="1"][data-k="r"]', str(rate))
        p.fill("pw", w); p.fill("ph", h); p.pg.wait_for_timeout(60); return p
    for (w, h, tier, rate, kind, label) in [
        (24, 36, 1, 15, "normal", "24 x 36 at Standard $15"),
        (48, 96, 0, 20, "normal", "48 x 96 at Complex $20"),
        (24, 24, 2, 10, "normal", "24 x 24 at Simple $10"),
        (0.5, 0.5, 2, 10, "edge", "Tiny 0.5 x 0.5 at $10"),
        (1000, 1000, 1, 15, "edge", "Huge 1000 x 1000 at $15"),
    ]:
        p = ps(w, h, tier)
        exp = r2(w * h / 144 * rate); got = money(p.t("vSheet"))
        record(A, label, kind, f"${exp:,.2f}", p.t("vSheet"), abs((got or -1) - exp) < 0.006)
        p.close()
    p = ps(0, 36); record(A, "Width 0", "edge", "$0.00", p.t("vSheet"), p.t("vSheet") == "$0.00"); noNaN(p, A, "Width 0"); p.close()
    p = ps("", ""); record(A, "Blank width and height", "edge", "$0.00", p.t("vSheet"), p.t("vSheet") == "$0.00"); noNaN(p, A, "Blank inputs"); p.close()
    p = ps(-24, 36); w = p.t("#negP") if p.pg.is_visible("#negP") else ""
    record(A, "Negative width (-24)", "edge", "$0.00 and a warning naming Width", f"{p.t('vSheet')} | {w}", p.t("vSheet") == "$0.00" and "Width" in w)
    red = p.pg.eval_on_selector("#pw", "e=>e.classList.contains('neg')")
    record(A, "Negative field is outlined in red", "edge", "outlined", red, red is True)
    p.fill("pw", 24); p.pg.wait_for_timeout(60)
    record(A, "Warning clears when the value is fixed", "edge", "hidden", "visible" if p.pg.is_visible("#negP") else "hidden", not p.pg.is_visible("#negP")); p.close()
    p = ps(24, 36, 1, 0); record(A, "Rate set to $0", "edge", "$0.00", p.t("vSheet"), p.t("vSheet") == "$0.00"); p.close()
    p = ps(24, 36, 1, -15); got = p.t("vSheet"); w = p.t("#negP") if p.pg.is_visible("#negP") else ""
    record(A, "Negative rate (-15)", "edge", "$0.00 and a warning naming the rate", f"{got} | {w}", got == "$0.00" and "Rate for Standard" in w)
    p.close()
    p = ps(24, 36); p.pg.fill('#tiers [data-i="1"][data-k="n"]', '<img src=x onerror="window.__x=1">Std')
    p.pg.wait_for_timeout(60); p.view("detailed"); p.fill("qty", 10); p.pg.wait_for_timeout(60)
    inj = p.pg.evaluate("()=>window.__x===1||!!document.querySelector('#tb img,#tiers img')")
    record(A, "HTML typed into a rate name is shown as text", "edge", "no injected element", "injected" if inj else "none", not inj); p.close()
    p = P(b)
    for _ in range(5):
        btn = p.pg.query_selector("#tiers [data-del]:not([disabled])")
        if btn: btn.click()
    n = len(p.pg.query_selector_all("#tiers .tier")); dis = p.pg.is_disabled("#tiers [data-del]")
    record(A, "Delete every rate", "edge", "1 rate left, delete disabled", f"{n} left, disabled={dis}", n == 1 and dis); noNaN(p, A, "After deleting rates"); p.close()
    p = P(b); p.pg.click("#addTier"); p.pg.wait_for_timeout(50)
    n = len(p.pg.query_selector_all("#tiers .tier")); sel = p.pg.eval_on_selector("#tiers input[name=tier]:checked", "e=>e.value")
    record(A, "Add a rate selects it", "normal", "4 rates, new one selected", f"{n} rates, selected index {sel}", n == 4 and sel == "3"); p.close()

    # ================= PRINT DETAILED =================
    A = "Print, Detailed"
    def pdet(**kw):
        p = P(b); p.view("detailed")
        for k, v in kw.items(): p.fill(k, v)
        p.pg.wait_for_timeout(80); return p
    def model(pw, ph, bleed=0.125, gap=0, sw=48, sh=96, m=0.25, qty=100, spoil=5, rate=15, basis="printed"):
        fw, fh = pw + 2 * bleed, ph + 2 * bleed; uw, uh = sw - 2 * m, sh - 2 * m
        fit = lambda L, S: max(0, math.floor((L + gap) / (S + gap))) if S > 0 and L > 0 else 0
        y = max(fit(uw, fw) * fit(uh, fh), fit(uw, fh) * fit(uh, fw))
        pft = fw * fh / 144; sft = sw * sh / 144
        bill = y * pft if basis == "printed" else sft
        run = math.ceil(qty * (1 + spoil / 100)) if qty else 0
        sheets = math.ceil(run / y) if y and run else 0
        job = (run * pft if basis == "printed" else sheets * sft) * rate if y else 0
        return dict(y=y, sheet=bill * rate, run=run, sheets=sheets, job=job)
    cases = [("12 x 12 on 48 x 96, qty 100", dict(pw=12, ph=12), "normal"),
             ("4 x 6 on 13 x 19, qty 500", dict(pw=4, ph=6, sw=13, sh=19, qty=500), "normal"),
             ("24 x 36 on 48 x 96, qty 7", dict(pw=24, ph=36, qty=7), "normal"),
             ("18 x 24 with 0.5 in gutter", dict(pw=18, ph=24, gap=0.5, qty=40), "normal"),
             ("Spoilage 0", dict(pw=12, ph=12, spoil=0), "edge"),
             ("Quantity of 1", dict(pw=12, ph=12, qty=1), "edge"),
             ("Quantity 1,000,000", dict(pw=12, ph=12, qty=1000000), "edge")]
    for label, kw, kind in cases:
        p = pdet(**kw); M = model(**{k: v for k, v in kw.items()})
        rows = p.rows("tb")
        got_y = int(re.search(r"(\d+) up", p.t("cap1")).group(1))
        got_sheet = money(p.t("vSheet")); got_job = money(rows["Printing"].split("= ")[-1]) if "Printing" in rows else None
        got_sheets = int(re.sub(r"[^\d]", "", rows.get("Sheets", "0").split(", last")[0]) or 0)
        ok = got_y == M["y"] and abs(got_sheet - r2(M["sheet"])) < 0.006 and got_sheets == M["sheets"] and abs((got_job or 0) - r2(M["job"])) < 0.006
        record(A, label, kind, f"{M['y']} up, ${r2(M['sheet']):,.2f}/sheet, {M['sheets']} sheets, printing ${r2(M['job']):,.2f}",
               f"{got_y} up, {p.t('vSheet')}/sheet, {got_sheets} sheets, printing {rows.get('Printing','-').split('= ')[-1]}", ok)
        p.close()
    p = pdet(pw=60, ph=100); noNaN(p, A, "Piece bigger than sheet")
    record(A, "Piece bigger than sheet (60 x 100 on 48 x 96)", "edge", "0 up, warning, $0.00", f"{p.t('ynote')} | {p.t('vSheet')}",
           "does not fit" in p.t("ynote") and p.t("vSheet") == "$0.00"); p.close()
    p = pdet(pw=48, ph=96, bleed=0, margin=0)
    record(A, "Piece exactly the sheet size, no bleed or margin", "edge", "1 up", p.t("cap1"), " 1 up" in p.t("cap1")); p.close()
    p = pdet(pw=47.5, ph=95.5, bleed=0.001)
    record(A, "Piece 0.001 in too big after bleed", "edge", "0 up", p.t("cap1"), " 0 up" in p.t("cap1")); p.close()
    p = pdet(pw=12, ph=12); p.radio("ym", "manual"); p.fill("yman", 50); p.pg.wait_for_timeout(60)
    record(A, "Manual yield higher than fits (50 vs 21)", "edge", "warning shown", p.t("ynote"), "higher than a straight grid" in p.t("ynote")); p.close()
    p = pdet(pw=12, ph=12); p.radio("ym", "manual"); p.fill("yman", 0); p.pg.wait_for_timeout(60); noNaN(p, A, "Manual yield 0")
    record(A, "Manual yield 0", "edge", "$0.00 per piece, no crash", p.t("vPiece"), p.t("vPiece") in ("$0.00", "$0.0000")); p.close()
    p = pdet(pw=12, ph=12); p.radio("ym", "manual"); p.fill("yman", 10); p.pg.wait_for_timeout(60)
    M = 10 * (12.25 ** 2 / 144) * 15
    record(A, "Manual yield 10 used for price", "normal", f"${r2(M):,.2f}", p.t("vSheet"), abs(money(p.t("vSheet")) - r2(M)) < 0.006); p.close()
    p = pdet(pw=12, ph=12, qty=0); rows = p.rows("tb")
    record(A, "Quantity 0", "edge", "asks for pieces needed", list(rows)[-1], any("Enter pieces" in k for k in rows)); noNaN(p, A, "Quantity 0"); p.close()
    for fld, label in [("bleed", "Bleed per side"), ("sw", "Width"), ("qty", "Pieces needed"), ("spoil", "Spoilage"), ("matBase", "Base cost")]:
        p = pdet(pw=12, ph=12, **{fld: -3}); w = p.t("#negP") if p.pg.is_visible("#negP") else ""
        record(A, f"Negative {label} (-3)", "edge", f"warning naming {label}", w, label in w); noNaN(p, A, f"Negative {label}"); p.close()
    p = pdet(pw=12, ph=12, qty="10.7"); rows = p.rows("tb")
    record(A, "Fractional quantity 10.7", "edge", "treated as 10 (11 printed with 5% spoilage)", rows.get("Pieces printed", ""), rows.get("Pieces printed", "").startswith("11 (10")); p.close()
    p = pdet(pw=12, ph=12); p.radio("basis", "sheet"); p.pg.wait_for_timeout(60); M = model(12, 12, basis="sheet"); rows = p.rows("tb")
    record(A, "Full sheet billing", "normal", f"$480.00/sheet, printing ${M['job']:,.2f}", f"{p.t('vSheet')}, {rows.get('Printing','').split('= ')[-1]}",
           p.t("vSheet") == "$480.00" and abs(money(rows["Printing"].split("= ")[-1]) - M["job"]) < 0.006); p.close()
    p = pdet(pw=12, ph=12, matBase=10, mk=35); rows = p.rows("tb")
    record(A, "Material $10 + 35% per sheet", "normal", "$13.50/sheet, $67.50 for 5 sheets", f"{rows.get('Material per sheet')}, {rows.get('Material','').split('= ')[-1]}",
           rows.get("Material per sheet") == "$13.50" and rows.get("Material", "").endswith("$67.50")); p.close()
    p = pdet(pw=12, ph=12, matBase=10, mk=15)
    record(A, "Markup below 20% (15%)", "edge", "raised to 20%: $12.00 + warning", f"{p.rows('tb').get('Material per sheet')} | {p.t('mnote')}",
           p.rows("tb").get("Material per sheet") == "$12.00" and "raised to 20%" in p.t("mnote")); p.close()
    p = pdet(pw=12, ph=12, matBase=10, mk="")
    record(A, "Markup left blank", "edge", "uses 20%: $12.00", p.rows("tb").get("Material per sheet"), p.rows("tb").get("Material per sheet") == "$12.00"); p.close()
    p = pdet(pw=12, ph=12); p.radio("mm", "final"); p.radio("mper", "job"); p.fill("matFinal", 300); p.pg.wait_for_timeout(60); rows = p.rows("tb")
    record(A, "Final material $300 for whole job", "normal", "$60.00/sheet over 5 sheets, $300.00 job", f"{rows.get('Material per sheet')}, {rows.get('Material')}",
           rows.get("Material per sheet") == "$60.00" and rows.get("Material") == "$300.00"); p.close()
    p = pdet(pw=12, ph=12, qty=0); p.radio("mper", "job"); p.pg.wait_for_timeout(60)
    record(A, "Whole-job material with no quantity", "edge", "asks for quantity", p.t("mnote"), "Enter pieces needed" in p.t("mnote")); noNaN(p, A, "Whole-job material, qty 0"); p.close()
    p = pdet(pw=12, ph=12, qty=1000000); noNaN(p, A, "Quantity 1,000,000")
    svg = len(p.pg.query_selector_all("#sv rect"))
    record(A, "Quantity 1,000,000 preview stays light", "edge", "4 sheets drawn, under 3,000 shapes", f"{svg} shapes", svg < 3000); p.close()
    p = pdet(pw=0.1, ph=0.1, bleed=0, qty=10); n = len(p.pg.query_selector_all("#sv rect")); noNaN(p, A, "0.1 x 0.1 piece")
    record(A, "Tiny 0.1 in piece on 48 x 96 (over 450,000 up)", "edge", "page stays responsive, preview capped", f"{n} shapes drawn, {p.t('cap1')}", n <= 1600); p.close()

    # persistence and reset
    p = P(b); p.view("detailed"); p.fill("pw", 7); p.fill("qty", 33); p.pg.fill('#tiers [data-i="0"][data-k="r"]', "22"); p.pg.wait_for_timeout(80)
    p.pg.reload(); p.pg.wait_for_timeout(150)
    kept = (p.pg.input_value("#pw"), p.pg.input_value("#qty"), p.pg.input_value('#tiers [data-i="0"][data-k="r"]'), p.pg.eval_on_selector("input[name=view]:checked", "e=>e.value"))
    record("Print, General", "Inputs, rates and view kept after reload", "normal", "('7', '33', '22', 'detailed')", kept, kept == ("7", "33", "22", "detailed"))
    p.pg.click("#reset"); p.pg.wait_for_timeout(300)
    record("Print, General", "Reset restores defaults", "normal", "width 4, rate $20", (p.pg.input_value("#pw"), p.pg.input_value('#tiers [data-i="0"][data-k="r"]')),
           p.pg.input_value("#pw") == "4" and p.pg.input_value('#tiers [data-i="0"][data-k="r"]') == "20"); p.close()
    p = pdet(pw=12, ph=12); p.pg.click("#copy"); p.pg.wait_for_timeout(100)
    clip = p.pg.evaluate("navigator.clipboard.readText()")
    record("Print, General", "Copy quote summary", "normal", "contains sheet, rate and job total", clip.replace("\n", " / ")[:160], "Printing per full sheet: $328.26" in clip and "Job:" in clip); p.close()

    # ================= CUT SIMPLE =================
    A = "Cutting, Simple"
    def cs(L, S, rate=90, lu="in", su="in/min"):
        p = P(b); p.tab("cut"); p.sel("cLenU", lu); p.sel("cSpdU", su); p.fill("sLen", L); p.fill("sSpd", S); p.fill("cMach", rate); p.pg.wait_for_timeout(60); return p
    LEN = {"in": 1, "ft": 12, "mm": 1 / 25.4}; SPD = {"in/min": 1, "in/s": 60, "ft/min": 12, "mm/s": 60 / 25.4, "mm/min": 1 / 25.4}
    for (L, S, rate, lu, su, kind, label) in [
        (96, 200, 90, "in", "in/min", "normal", "96 in at 200 in/min, $90/hr"),
        (8, 200, 90, "ft", "in/min", "normal", "8 ft at 200 in/min (unit change)"),
        (2438.4, 84.6667, 90, "mm", "mm/s", "normal", "2438.4 mm at 84.67 mm/s (metric)"),
        (96, 10, 90, "in", "ft/min", "normal", "96 in at 10 ft/min"),
        (96, 3.3333, 120, "in", "in/s", "normal", "96 in at 3.33 in/s, $120/hr"),
        (96, 0.001, 90, "in", "in/min", "edge", "Very slow: 96 in at 0.001 in/min"),
    ]:
        p = cs(L, S, rate, lu, su); mins = L * LEN[lu] / (S * SPD[su]); exp = r2(mins / 60 * rate)
        record(A, label, kind, f"${exp:,.2f}, {mins:.3f} min", f"{p.t('cV1')}, {p.t('cV2')}", abs(money(p.t("cV1")) - exp) < 0.006); p.close()
    p = cs(96, 0); record(A, "Speed 0", "edge", "$0.00 and asks for a speed", f"{p.t('cV1')} | {p.rows('ctb').get('Cut time')}",
                        p.t("cV1") == "$0.00" and "Enter a cut speed" in p.rows("ctb").get("Cut time", "")); noNaN(p, A, "Speed 0"); p.close()
    p = cs("", ""); noNaN(p, A, "Blank inputs"); record(A, "Blank inputs", "edge", "$0.00", p.t("cV1"), p.t("cV1") == "$0.00"); p.close()
    p = cs(-96, 200); w = p.t("#negC") if p.pg.is_visible("#negC") else ""
    record(A, "Negative length", "edge", "$0.00 and a warning naming Cut length", f"{p.t('cV1')} | {w}", p.t("cV1") == "$0.00" and "Cut length" in w); p.close()
    p = cs(96, 200); p.sel("cLenU", "ft"); p.pg.wait_for_timeout(60)
    record(A, "Switch length in to ft converts", "normal", "8 ft, still $0.72", f"{p.pg.input_value('#sLen')} ft, {p.t('cV1')}", p.pg.input_value("#sLen") == "8" and p.t("cV1") == "$0.72")
    p.sel("cSpdU", "mm/s"); p.pg.wait_for_timeout(60)
    record(A, "Switch speed in/min to mm/s converts", "normal", "84.6667 mm/s, still $0.72", f"{p.pg.input_value('#sSpd')} mm/s, {p.t('cV1')}", p.pg.input_value("#sSpd") == "84.6667" and p.t("cV1") == "$0.72")
    p.sel("cLenU", "in"); p.sel("cSpdU", "in/min"); p.pg.wait_for_timeout(60)
    record(A, "Switching back returns the original numbers", "edge", "96 in at 200 in/min", f"{p.pg.input_value('#sLen')} at {p.pg.input_value('#sSpd')}", p.pg.input_value("#sLen") == "96" and p.pg.input_value("#sSpd") == "200"); p.close()

    # ================= CUT DETAILED =================
    A = "Cutting, Detailed"
    def cd(scope="single", **kw):
        p = P(b); p.tab("cut"); p.view("detailed"); p.radio("cScope", scope)
        for k, v in kw.items(): p.fill(k, v)
        p.pg.wait_for_timeout(80); return p
    def cmodel(ops, y=12, q=None, setup=15, load=3, pull=10, tc=30, over=15, mach=90, opr=45, single=True):
        y = max(1, math.floor(y)); q = y if single else q
        cut = 0; ch = 0
        for i, o in enumerate(ops):
            feed = o["rpm"] * o["fl"] * o["cl"] if o["mode"] == "chip" else o["feed"]
            cut += (o["len"] * max(1, o["passes"]) / feed * (1 + over / 100) if feed else 0) + o["pl"] * o["pls"] / 60
            if i and o["tool"].strip().lower() != ops[i - 1]["tool"].strip().lower(): ch += 1
        n = math.ceil(q / y) if q else 0
        machm = q * cut + n * ch * tc / 60; opm = setup + n * load + q * pull / 60 if n else 0
        return dict(tot=machm / 60 * mach + opm / 60 * opr, mach=machm, op=opm, n=n, ch=ch)
    D = [dict(tool='1/4" compression profile', len=48, passes=2, mode="chip", feed=150, rpm=18000, fl=2, cl=0.005, pl=2, pls=2),
         dict(tool='1/8" V-bit engrave', len=24, passes=1, mode="feed", feed=80, rpm=18000, fl=2, cl=0.002, pl=6, pls=1)]
    p = cd("single"); M = cmodel(D)
    record(A, "Defaults, one sheet", "normal", f"${r2(M['tot']):,.2f}", p.t("cV1"), abs(money(p.t("cV1")) - r2(M["tot"])) < 0.006); p.close()
    for q, kind in [(100, "normal"), (25, "normal"), (5, "edge"), (12, "edge"), (1, "edge"), (5000, "edge")]:
        p = cd("multi", cQty=q); M = cmodel(D, q=q, single=False)
        rows = p.rows("ctb"); got_n = re.search(r"on ([\d,]+) sheet", rows.get("Pieces and sheets", "")); got_n = int(got_n.group(1).replace(",", "")) if got_n else None
        record(A, f"Full run, {q} pieces", kind, f"${r2(M['tot']):,.2f}, {M['n']} sheets", f"{p.t('cV1')}, {got_n} sheets",
               abs(money(p.t("cV1")) - r2(M["tot"])) < 0.006 and got_n == M["n"])
        if q == 5000:
            noNaN(p, A, "5000 pieces"); bar = p.pg.query_selector_all("#tl .bar")[1].inner_text()
            record(A, "Over 12 sheets groups the job bar", "edge", "grouped full sheets block", bar.replace("\n", " "), "full sheets" in bar)
        p.close()
    p = cd("multi", cQty=0); rows = p.rows("ctb")
    record(A, "Full run, quantity 0", "edge", "asks for pieces needed", list(rows)[-1] if rows else "", any("Enter pieces" in k for k in rows)); noNaN(p, A, "Full run qty 0"); p.close()
    p = cd("single", cYield=0); M = cmodel(D, y=1); noNaN(p, A, "Pieces per sheet 0")
    record(A, "Pieces per sheet 0", "edge", f"treated as 1: ${r2(M['tot']):,.2f}", p.t("cV1"), abs(money(p.t("cV1")) - r2(M["tot"])) < 0.006); p.close()
    p = cd("single"); p.op(1, "tool", '1/4" COMPRESSION profile '); p.pg.wait_for_timeout(60)
    D2 = [dict(D[0]), dict(D[1], tool='1/4" compression profile')]; M = cmodel(D2)
    record(A, "Same tool name twice (different case and spaces)", "edge", f"0 tool changes, ${r2(M['tot']):,.2f}", f"{p.rows('ctb').get('Tool changes')}, {p.t('cV1')}",
           p.rows("ctb").get("Tool changes", "").startswith("0") and abs(money(p.t("cV1")) - r2(M["tot"])) < 0.006); p.close()
    p = cd("single"); p.pg.click("#addOp"); p.pg.wait_for_timeout(50); p.op(2, "tool", '1/4" compression profile'); p.pg.wait_for_timeout(60)
    D3 = D + [dict(tool='1/4" compression profile', len=24, passes=1, mode="feed", feed=100, rpm=18000, fl=2, cl=0.003, pl=1, pls=1)]; M = cmodel(D3)
    record(A, "Tools A, B, A", "normal", f"2 tool changes, ${r2(M['tot']):,.2f}", f"{p.rows('ctb').get('Tool changes')}, {p.t('cV1')}",
           p.rows("ctb").get("Tool changes", "").startswith("2") and abs(money(p.t("cV1")) - r2(M["tot"])) < 0.006); p.close()
    p = cd("single"); p.op(1, "feed", 0); p.pg.wait_for_timeout(60)
    D4 = [D[0], dict(D[1], feed=0)]; M = cmodel(D4); note = p.t("#opn1")
    record(A, "Feed 0 on a pass", "edge", f"warning, only plunge time counted: ${r2(M['tot']):,.2f}", f"{note} | {p.t('cV1')}",
           "Enter a feed" in note and abs(money(p.t("cV1")) - r2(M["tot"])) < 0.006); noNaN(p, A, "Feed 0"); p.close()
    p = cd("single"); p.op(0, "fl", 0); p.pg.wait_for_timeout(60)
    record(A, "Chip load mode with 0 flutes", "edge", "warning on that pass", p.t("#opn0"), "Enter a feed" in p.t("#opn0")); noNaN(p, A, "0 flutes"); p.close()
    p = cd("single"); p.op(0, "passes", 0); p.pg.wait_for_timeout(60); D5 = [dict(D[0], passes=1), D[1]]; M = cmodel(D5)
    record(A, "Passes 0", "edge", f"treated as 1: ${r2(M['tot']):,.2f}", p.t("cV1"), abs(money(p.t("cV1")) - r2(M["tot"])) < 0.006); p.close()
    for k, v, label in [("len", -48, "Negative path length (-48)"), ("feed", -80, "Negative feed (-80)"), ("pl", -6, "Negative plunges (-6)"), ("pls", -2, "Negative time per plunge (-2)")]:
        i = 1 if k in ("feed", "pl", "pls") else 0
        p = cd("single"); p.op(i, k, v); p.pg.wait_for_timeout(60)
        Dz = [dict(o) for o in D]; Dz[i][k] = 0; M = cmodel(Dz); got = money(p.t("cV1"))
        w = p.t("#negC") if p.pg.is_visible("#negC") else ""
        ok = abs(got - r2(M["tot"])) < 0.006 and "Negative numbers" in w
        record(A, label, "edge", f"treated as 0: ${r2(M['tot']):,.2f}, with warning", f"{p.t('cV1')} | {w}", ok); p.close()
    p = cd("single", cOver=0); M = cmodel(D, over=0)
    record(A, "Rapids 0%", "edge", f"${r2(M['tot']):,.2f}", p.t("cV1"), abs(money(p.t("cV1")) - r2(M["tot"])) < 0.006); p.close()
    p = cd("single", cSetup=0, cLoad=0, cPull=0, cTc=0, cOp=0); M = cmodel(D, setup=0, load=0, pull=0, tc=0, opr=0)
    record(A, "All handling times and operator rate 0", "edge", f"machine cutting only: ${r2(M['tot']):,.2f}", p.t("cV1"), abs(money(p.t("cV1")) - r2(M["tot"])) < 0.006); noNaN(p, A, "Zero handling"); p.close()
    p = cd("single")
    for _ in range(4):
        btn = p.pg.query_selector("#ops [data-odel]:not([disabled])")
        if btn: btn.click(); p.pg.wait_for_timeout(40)
    n = len(p.pg.query_selector_all("#ops .op"))
    record(A, "Delete every tool pass", "edge", "1 pass left, delete disabled", f"{n} left, disabled={p.pg.is_disabled('#ops [data-odel]')}", n == 1 and p.pg.is_disabled("#ops [data-odel]")); noNaN(p, A, "One pass left"); p.close()
    p = cd("single"); p.op(0, "tool", '<img src=x onerror="window.__y=1">Bit'); p.pg.wait_for_timeout(80)
    inj = p.pg.evaluate("()=>window.__y===1||!!document.querySelector('#tl img,#ops img,#ctb img')")
    record(A, "HTML typed into a tool name is shown as text", "edge", "no injected element", "injected" if inj else "none", not inj); p.close()
    p = cd("single"); before = p.t("cV1"); p.sel("cLenU", "mm"); p.pg.wait_for_timeout(60); after = p.t("cV1")
    vals = (p.pg.input_value('#ops [data-o="0"][data-k="len"]'), p.pg.input_value('#ops [data-o="0"][data-k="cl"]'))
    record(A, "Switch length in to mm converts paths and chip load", "normal", "1219.2 mm, 0.127 mm, total unchanged", f"{vals[0]} mm, {vals[1]} mm, {before} -> {after}",
           vals == ("1219.2", "0.127") and before == after)
    p.sel("cSpdU", "mm/s"); p.pg.wait_for_timeout(60); feed = p.pg.input_value('#ops [data-o="1"][data-k="feed"]')
    record(A, "Switch feed in/min to mm/s converts", "normal", "33.8667 mm/s, total unchanged", f"{feed} mm/s, {p.t('cV1')}", feed == "33.8667" and p.t("cV1") == before)
    p.pg.reload(); p.pg.wait_for_timeout(150)
    record(A, "Converted values kept after reload", "edge", "mm and 1219.2", (p.pg.input_value("#cLenU"), p.pg.input_value('#ops [data-o="0"][data-k="len"]'), p.t("cV1")),
           p.pg.input_value("#cLenU") == "mm" and p.pg.input_value('#ops [data-o="0"][data-k="len"]') == "1219.2" and p.t("cV1") == before); p.close()
    p = cd("multi", cQty=100); p.pg.reload(); p.pg.wait_for_timeout(150)
    st = (p.pg.eval_on_selector("input[name=tab]:checked", "e=>e.value"), p.pg.eval_on_selector("input[name=cScope]:checked", "e=>e.value"), p.pg.input_value("#cQty"))
    record("Cutting, General", "Tab, run size and quantity kept after reload", "normal", "('cut', 'multi', '100')", st, st == ("cut", "multi", "100"))
    p.pg.click("#cCopy"); p.pg.wait_for_timeout(100); clip = p.pg.evaluate("navigator.clipboard.readText()")
    record("Cutting, General", "Copy quote summary", "normal", "contains job total", clip.replace("\n", " / ")[:160], "Job total $219.50" in clip)
    p.pg.click("#cReset"); p.pg.wait_for_timeout(300)
    record("Cutting, General", "Reset cutting restores defaults", "normal", "One sheet, 2 passes", (p.pg.eval_on_selector("input[name=cScope]:checked", "e=>e.value"), len(p.pg.query_selector_all("#ops .op"))),
           p.pg.eval_on_selector("input[name=cScope]:checked", "e=>e.value") == "single" and len(p.pg.query_selector_all("#ops .op")) == 2); p.close()
    p = cd("single"); p.tab("print"); p.fill("pw", 30); p.tab("cut"); p.pg.wait_for_timeout(60)
    record("General", "Switching tabs keeps each calculator's values", "normal", "cut total unchanged at $36.00", p.t("cV1"), p.t("cV1") == "$36.00"); p.close()

    p = P(b); p.tab("cut"); p.view("detailed")
    d = (p.pg.input_value("#cLenU"), p.pg.input_value("#cSpdU"), p.pg.inner_text('#ops .op .lu'), p.pg.inner_text('#ops .op .su') if p.pg.query_selector('#ops .op .su') else 'in/min', p.t("cV1")[0], p.pg.evaluate("document.documentElement.lang"))
    record("General", "Fresh load uses US units and formats", "normal", "('in', 'in/min', 'in', 'in/min', '$', 'en-US')", d, d == ("in", "in/min", "in", "in/min", "$", "en-US")); p.close()
    p = P(b); p.tab("cut"); p.sel("cLenU", "mm"); p.sel("cSpdU", "mm/s"); p.pg.wait_for_timeout(60); p.pg.click("#cReset"); p.pg.wait_for_timeout(300)
    d = (p.pg.input_value("#cLenU"), p.pg.input_value("#cSpdU"), p.pg.input_value("#sLen"))
    record("General", "Reset after choosing metric returns to inches", "edge", "('in', 'in/min', '96')", d, d == ("in", "in/min", "96")); p.close()

    # ================= LAYOUT AND ERRORS =================
    for w in (360, 768, 1440):
        for tab in ("print", "cut"):
            for view in ("simple", "detailed"):
                p = P(b, w); p.tab(tab); p.view(view); p.pg.wait_for_timeout(120)
                over = p.pg.evaluate("()=>document.documentElement.scrollWidth-document.documentElement.clientWidth")
                record("Layout", f"{w}px wide, {tab}, {view}: no sideways scrolling", "edge", "0 px overflow", f"{over} px", over <= 0)
                if p.errors: record("Layout", f"{w}px {tab} {view}: console errors", "edge", "none", p.errors[:2], False)
                p.close()

with sync_playwright() as pw:
    b = pw.chromium.launch(); run(b); b.close()

(ROOT / "tests" / "results.json").write_text(json.dumps(results, indent=1))
c = {k: sum(r["status"] == k for r in results) for k in ("PASS", "FAIL", "NOTE")}
print(f"{len(results)} checks: {c}")
for r in results:
    if r["status"] != "PASS": print(r["status"], "|", r["area"], "|", r["name"], "|", r["expected"], "|", r["actual"], "|", r["note"])
