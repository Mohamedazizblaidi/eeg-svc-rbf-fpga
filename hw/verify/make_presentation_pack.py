"""make_presentation_pack.py -- build a short slide deck and a one-page PDF.

Research flag only -- never a diagnosis, not a medical device.

All facts come from verified project artifacts. No invented numbers.
"""
import os

from pptx import Presentation
from pptx.util import Inches, Pt
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table,
                                TableStyle)

from rtl_emulator import ROOT

FIG = os.path.join(ROOT, "hw", "figures")
os.makedirs(FIG, exist_ok=True)

SLIDES = [
    ("Title", [
        "FPGA implementation of a deployed SVC-RBF research classifier",
        "Subject-level ADHD vs Control flag from EEG",
        "RESEARCH FLAG ONLY — never a diagnosis, not a medical device",
    ]),
    ("The data and the question", [
        "121 subjects: 61 ADHD, 60 Control, ages 7-12",
        "19 EEG channels at 128 Hz; 2,166,383 raw rows",
        "One summary row per subject (row-level classification would leak)",
        "380 features engineered, best 60 selected inside the CV pipeline",
        "Question: ADHD (1) or Control (0) for one subject",
    ]),
    ("The deployed model", [
        "SVC-RBF: compares a subject to 60 support vectors",
        "Similarity = exp(-gamma x distance^2); weighted votes are summed",
        "Final settings: C = 31.43, gamma = 0.004335",
        "Held-out 19-subject test: balanced accuracy 0.739",
        "95% CI [0.518, 0.917] — wide; ROC-AUC CI includes 0.5",
        "Conclusion: research result, not statistically conclusive",
    ]),
    ("Why hardware, and why integers", [
        "Fixed operation count: 60 comparisons + 60 weighted additions",
        "No training on the chip — inference only",
        "Integers instead of floating point: smaller and lower power",
        "Every bit width and saturation rule copied from the golden model",
        "EXP table with 2049 entries + linear interpolation",
    ]),
    ("The design", [
        "FSM: IDLE - LOAD - SCALE - [compare/EXP/ACC] x 60 - FINISH",
        "Modules: scaler, distance lanes, exp_lut, coef_mac, controller",
        "Architecture A: 1 lane, 3901 measured cycles per subject",
        "Architecture B: 8 lanes, 781 measured cycles per subject",
        "Cycle counts measured in simulation; 100 MHz is a target, not measured",
    ]),
    ("Two bugs found by bit-exact checking", [
        "1. Exact self-match: kernel 0 instead of 65536",
        "   XSim mis-elaborated a 17-bit boundary conversion; fixed with >= branch",
        "2. Accumulator never cleared between subjects",
        "   Vector 704 was high by 535 million (sum of 703 previous sums)",
        "   Fixed with a per-vector clear",
        "Both found by comparing intermediate values, not by inspection",
    ]),
    ("Verification results", [
        "GHDL real VHDL simulation: 2,146 vectors, 0 mismatches",
        "Architecture A: PASS 2146 0 0",
        "Architecture B: PASS 2146 0 0",
        "Software RTL emulator: 2146/2146 bit-exact",
        "Static port audit: PASS - no wiring errors",
        "Open-source netlists + rough estimates for both architectures",
    ]),
    ("What we do NOT have — say it clearly", [
        "No Vivado LUT / DSP / BRAM / Fmax / power figures",
        "No bitstream and no real-board test",
        "Open-source estimates exist but are NOT vendor figures",
        "No clinical validation; small test set with wide intervals",
        "All outputs are research flags, not a diagnosis, not a medical device",
    ]),
    ("How to reproduce", [
        "python hw\\verify\\rtl_audit.py",
        "python hw\\verify\\rtl_emulator.py",
        "python hw\\verify\\predict.py",
        "python hw\\verify\\edge_cases.py",
        "python hw\\verify\\open_source\\ghdl_flow.py --step all --lanes 8",
        "Details: HARDWARE_VERIFICATION.md and EXPLAIN_TOMORROW/",
    ]),
]


