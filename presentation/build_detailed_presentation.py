"""Build Group 11's final deck (minimal: dark title/conclusion, soft gray content slides).

Text rule: every statement, number and table on the slides and in the speaker notes comes from the paper
(report/main.tex, report/sections/*.tex, report/generated/*.tex). Nothing is taken from the run's own
report.md or CSV tables.

Figures: the two paper figures (report/figures/*.pdf, rasterised at 300 dpi) and the run's generated
figures (results/full-29757-1359/figures/*.png). No chart is drawn here. Next to a run figure that is not
in the paper, the slide only states paper facts.

Run with a Python that has python-pptx, PyMuPDF and Pillow, e.g.
    PYTHONPATH=$TEMP/codex-presentation-deps python presentation/build_detailed_presentation.py
"""
from pathlib import Path
import json
import os
import sys

extra = Path(os.environ.get("TEMP", ".")) / "codex-presentation-deps"
if extra.exists():
    sys.path.insert(0, str(extra))
import fitz
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(__file__).resolve().parent
STEM = os.environ.get("DECK_STEM", "Group-11_Final-Presentation")
CACHE = OUT / "_figure_cache"
CACHE.mkdir(exist_ok=True)
FIG = "results/full-29757-1359/figures/"
PAPER = ["report/sections/introduction.tex", "report/sections/proposed_method.tex",
         "report/sections/experimental_setup.tex", "report/sections/results.tex",
         "report/sections/discussion.tex", "report/sections/conclusion.tex"]
INTRO, METHOD, SETUP, RESULTS, DISC, CONCL = PAPER

# ---------------------------------------------------------------- style: minimal, slate + soft gray
DARK = RGBColor(0x1E, 0x2B, 0x3A)        # title and conclusion background
BG = RGBColor(0xF1, 0xF3, 0xF6)          # content slide background
INK = RGBColor(0x1F, 0x29, 0x33)
GRAY = RGBColor(0x5F, 0x6B, 0x7A)
ACCENT = RGBColor(0x2E, 0x5F, 0x8A)
LIGHT = RGBColor(0xE8, 0xED, 0xF3)       # text on dark
MUTED = RGBColor(0xA9, 0xB4, 0xC2)       # secondary text on dark
ACCENT_DARK = RGBColor(0x8D, 0xB8, 0xE0) # accent on dark
RED = RGBColor(0xA8, 0x32, 0x2D)
GREEN = RGBColor(0x2E, 0x6B, 0x3A)
HEADFILL = RGBColor(0xDC, 0xE3, 0xEB)
ALTFILL = RGBColor(0xF8, 0xFA, 0xFC)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
FONT, MONO = "Calibri", "Consolas"

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BLANK = prs.slide_layouts[6]
props = prs.core_properties
props.title = "Selectivity-Aware Query Routing for Filtered Vector Search"
props.author = "Gregorius Kevin Gorat; Hans Tjandra; Felix Anthony; DINH Hong Phuoc"
props.subject = "Group 11 final presentation"
SOURCES = []


def text(s, x, y, w, h, paras, size=18, color=INK, bold=False, font=FONT, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, space=6):
    """paras: str or list. A paragraph is a str or a list of (text, opts) runs. '- ' starts a bullet."""
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    if isinstance(paras, str):
        paras = paras.split("\n")
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_after = Pt(space)
        runs = para if isinstance(para, list) else [(para, {})]
        if runs[0][0].startswith("- "):
            runs = [(runs[0][0][2:], runs[0][1])] + runs[1:]
            pPr = p._p.get_or_add_pPr()
            pPr.set("marL", str(int(Inches(0.25))))
            pPr.set("indent", str(-int(Inches(0.25))))
            pPr.append(pPr.makeelement("{http://schemas.openxmlformats.org/drawingml/2006/main}buChar",
                                       {"char": "•"}))
        for t, opt in runs:
            r = p.add_run()
            r.text = t
            r.font.size = Pt(opt.get("size", size))
            r.font.name = opt.get("font", font)
            r.font.bold = opt.get("bold", bold)
            r.font.italic = opt.get("italic", False)
            r.font.color.rgb = opt.get("color", color)
    return tb


def b(t, **kw):
    return (t, {"bold": True, **kw})


def r_(t, **kw):
    return (t, kw)


# Who presents which slide (about 3.5 minutes each).
PRESENTER = {**{n: "Person 1" for n in range(1, 6)}, **{n: "Person 2" for n in range(6, 11)},
             **{n: "Person 3" for n in range(11, 18)}, **{n: "Person 4" for n in range(18, 23)}}


def new_slide(title, sources, notes, dark=False):
    s = prs.slides.add_slide(BLANK)
    n = len(prs.slides)
    who = PRESENTER.get(n, "Backup (for questions)")
    notes = f"Presenter: {who}\n\n{notes}"
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = DARK if dark else BG
    if title:
        text(s, 0.6, 0.4, 12.1, 0.7, title, size=30, bold=True, anchor=MSO_ANCHOR.MIDDLE,
             color=WHITE if dark else INK)
        text(s, 12.2, 7.0, 0.55, 0.3, str(n), size=11, color=MUTED if dark else GRAY, align=PP_ALIGN.RIGHT)
    for src in sources:
        if not (ROOT / src).exists():
            raise FileNotFoundError(src)
    s.notes_slide.notes_text_frame.text = notes + ("\n\nSources: " + "; ".join(sources) if sources else "")
    SOURCES.append({"slide": n, "title": title or "Title", "sources": sources})
    return s


def sub(s, x, y, w, t, color=ACCENT):
    text(s, x, y, w, 0.4, t, size=18, bold=True, color=color)


def figure_png(src):
    path = ROOT / src
    if path.suffix == ".pdf":
        png = CACHE / (path.stem + ".png")
        fitz.open(path)[0].get_pixmap(dpi=300).save(png)
        return png
    return path


