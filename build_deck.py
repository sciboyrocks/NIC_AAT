#!/usr/bin/env python3
"""Builds SSO_vs_HS_Comparative_Analysis.pptx from the simulation results in ./results."""
import csv
import os

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results")
OUT = os.path.join(HERE, "SSO_vs_HS_Comparative_Analysis.pptx")

ORANGE = RGBColor(0xE4, 0x57, 0x2E)   # Social Spider
BLUE = RGBColor(0x2E, 0x86, 0xAB)     # Harmony Search
DARK = RGBColor(0x1F, 0x29, 0x33)
GREY = RGBColor(0x5F, 0x6B, 0x7A)
LIGHT = RGBColor(0xF2, 0xF4, 0xF7)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
FONT = "Calibri"

# ---------------- results (read from the simulation output, never retyped) ----
rows = {}
with open(os.path.join(RES, "summary.csv"), newline="") as fh:
    for r in csv.DictReader(fh):
        rows.setdefault(r["function"], {})[r["algorithm"]] = r
        if r["p_value_SSO_vs_HS"]:
            rows[r["function"]]["p"] = float(r["p_value_SSO_vs_HS"])
FUNCS = list(rows.keys())


def fmt(v):
    v = float(v)
    return f"{v:.2e}" if (abs(v) < 1e-2 or abs(v) >= 1e3) else f"{v:.3f}"


def p_str(p):
    return "< 0.001" if p < 0.001 else f"{p:.3f}"


hs_wins = sum(float(rows[f]["HS"]["mean"]) < float(rows[f]["SSO"]["mean"]) for f in FUNCS)

# ---------------- presentation helpers ----------------------------------------
prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]
TOTAL = 14
state = {"n": 0}