def build_pptx():
    prs = Presentation()
    for title, bullets in SLIDES:
        slide = prs.slides.add_slide(prs.slide_layouts[6])
        box = slide.shapes.add_textbox(Inches(0.6), Inches(0.4), Inches(12), Inches(0.9))
        box.text_frame.text = title
        box.text_frame.paragraphs[0].runs[0].font.size = Pt(30)
        body = slide.shapes.add_textbox(Inches(0.8), Inches(1.5), Inches(11.8), Inches(5.5))
        tf = body.text_frame
        tf.word_wrap = True
        for i, line in enumerate(bullets):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.text = ("- " if not line.startswith("   ") else "") + line
            p.font.size = Pt(18 if not line.startswith("   ") else 15)
        if title == "Verification results":
            img = os.path.join(FIG, "simulated_latency.png")
            if os.path.exists(img):
                slide.shapes.add_picture(img, Inches(8.0), Inches(4.2), width=Inches(4.5))
    out = os.path.join(FIG, "PROJECT_TALK.pptx")
    prs.save(out)
    return out


def build_pdf():
    out = os.path.join(FIG, "PROJECT_ONE_PAGER.pdf")
    doc = SimpleDocTemplate(out, pagesize=A4,
                            leftMargin=18 * mm, rightMargin=18 * mm,
                            topMargin=16 * mm, bottomMargin=16 * mm)
    styles = {"title": None}
    from reportlab.lib.styles import getSampleStyleSheet
    ss = getSampleStyleSheet()
    h1, h2, body = ss["Title"], ss["Heading2"], ss["BodyText"]
    body.fontSize = 9.5
    story = [
        Paragraph("SVC-RBF FPGA Core — One-Page Summary", h1),
        Paragraph("Research flag only — never a diagnosis, not a medical device.", body),
        Spacer(1, 5 * mm),
        Paragraph("What it is", h2),
        Paragraph("A bit-exact integer hardware implementation of the deployed subject-level "
                  "ADHD-vs-Control SVC-RBF classifier. 60 selected features in; one decision "
                  "value and bit out. No model or weights were changed.", body),
        Spacer(1, 4 * mm),
        Paragraph("Verified facts", h2),
    ]
    data = [
        ["Item", "Result"],
        ["Full 2,146-vector HDL simulation (A and B)", "PASS 2146 0 0"],
        ["Software RTL emulator", "2146/2146 bit-exact"],
        ["Static port audit", "PASS"],
        ["Measured simulation latency", "A: 3901 cycles/vector; B: 781"],
        ["Open-source netlists + estimates", "Available for both architectures"],
    ]
    t = Table(data, colWidths=[105 * mm, 60 * mm])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#4C78A8")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
        ("FONTSIZE", (0, 0), (-1, -1), 8.5),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    story += [t, Spacer(1, 4 * mm), Paragraph("What is NOT available", h2),
              Paragraph("No Vivado LUT/DSP/BRAM/Fmax/power figures. No bitstream or board test. "
                        "Open-source estimates are not vendor results. No clinical validation; "
                        "test balanced accuracy 0.739 with 95% CI [0.518, 0.917].", body),
              Spacer(1, 4 * mm), Paragraph("Two bugs found and fixed", h2),
              Paragraph("(1) self-match kernel 0 instead of 65536; (2) accumulator not cleared "
                        "between subjects. Both found by number-by-number comparison with the "
                        "golden model.", body),
              Spacer(1, 4 * mm), Paragraph("Reproduce", h2),
              Paragraph("python hw\\verify\\rtl_audit.py | rtl_emulator.py | predict.py | "
                        "edge_cases.py | open_source\\ghdl_flow.py --step all", body)]
    doc.build(story)
    return out


def main():
    print(f"PRESENTATION: {build_pptx()}")
    print(f"ONE-PAGER:    {build_pdf()}")


if __name__ == "__main__":
    main()