def image(s, src, x, y, w, h, caption=None, center=True):
    png = figure_png(src)
    iw, ih = Image.open(png).size
    scale = min(w / iw, h / ih)
    dw, dh = iw * scale, ih * scale
    dx = x + (w - dw) / 2 if center else x
    s.shapes.add_picture(str(png), Inches(dx), Inches(y), Inches(dw), Inches(dh))
    text(s, dx, y + dh + 0.05, max(dw, 5), 0.3, caption or f"Figure: {src}", size=10, color=GRAY)
    return y + dh


def table(s, x, y, w, rows, widths, size=13, row_h=0.36, bold_rows=(), colors=None, aligns=None):
    nrows, ncols = len(rows), len(rows[0])
    tbl = s.shapes.add_table(nrows, ncols, Inches(x), Inches(y), Inches(w), Inches(row_h * nrows)).table
    tot = sum(widths)
    for j, wd in enumerate(widths):
        tbl.columns[j].width = Inches(w * wd / tot)
    for i in range(nrows):
        tbl.rows[i].height = Inches(row_h)
        for j in range(ncols):
            c = tbl.cell(i, j)
            c.margin_left = c.margin_right = Inches(0.08)
            c.margin_top = c.margin_bottom = Inches(0.02)
            c.vertical_anchor = MSO_ANCHOR.MIDDLE
            c.fill.solid()
            c.fill.fore_color.rgb = HEADFILL if i == 0 else (ALTFILL if i % 2 == 0 else WHITE)
            p = c.text_frame.paragraphs[0]
            p.alignment = aligns[j] if aligns else (PP_ALIGN.LEFT if j == 0 else PP_ALIGN.CENTER)
            run = p.add_run()
            run.text = str(rows[i][j])
            run.font.size = Pt(size)
            run.font.name = FONT
            run.font.bold = i == 0 or i in bold_rows
            run.font.color.rgb = (colors or {}).get((i, j), INK)
    return y + row_h * nrows


LEFT2 = [PP_ALIGN.LEFT, PP_ALIGN.LEFT]

# Paper Table 1 (report/generated/overall_table.tex), copied as printed.
TABLE1 = [
    ["Method", "p50 (ms)", "p95 (ms)", "Mean (ms)", "Recall@10", "Complete", "Meets quality"],
    ["B1", "6.468", "26.064", "11.057", "0.9999", "100.0%", "yes"],
    ["B2-plain", "2.419", "3.039", "2.435", "0.5088", "39.5%", "no"],
    ["B2-iter", "4.384", "36.339", "10.366", "0.9679", "99.5%", "yes"],
    ["B3", "2.273", "2.959", "2.195", "0.8275", "72.8%", "no"],
    ["P1 router", "2.442", "5.171", "2.713", "0.9905", "100.0%", "yes"],
    ["Oracle", "2.440", "5.172", "2.667", "0.9910", "100.0%", "reference"],
    ["B3+iter (supplementary)", "2.442", "8.210", "3.198", "0.9889", "100.0%", "yes"],
]

# ===================================================================================== 1 title
s = new_slide(None, ["report/main.tex"],
    "Hi, we're Group 11. Our project is about filtered vector search in PostgreSQL with pgvector. A filtered "
    "top-k query can filter first and compute exact distances, or walk the HNSW index and throw away rows "
    "that fail the filter. We built a small router that picks one of the two using statistics PostgreSQL "
    "already keeps, and we tested it once on query vectors it had never seen.", dark=True)
text(s, 0.9, 2.0, 11.5, 1.6, ["Selectivity-Aware Query Routing", "for Filtered Vector Search"],
     size=40, bold=True, space=0, color=WHITE)
text(s, 0.9, 3.75, 11.5, 0.5, "Choosing between exact search and HNSW in PostgreSQL + pgvector",
     size=20, color=MUTED)
text(s, 0.9, 5.0, 11.5, 0.4, "Group 11", size=16, bold=True, color=ACCENT_DARK)
for i, (name, sid) in enumerate([("Gregorius Kevin Gorat", "M11415817"), ("Hans Tjandra", "M11415814"),
                                 ("Felix Anthony", "M11415812"), ("DINH Hong Phuoc", "E11502003")]):
    text(s, 0.9 + i * 2.95, 5.45, 2.9, 0.6, [[r_(name, size=16, color=LIGHT)], [r_(sid, size=13, color=MUTED)]], space=2)
text(s, 0.9, 6.55, 11.5, 0.4, "Advanced Database Systems, NTUST, December 2026", size=14, color=MUTED)

# ===================================================================================== 3 problem
s = new_slide("The problem", [INTRO, METHOD, RESULTS],
    "Each item has an embedding and a numeric attribute a. The query asks for the top ten by cosine distance, "
    "but only among rows whose attribute falls in a range from l to u. PostgreSQL has two ways to run that. "
    "It can filter first and compute exact distances, which gets expensive when many rows qualify. Or it can "
    "walk the HNSW graph and discard candidates that fail the filter. With a narrow filter that path can "
    "return fewer than ten rows. Iterative scans keep walking, but scan and memory limits still apply. You "
    "can see it in our numbers: exact search goes from 1.199 to 26.030 ms, and iterative HNSW goes from "
    "35.916 down to 2.503 ms.")
text(s, 0.6, 1.35, 12.1, 0.5, "Exact search is cheap when few rows match. HNSW can be fast, but incomplete after filtering.",
     size=20, bold=True)
text(s, 0.6, 1.9, 12.1, 0.4, "The query: top-10 by cosine distance to q, only over rows that pass the filter, E = { i : ℓ ≤ aᵢ ≤ u }.",
     size=15, color=GRAY)
