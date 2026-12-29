#!/usr/bin/env python3
"""Make the student PDFs shown on the course website: one page per slide.

Run after changing a lecture:
    python3 Lecture_notes/make_student_slides.py                 (all lectures)
    python3 Lecture_notes/make_student_slides.py overreaction    (one lecture)

Each lecture is compiled in a temporary folder and the last page of every slide
is kept, when everything has appeared. Your .tex and full PDF are not touched.
Needs pypdf (pip install pypdf).
"""
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from pypdf import PdfWriter

HERE = Path(__file__).resolve().parent
OUT = HERE / "student_slides"
LECTURES = ["introduction", "foundations", "market_efficiency", "underreaction",
            "overreaction", "risk_or_mispricing", "limits_to_arbitrage"]
SKIP = shutil.ignore_patterns("*.aux", "*.nav", "*.log", "*.out", "*.toc", "*.snm",
                              "*.fls", "*.fdb_latexmk", "*.synctex.gz")


def latex(folder, tex):
    run = subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", tex],
                         cwd=folder, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if run.returncode:
        text = run.stdout.decode("latin-1")
        error = re.search(r"^!.*(?:\n.*){0,3}", text, re.M)
        raise RuntimeError(error.group(0) if error else text[-500:])


def make(lecture):
    name = "lecture_" + lecture
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp) / name
        try:
            shutil.copytree(HERE / name, work, ignore=SKIP)
            latex(work, name + ".tex")
            latex(work, name + ".tex")
            nav = (work / (name + ".nav")).read_text(encoding="latin-1")
            pages = re.findall(r"\\beamer@framepages \{\d+\}\{(\d+)\}", nav)
            student = PdfWriter()
            student.append(str(work / (name + ".pdf")), import_outline=False,
                           pages=[int(p) - 1 for p in pages])
            student.write(str(work / "student.pdf"))
            shutil.copy(work / "student.pdf", OUT / (name + ".pdf"))
        except (OSError, RuntimeError) as err:
            return "FAILED %s: %s" % (name, err)
    return "ok %s: %d slides" % (name, len(pages))


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    with ThreadPoolExecutor(4) as pool:
        results = list(pool.map(make, sys.argv[1:] or LECTURES))
    print("\n".join(results))
    sys.exit(any(r.startswith("FAILED") for r in results))