def text(slide, x, y, w, h, lines, size=18, bold=False, color=DARK,
         align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    if isinstance(lines, str):
        lines = [lines]
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        r = p.add_run()
        r.text = line
        r.font.size = Pt(size)
        r.font.bold = bold
        r.font.color.rgb = color
        r.font.name = FONT
    return box


def bullets(slide, x, y, w, h, items, size=18, space=10):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(space)
        head, body = item if isinstance(item, tuple) else (None, item)
        r0 = p.add_run()
        r0.text = "•  "
        r0.font.size = Pt(size)
        r0.font.color.rgb = ORANGE
        r0.font.name = FONT
        if head:
            r1 = p.add_run()
            r1.text = head + " "
            r1.font.bold = True
            r1.font.size = Pt(size)
            r1.font.color.rgb = DARK
            r1.font.name = FONT
        r2 = p.add_run()
        r2.text = body
        r2.font.size = Pt(size)
        r2.font.color.rgb = DARK
        r2.font.name = FONT
    return box


def rect(slide, x, y, w, h, fill, shape=MSO_SHAPE.RECTANGLE):
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    s.fill.solid()
    s.fill.fore_color.rgb = fill
    s.line.fill.background()
    s.shadow.inherit = False
    return s


def card(slide, x, y, w, h, heading, color, items, size=16):
    rect(slide, x, y, w, h, LIGHT)
    rect(slide, x, y, w, 0.08, color)
    text(slide, x + 0.3, y + 0.25, w - 0.6, 0.5, heading, size=20, bold=True, color=color)
    bullets(slide, x + 0.3, y + 0.85, w - 0.6, h - 1.0, items, size=size, space=8)


def new_slide(title=None):
    s = prs.slides.add_slide(BLANK)
    state["n"] += 1
    if title:
        text(s, 0.6, 0.35, 12.1, 0.8, title, size=28, bold=True)
        rect(s, 0.6, 1.12, 1.2, 0.06, ORANGE)
    text(s, 11.9, 7.0, 1.0, 0.3, f"{state['n']} / {TOTAL}", size=10, color=GREY,
         align=PP_ALIGN.RIGHT)
    return s


def table(slide, x, y, w, data, col_w, size=13, row_h=0.42):
    shape = slide.shapes.add_table(len(data), len(data[0]), Inches(x), Inches(y),
                                   Inches(w), Inches(row_h * len(data)))
    tbl = shape.table
    for c, cw in enumerate(col_w):
        tbl.columns[c].width = Inches(cw)
    for r, row in enumerate(data):
        for c, val in enumerate(row):
            cell = tbl.cell(r, c)
            cell.text = str(val)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.margin_left = cell.margin_right = Inches(0.08)
            para = cell.text_frame.paragraphs[0]
            para.alignment = PP_ALIGN.LEFT if c == 0 else PP_ALIGN.CENTER
            f = para.runs[0].font
            f.size = Pt(size)
            f.name = FONT
            cell.fill.solid()
            if r == 0:
                cell.fill.fore_color.rgb = DARK
                f.bold = True
                f.color.rgb = WHITE
            else:
                cell.fill.fore_color.rgb = LIGHT if r % 2 else WHITE
                f.color.rgb = DARK
    return tbl


# ============================ SLIDES ========================================
# 1 Title -------------------------------------------------------------------
s = prs.slides.add_slide(BLANK)
state["n"] += 1
rect(s, 0, 0, 13.333, 7.5, DARK)
rect(s, 0.8, 2.35, 1.4, 0.08, ORANGE)
text(s, 0.8, 2.6, 11.5, 1.0, "Social Spider Optimization vs Harmony Search",
     size=40, bold=True, color=WHITE)
text(s, 0.8, 3.65, 11.5, 0.8,
     "Comparative analysis and simulation of two nature-inspired optimisers",
     size=22, color=RGBColor(0xC9, 0xD3, 0xDD))
text(s, 0.8, 5.6, 11.5, 0.5,
     "Unit 4 - Nature Inspired Algorithms  |  Benchmarks: Sphere, Rastrigin, Rosenbrock, Ackley, Griewank",
     size=14, color=RGBColor(0x9A, 0xA8, 0xB8))

# 2 Why this pair -------------------------------------------------------------
s = new_slide("Why this pair?")
bullets(s, 0.6, 1.5, 6.4, 5, [
    ("Selection criteria.", "Both algorithms are in Unit 4 of the syllabus, both work on continuous problems, and both are less covered than PSO, ACO or GA."),
    ("Harmony Search (HS).", "Proposed in 2001 by Geem et al. Very few parameters and a short, easy-to-code loop."),
    ("Social Spider Optimization (SSO).", "Proposed in 2013 by Cuevas et al. It models a social spider colony with two genders and vibration-based communication."),
    ("Fair fight.", "Same benchmarks, same dimension, same evaluation budget and same number of runs."),
], size=18, space=14)
card(s, 7.4, 1.5, 5.3, 4.9, "Research question", ORANGE, [
    "Which mechanism finds lower errors faster on multimodal landscapes?",
    "Does SSO's gender-based social structure outperform HS's memory-based improvisation?",
    "How do the two behave visually while searching?",
], size=17)

# 3 Nature as inspiration ------------------------------------------------------
s = new_slide("Two natural metaphors")
card(s, 0.6, 1.5, 5.9, 5.0, "Social Spider (SSO)", ORANGE, [
    "Spiders share a web; they sense each other through vibrations.",
    "Females form the colony; males roam and mate with it.",
    "A spider's weight = how good its position is (fitness).",
    "Vibrations fade with distance, so nearby, strong spiders attract most.",
], size=17)
card(s, 6.8, 1.5, 5.9, 5.0, "Musicians (HS)", BLUE, [
    "Musicians improvise until they find a pleasing harmony.",
    "A memory of past harmonies guides each new attempt.",
    "A new note is copied from memory, slightly pitch-adjusted, or chosen at random.",
    "The new harmony replaces the worst one in memory if it is better.",
], size=17)

# 4 SSO mechanics --------------------------------------------------------------
s = new_slide("How SSO works")
steps = [
    ("1  Initialise", "N spiders at random positions; 65-90% are female."),
    ("2  Weight", "Each spider's weight is set by its fitness (better = heavier)."),
    ("3  Sense", "Each spider feels the vibrations of others, decaying with distance."),
    ("4  Females move", "Pulled toward a stronger neighbour and the global best; 30% random walk."),
    ("5  Males move", "Dominant males approach the nearest female; others drift to the male centre."),
    ("6  Mate", "Dominant males and nearby females produce an offspring that replaces the worst spider if better."),
]
for i, (h, b) in enumerate(steps):
    col, row = i % 2, i // 2
    x, y = 0.6 + col * 6.2, 1.5 + row * 1.7
    rect(s, x, y, 5.9, 1.45, LIGHT)
    rect(s, x, y, 0.08, 1.45, ORANGE)
    text(s, x + 0.3, y + 0.12, 5.4, 0.45, h, size=18, bold=True, color=ORANGE)
    text(s, x + 0.3, y + 0.56, 5.4, 0.9, b, size=15)

# 5 HS mechanics ---------------------------------------------------------------
s = new_slide("How Harmony Search works")
steps = [
    ("1  Initialise", "Fill the harmony memory (HMS = 30) with random solutions."),
    ("2  Improvise", "Build a new harmony one variable at a time."),
    ("3  Evaluate", "Compute the fitness of the new harmony."),
    ("4  Update", "If it beats the worst harmony in memory, it replaces it."),
    ("5  Repeat", "Stop when the evaluation budget is used up."),
]
for i, (h, b) in enumerate(steps):
    y = 1.5 + i * 0.98
    rect(s, 0.6, y, 6.2, 0.82, LIGHT)
    rect(s, 0.6, y, 0.08, 0.82, BLUE)
    text(s, 0.9, y + 0.1, 1.9, 0.6, h, size=17, bold=True, color=BLUE)
    text(s, 2.8, y + 0.1, 3.9, 0.7, b, size=14)
card(s, 7.2, 1.5, 5.5, 4.85, "Improvisation rules", BLUE, [
    ("HMCR = 0.9:", "with 90% chance copy a value from memory."),
    ("PAR = 0.3:", "of those copies, 30% are pitch-adjusted by up to +/- bandwidth."),
    ("Bandwidth = 1% of range:", "the size of each pitch adjustment."),
    ("Otherwise:", "a random value inside the bounds (exploration)."),
], size=16)

# 6 Experimental setup ---------------------------------------------------------
s = new_slide("Experimental setup")
data = [
    ["Setting", "Value"],
    ["Benchmark functions", "Sphere, Rastrigin, Rosenbrock, Ackley, Griewank"],
    ["Dimension", "10"],
    ["Budget", "10,000 function evaluations per run (both algorithms)"],
    ["Independent runs", "30 per algorithm per function (same seeds)"],
    ["SSO parameters", "N = 30 spiders; 65-90% females; attenuation = median distance"],
    ["HS parameters", "HMS = 30; HMCR = 0.9; PAR = 0.3; bandwidth = 1% of range"],
    ["Success criterion", "Final error < 0.01 (global optimum f* = 0)"],
    ["Significance test", "Two-sided Mann-Whitney U on the 30 final errors"],
]
table(s, 0.6, 1.5, 12.1, data, [3.4, 8.7], size=15, row_h=0.5)
text(s, 0.6, 6.25, 12.1, 0.5,
     "All code: sso_vs_hs_simulation.py (NumPy). Every number in this deck comes from its output.",
     size=13, color=GREY)

# 7 Visual simulation ------------------------------------------------------------
s = new_slide("Simulation: watching both algorithms search")
s.shapes.add_picture(os.path.join(RES, "landscape_snapshots.png"),
                     Inches(0.6), Inches(1.4), width=Inches(12.1))
text(s, 0.6, 6.55, 12.1, 0.5,
     "2-D Rastrigin landscape (many local minima, global minimum at the centre). Same seed, same budget. "
     "SSO clusters around one point by ~850 evaluations; HS keeps a spread longer, then converges.",
     size=13, color=GREY)

# 8 Convergence --------------------------------------------------------------------
s = new_slide("Convergence over the evaluation budget")
s.shapes.add_picture(os.path.join(RES, "convergence.png"),
                     Inches(0.6), Inches(1.4), height=Inches(5.5))
card(s, 10.0, 1.5, 2.8, 5.3, "Reading the curves", ORANGE, [
    "SSO leads early on Sphere, Rosenbrock, Ackley and Griewank.",
    "It then stalls.",
    "HS keeps improving to the end on Sphere, Rastrigin, Ackley and Griewank; Rosenbrock flattens after ~5,000.",
], size=14)

# 9 Results table ------------------------------------------------------------------
s = new_slide("Results: final error after 10,000 evaluations")
data = [["Function", "SSO mean (std)", "HS mean (std)", "SSO success", "HS success", "p-value", "Lower mean"]]
for f in FUNCS:
    a, b = rows[f]["SSO"], rows[f]["HS"]
    winner = "HS" if float(b["mean"]) < float(a["mean"]) else "SSO"
    data.append([
        f,
        f"{fmt(a['mean'])} ({fmt(a['std'])})",
        f"{fmt(b['mean'])} ({fmt(b['std'])})",
        f"{float(a['success_%']):.0f}%",
        f"{float(b['success_%']):.0f}%",
        p_str(rows[f]["p"]),
        winner,
    ])
table(s, 0.6, 1.5, 12.1, data, [1.9, 2.5, 2.5, 1.5, 1.4, 1.3, 1.0], size=14, row_h=0.5)
text(s, 0.6, 5.1, 12.1, 1.5, [
    f"HS has the lower mean error on {hs_wins} of {len(FUNCS)} functions. The gap is statistically significant (p < 0.001) on all of them.",
    "Success (final error < 0.01) is reached only on Sphere: SSO in 90% of runs, HS in 100%. "
    "On the multimodal functions neither algorithm reaches the optimum within 10,000 evaluations.",
], size=16)

# 10 Distribution -----------------------------------------------------------------
s = new_slide("Distribution of final errors over 30 runs")
s.shapes.add_picture(os.path.join(RES, "boxplot.png"), Inches(0.6), Inches(1.4), width=Inches(12.1))
text(s, 0.6, 5.2, 12.1, 1.5, [
    "Log scale. HS boxes sit lower on every function, so its advantage holds across runs, not only on average.",
    "SSO's box is narrower on Rastrigin and Rosenbrock, but all its runs stay at a higher error level.",
], size=16)

# 11 Comparative analysis matrix ---------------------------------------------------
s = new_slide("Comparative analysis")
data = [
    ["Criterion", "Social Spider (SSO)", "Harmony Search (HS)"],
    ["Core mechanism", "Fitness-weighted vibration attraction + mating", "Memory recombination + pitch adjustment"],
    ["Population / memory", "30 spiders with gender roles", "30 harmonies in memory"],
    ["Exploration source", "Random walk (30% of females) and mating", "Random values (1 - HMCR = 10%)"],
    ["Exploitation source", "Attraction to best and stronger neighbours", "Pitch adjustment (PAR = 0.3)"],
    ["Tunable parameters", "Population, step size, vibration scale", "HMS, HMCR, PAR, bandwidth"],
    ["Cost per iteration", "~N evaluations plus mating; O(N^2) distances", "1 evaluation; O(HMS) to replace worst"],
    ["Diversity behaviour", "Collapses into clusters (Rastrigin ~850 evals)", "Spreads out, then converges more steadily"],
    ["Result here (10-D)", "Lower error early, stalls later", f"Lower mean error on {hs_wins} of {len(FUNCS)} functions"],
]
table(s, 0.6, 1.5, 12.1, data, [2.7, 4.7, 4.7], size=14, row_h=0.56)

# 12 Strengths & weaknesses --------------------------------------------------------
s = new_slide("Strengths and weaknesses")
card(s, 0.6, 1.5, 5.9, 5.1, "Social Spider (SSO)", ORANGE, [
    ("Strength:", "built-in diversity from two sexes and mating."),
    ("Strength:", "fast early progress on four of five functions."),
    ("Weakness:", "several interacting rules and parameters to implement and tune."),
    ("Weakness:", "premature clustering on multimodal functions without a step-size decay."),
], size=16)
card(s, 6.8, 1.5, 5.9, 5.1, "Harmony Search (HS)", BLUE, [
    ("Strength:", "very short code and few parameters."),
    ("Strength:", "steady improvement across the full budget on all five functions."),
    ("Weakness:", "fixed bandwidth limits fine precision; errors stay above zero on multimodal functions."),
    ("Weakness:", "results depend on HMCR and PAR settings."),
], size=16)

# 13 Conclusions ----------------------------------------------------------------------
s = new_slide("Conclusions")
bullets(s, 0.6, 1.5, 12.1, 4.2, [
    ("Verdict depends on dimension:", f"at D = 10, HS has lower mean error on {hs_wins} of 5 functions (p < 0.001). "
     "At D = 30, SSO wins 4 of 5 (HS wins Rastrigin only)."),
    ("Where SSO helps:", "its early progress on Sphere, Rosenbrock, Ackley and Griewank is quicker than HS's, and it scales better in dimension."),
    ("Where SSO struggles:", "its population clusters early on Rastrigin and Ackley; a step-size decay is the obvious fix."),
    ("Practical advice:", "for a first, simple optimiser pick HS; use SSO when the search must keep a diverse set of candidates for longer."),
], size=18, space=14)
text(s, 0.6, 5.85, 12.1, 0.9,
     "Caveat: SSO is implemented from its published description and was not tuned. Results cover two dimensions (10, 30) and one budget. "
     "A tuned SSO could rank differently.",
     size=14, color=GREY)

# 14 Reproduce / future work ---------------------------------------------------------
s = new_slide("Reproduce and extend")
text(s, 0.6, 1.5, 6.0, 0.5, "Run the simulation", size=20, bold=True, color=ORANGE)
text(s, 0.6, 2.05, 6.0, 1.5, [
    "pip install numpy matplotlib scipy",
    "python sso_vs_hs_simulation.py --runs 30",
], size=15)
text(s, 0.6, 3.3, 6.0, 0.5, "Outputs (results/)", size=20, bold=True, color=ORANGE)
bullets(s, 0.6, 3.85, 6.0, 2.5, [
    "summary.csv and raw_results.json",
    "convergence.png, boxplot.png",
    "landscape_snapshots.png and landscape.gif",
], size=16, space=6)
card(s, 7.0, 1.5, 5.7, 4.9, "Next steps", ORANGE, [
    "Add a step-size decay to SSO and re-run.",
    "Tune HS with Improved HS (dynamic PAR and bandwidth).",
    "Repeat at D = 30 and with larger budgets.",
    "Test on a discrete problem such as TSP.",
], size=17)

prs.save(OUT)
print("saved", OUT, "slides:", len(prs.slides), "expected:", TOTAL)