sub(s, 0.6, 2.6, 5.8, "Exact search")
text(s, 0.6, 3.1, 5.8, 2.6, [
    "- Find the matching rows first, then rank all of them",
    "- Gets expensive when many rows match",
    "- B1 median: 1.199 ms at 0.1%, 26.030 ms at 90%"],
    size=17)
sub(s, 6.9, 2.6, 5.8, "HNSW index")
text(s, 6.9, 3.1, 5.8, 2.6, [
    "- Walk the graph and drop rows that fail the filter",
    "- With a narrow filter most candidates get dropped, so it can return fewer than k rows",
    "- Iterative scans keep walking, but they still hit scan and memory limits",
    "- B2-iter median: 35.916 ms at 0.1%, 2.503 ms at 90%"],
    size=17)
text(s, 0.6, 5.9, 12.1, 0.8, "So which path is faster depends on how many rows pass the filter.",
     size=18, bold=True)

# ===================================================================================== 3 related work
# Mirrors paper Section II (report/sections/related_work.tex); [n] = paper reference number.
s = new_slide("Related work", ["report/sections/related_work.tex", "report/references.bib"],
    "Here's what others have done. HNSW is fast, but when you filter after the search, you can lose results. F"
    "iltered-DiskANN and ACORN fix this, but they need a new index. Milvus, AnalyticDB-V and VBASE handle filt"
    "ers well, but only inside their own database engines. Benchmarks like Li et al. and Amanbayev et al. show"
    " the best method depends on how many rows pass the filter, but they don't pick a plan for each query. And"
    " classic optimizers only look at speed, not whether the results are complete.\n\nSo the gap is: plain Postg"
    "reSQL can't choose between exact search and HNSW based on recall. Amanbayev et al. even saw pgvector's pl"
    "anner make this mistake. Our answer is a small router outside the database that makes this choice for eac"
    "h query.")
text(s, 0.6, 1.35, 12.1, 0.5, "Prior work requires new indexes or custom engines. We route between PostgreSQL's existing indexes.",
     size=20, bold=True)
table(s, 0.6, 2.1, 12.1, [
    ["Work", "What it does", "Limitation"],
    ["HNSW [2], as implemented in pgvector [1]", "Graph index for approximate k-NN search",
     "Filtering after traversal may discard most candidates"],
    ["Filtered-DiskANN [3], ACORN [4]", "Filter-aware graph indexes", "Require a dedicated index"],
    ["Milvus [5], AnalyticDB-V [6], VBASE [7]", "Vector databases with built-in filtered search",
     "Operate only within their own engines"],
    ["Li et al. [8], Amanbayev et al. [9]", "Benchmarks across selectivities, incl. pgvector",
     "No per-query plan selection (we adopt their sweep)"],
    ["Selinger [10], Poosala [11], Leis [13]; PostgreSQL docs [12]", "Cost-based plans from histogram estimates",
     "Time only, not result quality; estimates may be inaccurate"],
], [4.2, 4.1, 3.8], size=14, row_h=0.53, aligns=[PP_ALIGN.LEFT, PP_ALIGN.LEFT, PP_ALIGN.LEFT])
text(s, 0.6, 5.4, 12.1, 1.45, [
    [b("Research gap: "), r_("Unmodified PostgreSQL provides no recall-aware selection between exact and approximate search.")],
    [b("Prior evidence: "), r_("post-filtering loses candidates [3, 4]; optimizers ignore result quality [10]; pgvector's planner can favor lossy approximate scans [9].")],
    [b("Our approach: ", color=ACCENT), r_("an external router using existing statistics, targeting Recall@10 ≥ 0.95 and completeness ≥ 99%.", color=ACCENT)]],
    size=18, space=6)
text(s, 0.6, 6.95, 11.0, 0.3, "[n] = reference number in the paper (Section II, Related Work).", size=11, color=GRAY)

# ===================================================================================== 4 RQs
s = new_slide("Research questions", [INTRO, SETUP, RESULTS],
    "We asked three questions. How does selectivity affect exact and HNSW search? Can routing cut latency "
    "while keeping mean Recall@10 at 0.95 or more and completeness at 99 percent or more? And where does it "
    "lose? Our hypothesis was that exact search wins when few rows match and iterative HNSW wins when many "
    "do. For latency, P1 is compared with the best primary baseline that meets the same quality targets on "
    "the same configurations. We also measure how much of the Oracle's gain P1 captures.")
text(s, 0.6, 1.4, 6.0, 3.2, [
    [b("RQ1  "), r_("How does selectivity affect exact and HNSW search?")],
    [b("RQ2  "), r_("Can routing reduce latency while keeping mean Recall@10 ≥ 0.95 and completeness ≥ 99%?")],
    [b("RQ3  "), r_("Where does it lose?")]], size=18, space=14)
sub(s, 0.6, 4.3, 6.0, "Hypothesis")
text(s, 0.6, 4.8, 6.0, 1.8, "Exact search should win when few rows match, and iterative HNSW when many do. We test this on nine "
     "selectivity levels, check every plan, count the routing cost, and show where we lose as well as where we win.",
     size=17)
sub(s, 7.1, 1.4, 5.6, "How we judge it")
table(s, 7.1, 1.95, 5.6, [
    ["", "Rule"],
    ["Quality", "Mean strict Recall@10 ≥ 0.95 and completeness ≥ 99%"],
    ["Latency", "P1's p50 and p95 vs the best primary baseline that meets the same quality targets"],
    ["Oracle", "Gain captured  Γ = (S(best) − S(P1)) / (S(best) − S(Oracle))"],
], [1.1, 4.5], size=14, row_h=0.7, aligns=LEFT2)
text(s, 7.1, 5.0, 5.6, 1.7, [
    "- Strict Recall@10 = |R ∩ G| / min(k, |E|)",
    "- A query is complete if it returns min(k, |E|) rows",
    "- Every selectivity level counts the same"], size=15)

# ===================================================================================== 5 methods
s = new_slide("Methods we compare", [METHOD, RESULTS],
    "B1 disables index scans, which rules out HNSW, so PostgreSQL uses a B-tree bitmap or a sequential scan "
    "and ranks the eligible rows exactly. For B2 we force HNSW by writing the filter as a plus zero, which "
    "stops B-tree access, and we disable sequential scans. B2-plain and B2-iter differ only in iterative "
    "mode: off versus relaxed order. B3 is the unmodified SQL with PostgreSQL's own plan. P1 is our router, "
    "B4 in the proposal, and it picks B1 or B2-iter. The Oracle takes the faster of B1 and B2-iter afterwards. "
    "B3 plus iter is supplementary and not part of the main comparison.")
table(s, 0.6, 1.4, 12.1, [
    ["Method", "How it runs", "Role"],
    ["B1 exact", "Disable index scans; PostgreSQL picks a B-tree bitmap or sequential scan, then ranks exactly", "baseline"],
    ["B2-plain", "Force HNSW: predicate (a + 0.0) in [ℓ, u] and sequential scans disabled; iterative mode off", "baseline"],
    ["B2-iter", "Same as B2-plain, iterative mode relaxed_order", "baseline"],
    ["B3 planner", "Unmodified SQL, PostgreSQL's own plan choice", "baseline"],
    ["P1 router", "Chooses B1 or B2-iter from the estimated row count (B4 in the proposal)", "ours"],
    ["Oracle", "Faster measured median of B1 and B2-iter per configuration; ignores quality and routing cost", "reference"],
    ["B3+iter", "Iterative scanning on, planner's choice kept", "supplementary"],
], [1.6, 8.6, 1.9], size=15, row_h=0.5, bold_rows=(5,), aligns=[PP_ALIGN.LEFT, PP_ALIGN.LEFT, PP_ALIGN.LEFT])
text(s, 0.6, 5.7, 12.1, 0.9, [[b("HNSW settings, fixed before tuning: "), r_("m = 16, ef_construction = 64, ef_search = 100, "
     "max_scan_tuples = 20000, scan-memory multiplier 1.")]], size=16)

# ===================================================================================== 6 router
s = new_slide("How the router works", [METHOD, RESULTS, DISC],
    "The router only needs an estimate of how many rows match. After ANALYZE it caches the table's row "
    "estimate, the equi-depth histogram, the most common values with their frequencies, and the null "
    "fraction. For a range it adds the common-value mass to the interpolated histogram fraction, which gives "
    "M hat. That needs no SQL per query. If M hat is at most T we run exact search, otherwise iterative HNSW. "
    "The timer starts before the estimate and stops after the results are fetched, so the overhead is part "
    "of P1's latency: 9.8 microseconds live, 1.5 in a tight loop. Our estimate is very close to PostgreSQL's "
    "own, with a median relative difference of 0.025 percent.")
sub(s, 0.6, 1.4, 6.6, "1. Read PostgreSQL's statistics once, after ANALYZE")
text(s, 0.6, 1.9, 6.6, 1.0, ["- Table row estimate N̂",
     "- Equi-depth histogram, most-common values and frequencies, null fraction"], size=16)
sub(s, 0.6, 3.05, 6.6, "2. Estimate matching rows")
text(s, 0.6, 3.55, 6.6, 0.5, "M̂(ℓ, u) = N̂ · [ P̂(a ≤ u) − P̂(a < ℓ) ]", size=20)
text(s, 0.6, 4.1, 6.6, 0.6, "Add up the common values in the range, interpolate the histogram for the rest. No SQL per query.",
     size=15, color=GRAY)
sub(s, 0.6, 4.85, 6.6, "3. Route")
text(s, 0.6, 5.35, 6.6, 1.3, ["M̂ ≤ T: run B1 (exact)", "M̂ > T: run B2-iter (iterative HNSW)",
     [b("Calibrated T* = 4,724 estimated rows", color=ACCENT)]], size=17, space=4)
sub(s, 7.7, 1.4, 5.0, "Routing overhead")
table(s, 7.7, 1.95, 5.0, [
    ["Estimate + decision", "Median"],
    ["Tight loop", "1.5 µs"],
    ["Live, included in P1's latency", "9.8 µs"],
], [3.5, 1.5], size=14, row_h=0.45)
text(s, 7.7, 3.6, 5.0, 3.0, [
    "- The router's time is counted in P1's latency",
    "- It reuses the same sessions as B1 and B2-iter",
    "- Our estimate is within 0.025% (median) of PostgreSQL's own",
    "- We don't touch the engine or the indexes"], size=16)

# ===================================================================================== 7 calibration
s = new_slide("Choosing the threshold T", [FIG + "calibration_curve.png", METHOD, RESULTS, DISC],
    "T is chosen offline, on the calibration split only. For each candidate threshold we simulate the router "
    "from the measured per-configuration medians of the two arms, plus the measured routing overhead. The "
    "candidates are zero, infinity, and the geometric midpoints between distinct positive row estimates. We take the "
    "lowest mean latency that still meets the recall and completeness targets, and ties go to the lower p95, "
    "then the larger T. That gives 4,724 rows. The curve is nearly flat: anything from 2,092 to 4,909 is "
    "within 1 percent of the best mean. If we had optimised p95 instead, T would have been 3,088. Then we "
    "froze T, the settings and the input hashes, and ran the test split once.")
image(s, FIG + "calibration_curve.png", 0.6, 1.3, 6.3, 5.25, center=False)
text(s, 7.3, 1.4, 5.4, 2.7, [
    "- Simulate the router for each candidate T, using measured B1 and B2-iter times plus routing cost",
    "- Candidates are 0, infinity, and midpoints between the row estimates we saw",
    "- Pick the lowest mean latency that still meets both quality targets. Ties go to the lower p95",
    "- Then freeze everything and run the test split once, with no re-tuning"], size=15)
table(s, 7.3, 4.45, 5.4, [
    ["Calibration result", "Value"],
    ["Chosen T*", "4,724 estimated rows"],
    ["Within 1% of the best mean", "2,092 to 4,909"],
    ["p95-optimal T", "3,088"],
], [2.8, 2.6], size=14, row_h=0.42, aligns=LEFT2)

# ===================================================================================== 8 setup
s = new_slide("Setup", [SETUP],
    "The data is Qdrant's public laion-small-clip benchmark: 100,000 vectors with 512 dimensions. We filter "
    "on the payload's CLIP image-text similarity score. For each of 300 query vectors we made range filters "
    "for nine selectivities, from 0.1 to 90 percent, so 2,700 configurations with k equal to ten. We split "
    "by query vector, 210 for calibration and 90 for testing. Ground truth is exact filtered top-k in NumPy. "
    "Everything ran on one Windows 10 machine with 12 logical CPUs, PostgreSQL 17.12 and pgvector 0.8.7 in "
    "Docker, with planner cost constants left unchanged.")
table(s, 0.6, 1.4, 6.6, [
    ["Data and workload", ""],
    ["Dataset", "Qdrant laion-small-clip, 100,000 × 512-dim"],
    ["Filter", "Payload's CLIP image-text similarity score"],
    ["Query", "Cosine top-k with k = 10, closed range [ℓ, u]"],
    ["Selectivities", "0.1, 0.5, 1, 2, 5, 10, 25, 50, 90%"],
    ["Configs", "300 query vectors × 9 levels = 2,700"],
    ["Split by vector", "210 calibration / 90 test (1,890 / 810)"],
    ["Ground truth", "Exact filtered top-k in NumPy (float64)"],
], [1.7, 4.9], size=14, row_h=0.5, aligns=LEFT2)
table(s, 7.5, 1.4, 5.2, [
    ["System", ""],
    ["Host", "Windows 10 x86-64, 12 logical CPUs"],
    ["Docker", "29.3.1, 12 CPUs, 15.6 GiB"],
    ["Database", "PostgreSQL 17.12, pgvector 0.8.7"],
    ["Server", "2 GB shared buffers, 4 MB work mem, JIT off"],
    ["Storage", "Vectors inline; heap and HNSW ~260 MiB each"],
    ["Statistics", "Target 100, autovacuum disabled"],
    ["Client", "Python 3.12.16, psycopg 3.3.8"],
], [1.1, 4.1], size=14, row_h=0.5, aligns=LEFT2)

# ===================================================================================== 9 protocol
s = new_slide("How we measured", [SETUP],
    "One client sends the queries one at a time, in a seeded random order of method and configuration, with "
    "one warm-up pass and five timed passes. A configuration's latency is the median of its five end-to-end "
    "runs, and then we take p50, p95 and the mean across configurations, with every selectivity level "
    "weighted the same. Pages were prewarmed, and 450 sampled EXPLAIN ANALYZE runs read nothing from disk. "
    "Plain EXPLAIN checked all 19,980 plans with zero violations. For confidence intervals we resample query "
    "vectors and keep each vector's nine filters together.")
sub(s, 0.6, 1.4, 3.8, "Timing")
text(s, 0.6, 1.9, 3.8, 4.6, [
    "- One client, one query at a time, seeded random order",
    "- 1 warm-up + 5 timed passes",
    "- 75,600 calibration and 24,300 test runs, no errors",
    "- A bare SELECT 1 takes 0.44 to 0.45 ms (median)"], size=18, space=10)
sub(s, 4.75, 1.4, 3.8, "Metrics")
text(s, 4.75, 1.9, 3.8, 4.6, [
    "- Each config's latency is the median of its 5 runs",
    "- Then p50, p95 and mean over all configs",
    "- Quality: strict Recall@10 and completeness",
    "- Every selectivity level counts the same"], size=18, space=10)
sub(s, 8.9, 1.4, 3.8, "Checks")
text(s, 8.9, 1.9, 3.8, 4.6, [
    "- Warm cache: 450 EXPLAIN ANALYZE samples read nothing from disk",
    "- All 19,980 plans checked with EXPLAIN, none wrong",
    "- Confidence intervals: bootstrap over query vectors (2,000 overall, 1,000 per level)"], size=18, space=10)
text(s, 0.6, 6.35, 12.1, 0.5, "Run full-29757-1359, runner revision d56f7f3, 8 December 2026.",
     size=16, color=GRAY)

# ===================================================================================== 10 estimation
s = new_slide("Row estimates", [FIG + "estimated_vs_actual_rows.png", RESULTS, DISC],
    "The router is only as good as its row estimate. The histogram estimate is off by 11.2 percent on "
    "average at 0.1 percent selectivity, 1.95 percent at 5 percent, and 0.114 percent at 90 percent. "
    "Compared with PostgreSQL's own estimate, the median relative difference is 0.025 percent. The errors "
    "mainly matter near the crossover. One limit: a 100-bucket histogram can't be very precise for narrow "
    "filters.")
end = image(s, FIG + "estimated_vs_actual_rows.png", 0.6, 1.3, 12.1, 3.55)
table(s, 0.6, end + 0.5, 6.0, [
    ["Selectivity", "Mean absolute relative error"],
    ["0.1%", "11.2%"],
    ["5%", "1.95%"],
    ["90%", "0.114%"],
], [1.6, 4.4], size=14, row_h=0.36)
text(s, 7.0, end + 0.5, 5.7, 1.7, [
    "- Median relative difference from PostgreSQL's own estimate: 0.025%",
    "- Errors only really matter near the crossover"], size=16)

# ===================================================================================== 11 overall
s = new_slide("Overall results (test split)", ["report/generated/overall_table.tex", "report/generated/metrics.tex", RESULTS],
    "This is Table 1 from the paper. Start with quality. Of the four primary baselines, only B1 and B2-iter "
    "meet both targets. B2-plain and B3 are fast, but they're complete for only 39.5 and 72.8 percent of "
    "configurations. P1 has a median of 2.442 ms against B2-iter's 4.384, and a p95 of 5.171 against B1's "
    "26.064. Both paired intervals exclude zero. Its mean is 2.713 ms against 10.366. B3 plus iter nearly "
    "ties P1's median, but its p95 is 8.210 ms, 58.8 percent higher.")
cols = {(i, j): RED for i in (2, 4) for j in (5, 6)}
table(s, 0.6, 1.4, 12.1, TABLE1, [2.6, 1.2, 1.2, 1.2, 1.3, 1.3, 1.5], size=16, row_h=0.5, bold_rows=(5,), colors=cols)
text(s, 0.6, 5.55, 12.1, 1.3, [
    "- p50: P1 is 44.3% below B2-iter, paired 95% CI [−2.342, −1.825] ms",
    "- p95: P1 is 80.2% below B1, paired 95% CI [−21.374, −20.359] ms"], size=17)

# ===================================================================================== 12 bars
s = new_slide("Overall latency by method", [FIG + "p1_vs_baselines_overall.png", "report/generated/overall_table.tex", RESULTS],
    "The same table as bars. Of the baselines that meet quality, B1 has a p95 of 26.064 ms and B2-iter "
    "36.339 ms. P1's p95 is 5.171 ms, next to the Oracle's 5.172. On the median it's 2.442 against 2.440. "
    "B2-plain and B3 are lower, but they don't meet the quality targets, so they don't count as the best "
    "baseline. The best baseline has to meet the same quality targets on the same configurations.")
end = image(s, FIG + "p1_vs_baselines_overall.png", 0.6, 1.35, 12.1, 4.4)
text(s, 0.6, end + 0.55, 12.1, 0.8, "p95: B1 26.064 ms, B2-iter 36.339 ms, P1 5.171 ms, Oracle 5.172 ms. "
     "B2-plain and B3 do not meet the quality targets.", size=17)

# ===================================================================================== 13 latency vs selectivity
s = new_slide("Latency vs selectivity (RQ1)", ["report/figures/latency_vs_selectivity.pdf", RESULTS],
    "Figure 1 from the paper, which answers RQ1. Each point is 90 configurations. Exact search goes from "
    "1.199 ms at 0.1 percent to 26.030 ms at 90 percent. Iterative HNSW goes the other way, from 35.916 down "
    "to 2.503. At 2 percent exact search is faster, 3.369 against 6.865 ms. At 5 percent it flips, 6.468 "
    "against 4.347. So the two cross between 2 and 5 percent, which supports our hypothesis, and P1 stays "
    "out of both slow regions.")
end = image(s, "report/figures/latency_vs_selectivity.pdf", 0.6, 1.3, 12.1, 3.3,
            caption="Figure: report/figures/latency_vs_selectivity.pdf (paper Fig. 1), each point summarizes 90 configurations")
L4 = ["0.1%", "2%", "5%", "90%"]
table(s, 0.6, end + 0.5, 7.4, [
    ["Median (ms)", *L4],
    ["B1 exact", "1.199", "3.369", "6.468", "26.030"],
    ["B2-iter", "35.916", "6.865", "4.347", "2.503"],
], [1.8, 1, 1, 1, 1], size=14, row_h=0.4)
text(s, 8.4, end + 0.5, 4.3, 1.6, "The two lines cross between 2% and 5%. P1 stays off the slow side of both.",
     size=17)

# ===================================================================================== 14 latency single plots
P50, P95 = FIG + "latency_p50_vs_selectivity.png", FIG + "latency_p95_vs_selectivity.png"
s = new_slide("Median and tail, up close", [P50, P95, RESULTS],
    "Same data, one statistic per chart: median on the left, p95 on the right. The paper's point holds on "
    "both: exact and iterative HNSW cross between 2 and 5 percent. The one tail result to remember is at 5 "
    "percent, where P1's p95 is 8.117 ms against B1's 6.726, with an interval that includes zero. So this run "
    "doesn't establish that loss statistically. On the median side, at 2 percent exact search takes 3.369 ms and "
    "iterative HNSW 6.865, and at 5 percent it's 6.468 against 4.347.")
for k, f in enumerate([P50, P95]):
    image(s, f, 0.6 + k * 6.25, 1.5, 5.85, 4.9, center=False)
text(s, 0.6, 6.25, 12.1, 0.4, "The crossover is between 2% and 5%. At 5%, P1's p95 is 8.117 ms vs 6.726 ms for exact search, within noise.",
     size=16)

# ===================================================================================== 15 quality
s = new_slide("Quality vs selectivity", ["report/figures/quality_vs_selectivity.pdf", RESULTS],
    "Figure 2, quality. The dashed lines are the targets, recall 0.95 and completeness 0.99. B2-plain is "
    "complete for only 39.5 percent of configurations. B3 picks non-iterative HNSW from 2 percent on, and "
    "there its completeness is zero even though it's fast. Even iterative HNSW misses at 0.1 percent: recall "
    "0.846 and 95.6 percent complete. P1 meets both targets at every level.")
image(s, "report/figures/quality_vs_selectivity.pdf", 0.6, 1.3, 6.4, 4.9,
      caption="Figure: report/figures/quality_vs_selectivity.pdf (paper Fig. 2)", center=False)
text(s, 7.4, 1.5, 5.3, 5.0, [
    "- The dashed lines are the targets: recall 0.95, completeness 0.99",
    "- B2-plain is complete for only 39.5% of configurations",
    "- From 2%, the planner (B3) picks plain HNSW and no answer is complete",
    "- Even iterative HNSW misses at 0.1%: recall 0.846, 95.6% complete",
    "- P1 meets both targets at every level"], size=17, space=10)

# ===================================================================================== 16 quality single plots
REC, COMP = FIG + "recall_vs_selectivity.png", FIG + "completeness_vs_selectivity.png"
s = new_slide("Recall and completeness, up close", [REC, COMP, RESULTS],
    "Recall and completeness on separate charts. Same message as Figure 2: P1 meets both targets at every "
    "level, and iterative scanning alone is still incomplete at 0.1 percent. Overall, P1's mean strict "
    "recall is 0.9905 with 100 percent completeness, while B2-iter has 0.9679 and 99.5 percent, and B3 "
    "0.8275 and 72.8 percent.")
for k, f in enumerate([REC, COMP]):
    image(s, f, 0.6 + k * 6.25, 1.5, 5.85, 4.9, center=False)
text(s, 0.6, 6.25, 12.1, 0.4, "P1 hits both targets at every level. Iterative HNSW on its own still falls short at 0.1%.",
     size=16)

# ===================================================================================== 17 cdf
s = new_slide("Latency distribution", [FIG + "latency_cdf.png", "report/generated/overall_table.tex", RESULTS],
    "All test configurations in one distribution. The numbers to read with it are from Table 1: P1's p50 and "
    "p95 are 2.442 and 5.171 ms, almost the same as the Oracle. B1 and B2-iter have p95s of 26.064 and "
    "36.339. B2-plain and B3 are faster, but they're complete for only 39.5 and 72.8 percent of configurations. "
    "The mean tells the same story: 2.713 ms for P1 against 10.366 ms for the best baseline that meets quality. "
    "That closes the results part. Next, how close P1 gets to the Oracle.")
end = image(s, FIG + "latency_cdf.png", 0.6, 1.3, 12.1, 4.55)
text(s, 0.6, end + 0.55, 12.1, 0.8, "P1's p50 / p95 is 2.442 / 5.171 ms, next to the Oracle's 2.440 / 5.172 ms. "
     "B2-plain and B3 are faster but complete for only 39.5% and 72.8% of configurations.", size=17)

# ===================================================================================== 18 oracle
s = new_slide("P1 vs the Oracle (RQ2)", [FIG + "p1_vs_oracle_by_level.png", "report/generated/metrics.tex", RESULTS],
    "The Oracle takes the faster measured median of B1 and B2-iter for each configuration. It ignores "
    "quality and routing cost, so it's a hindsight reference. P1 sends every test configuration up to 2 "
    "percent to exact search, everything from 10 percent up to iterative HNSW, and 4 of 90 at 5 percent to "
    "exact search. It agrees with the Oracle's choice on 98.1 percent of configurations and captures 99.9, "
    "100.0 and 99.4 percent of its p50, p95 and mean gain. P1 is timed separately, so its p95 can come out "
    "about 0.001 ms below the Oracle's through noise.")
image(s, FIG + "p1_vs_oracle_by_level.png", 0.6, 1.3, 6.0, 4.6, center=False)
table(s, 6.9, 1.35, 5.8, [
    ["Test split", "P1 routes to"],
    ["Up to 2%", "B1, every configuration"],
    ["5%", "B1 for 4 of 90"],
    ["10% and up", "B2-iter, every configuration"],
    ["Same arm as the Oracle", "98.1% of configurations"],
    ["Gain captured p50 / p95 / mean", "99.9% / 100.0% / 99.4%"],
], [2.9, 2.9], size=14, row_h=0.45, aligns=LEFT2)
text(s, 6.9, 4.3, 5.8, 2.4, [
    "- The Oracle picks the faster of B1 and B2-iter after the fact, and ignores quality and routing cost",
    "- P1 is timed in its own runs, so noise can put its p95 about 0.001 ms under the Oracle's"],
    size=15)

# ===================================================================================== 19 per level
s = new_slide("Results per selectivity level (RQ3)", ["report/generated/negative_table.tex", RESULTS],
    "Overall success doesn't mean success at every level. Under the strict rule, none of the nine levels "
    "passes both latency comparisons. The median passes only at 2 and 10 percent, and the p95 only at 0.5 "
    "and 1 percent. This is Table 2 from the paper: five losses where the interval excludes zero, at 0.1, 50 "
    "and 90 percent. At 50 and 90 percent, B3 already returns complete, high-recall results faster than P1. "
    "At 5 percent the p95 is 8.117 against B1's 6.726 ms, but that interval includes zero, so this run "
    "doesn't establish the loss.")
neg = [["Level", "Statistic", "Best baseline", "Δ (ms)", "95% CI"],
       ["0.1%", "p50", "B3", "+0.024", "[+0.001, +0.053]"],
       ["5%", "p95", "B1", "+1.391", "[−0.084, +3.743]"],
       ["50%", "p50", "B3", "+0.159", "[+0.067, +0.266]"],
       ["50%", "p95", "B3", "+0.169", "[+0.093, +0.313]"],
       ["90%", "p50", "B3", "+0.106", "[+0.018, +0.200]"],
       ["90%", "p95", "B2-plain", "+0.162", "[+0.105, +0.286]"]]
nc = {(i, j): RED for i in (1, 3, 4, 5, 6) for j in (3, 4)}
end = table(s, 0.6, 1.4, 7.0, neg, [1.0, 1.1, 1.5, 1.1, 2.0], size=15, row_h=0.48, colors=nc)
text(s, 0.6, end + 0.15, 7.0, 0.8, "Δ = P1 minus the best baseline that meets quality. Only the 5% row is within noise.",
     size=13, color=GRAY)
text(s, 8.0, 1.4, 4.7, 5.2, [
    "- No level wins on both median and p95",
    "- Median wins only at 2% and 10%, p95 only at 0.5% and 1%",
    "- At 50% and 90%, the planner is already complete and a bit faster",
    "- At 5%, the p95 gap (8.117 vs 6.726 ms) is within noise"], size=16, space=10)

# ===================================================================================== 20 hnsw
s = new_slide("HNSW parameter check", [FIG + "hnsw_sensitivity.png", METHOD, SETUP],
    "Could we just tune HNSW instead? The HNSW parameters were fixed before tuning: m 16, ef construction "
    "64, ef search 100. Four calibration-only variants check search width, ordering and scan limits; this "
    "figure shows them. There was also a predefined recall guard for broad filters that could raise ef search "
    "from 100 to 200. It didn't trigger.")
end = image(s, FIG + "hnsw_sensitivity.png", 0.6, 1.3, 12.1, 3.6,
            caption=f"Figure: {FIG}hnsw_sensitivity.png (calibration-only variants, runner revision d56f7f3)")
text(s, 0.6, end + 0.5, 12.1, 1.6, [
    "- We fixed m = 16, ef_construction = 64 and ef_search = 100 before tuning T",
    "- Four variants, run on calibration only, test search width, ordering and scan limits",
    "- A recall guard could raise ef_search from 100 to 200 for broad filters. It never triggered"], size=17)

# ===================================================================================== 21 limitations
s = new_slide("Discussion and limitations", [DISC],
    "The overall gain comes from adapting to selectivity: each fixed strategy has a region where it's slow or "
    "incomplete, and the router doesn't need to beat the best method inside each region. The limits are "
    "real, though. A row-count threshold can't see correlation between the vectors and the filter, or how "
    "hard a single query is for HNSW. The calibration objective is nearly flat, so a mean-optimal T can "
    "accept a worse tail near 5 percent. The losses at broad filters show that overhead and fixed HNSW "
    "choices still matter. And this is one dataset, one numeric attribute, one host, warm cache and one "
    "client, with 90 test vectors. The 4,724-row threshold is not a universal rule.")
sub(s, 0.6, 1.4, 5.8, "Why it works")
text(s, 0.6, 1.95, 5.8, 4.6, [
    "- Every fixed plan is slow or incomplete somewhere. The router avoids those spots",
    "- It doesn't need to be the fastest within each region to win overall",
    "- The decision is cheap: 1.5 µs in a tight loop, 9.8 µs live",
    "- The broad-filter losses show the overhead and HNSW settings still matter"], size=17, space=10)
sub(s, 6.9, 1.4, 5.8, "Limitations")
text(s, 6.9, 1.95, 5.8, 4.8, [
    "- A row count can't see vector/filter correlation or per-query HNSW difficulty",
    "- Any T from 2,092 to 4,909 is within 1% of the best mean, and tuning for the mean can cost tail latency near 5%",
    "- 100 histogram buckets aren't precise for narrow filters",
    "- One dataset, one number column, static data, one machine, warm cache, one client, 90 test vectors",
    "- 4,724 is specific to this hardware, settings and statistics"], size=16, space=8)

# ===================================================================================== 22 conclusion
s = new_slide("Conclusion", [CONCL, "report/main.tex"],
    "To wrap up. For RQ1, exact and iterative HNSW cross between 2 and 5 percent, which supports our "
    "hypothesis. For RQ2, a router that uses only cached statistics meets the overall targets: recall 0.9905, "
    "100 percent complete, and a p50 and p95 of 2.442 and 5.171 ms, without changing the database engine or "
    "indexes. For RQ3, no single level passes both strict latency comparisons, and there are measurable "
    "losses for very narrow and broad filters. That's the limit of one threshold. Next we'd test new "
    "datasets, filter correlations and concurrent workloads, and calibrate for tail latency or quality-aware "
    "plan costs directly. Thanks, happy to take questions.", dark=True)
text(s, 0.6, 1.4, 12.1, 3.2, [
    [b("RQ1  "), r_("Exact search is faster up to 2%, iterative HNSW from 5% on, as we expected.")],
    [b("RQ2  "), r_("Yes, overall. Recall@10 0.9905, every answer complete, median 2.442 ms and p95 5.171 ms, "
                    "44.3% and 80.2% lower than the best baseline that meets quality.")],
    [b("RQ3  "), r_("No single level wins on both median and p95, and it still loses a little on very narrow and very broad filters.")]],
    size=20, space=16, color=LIGHT)
sub(s, 0.6, 4.2, 12.1, "Future work", color=ACCENT_DARK)
text(s, 0.6, 4.7, 12.1, 1.2, [
    "- Try other datasets, correlated filters and concurrent workloads",
    "- Tune for tail latency directly, or give plans a quality-aware cost"], size=18, color=LIGHT)
text(s, 0.6, 6.0, 12.1, 0.4, "Thanks! Questions?", size=18, bold=True, color=ACCENT_DARK)

# ---------------------------------------------------------------- save
for i, sl in enumerate(prs.slides, start=1):
    for sh in sl.shapes:
        assert sh.left >= 0 and sh.top >= 0, (i, sh.name)
        assert sh.left + sh.width <= prs.slide_width + 10 and sh.top + sh.height <= prs.slide_height + 10, (i, sh.name)
prs.save(OUT / f"{STEM}.pptx")
(OUT / f"{STEM}_sources.json").write_text(json.dumps(SOURCES, indent=1), encoding="utf-8")
notes = [f"SLIDE {i}: {SOURCES[i-1]['title']}\n{sl.notes_slide.notes_text_frame.text}\n"
         for i, sl in enumerate(prs.slides, start=1)]
(OUT / f"{STEM}_speaker_notes.txt").write_text("\n".join(notes), encoding="utf-8")
print(f"wrote {len(prs.slides)} slides")
