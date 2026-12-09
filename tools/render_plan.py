"""기획서(.md)를 제작진 전달용 한글 파일로 만듭니다.

사용법:
    python tools/render_plan.py radio_ai/SEASON_PLAN.md --out output/ --skip "원본(24회안)"

지원하는 마크다운: # 제목, ## 중제목, - 목록, 1. 번호 목록, | 표 |, **굵게**, 일반 문단.
맨 위 '>' 인용(내부 메모)과 --skip 으로 지정한 중제목 구간은 넣지 않습니다.
"""
import argparse
import re
import warnings
from pathlib import Path

from hwpx import HwpxDocument

warnings.filterwarnings("ignore")

ROOT = Path(__file__).resolve().parent.parent
MM = 283.465  # HWPUNIT per mm
FONT = "맑은 고딕"
NAVY = "#1B365D"
HEADER_FILL = "#E8EEF5"
BORDER = "#CCCCCC"
BOLD_RE = re.compile(r"\*\*(.+?)\*\*")


def runs_of(text):
    """'**굵게**' 표시를 (글자, 굵게 여부) 목록으로 나눕니다."""
    out, pos = [], 0
    for m in BOLD_RE.finditer(text):
        if m.start() > pos:
            out.append((text[pos:m.start()], False))
        out.append((m.group(1), True))
        pos = m.end()
    if pos < len(text):
        out.append((text[pos:], False))
    return out or [("", False)]


class Writer:
    def __init__(self):
        self.doc = HwpxDocument.new()
        self.doc.set_page_margins(left=int(18 * MM), right=int(18 * MM),
                                  top=int(15 * MM), bottom=int(15 * MM))
        self._styles = {}
        # 새 문서에 기본으로 들어 있는 빈 문단을 첫 문단으로 다시 씁니다.
        self._first = self.doc.paragraphs[0] if self.doc.paragraphs else None

    def style(self, size=10.5, bold=False, color=None):
        key = (size, bold, color)
        if key not in self._styles:
            self._styles[key] = self.doc.ensure_run_style(font=FONT, size=size, bold=bold, color=color)
        return self._styles[key]

    def para(self, text, size=10.5, bold=False, color=None, prefix=""):
        if self._first is not None:
            p, self._first = self._first, None
        else:
            p = self.doc.add_paragraph("", include_run=False)
        if prefix:
            p.add_run(prefix, char_pr_id_ref=self.style(size, True, color))
        for chunk, b in runs_of(text):
            p.add_run(chunk, char_pr_id_ref=self.style(size, bold or b, color))
        return p

    def table(self, rows):
        header, body = rows[0], rows[1:]
        ncol = len(header)
        t = self.doc.add_table(len(rows), ncol)
        if ncol == 4:
            t.set_column_widths([8, 12, 25, 55])
        elif ncol == 2:
            t.set_column_widths([20, 80])
        for r, cells in enumerate(rows):
            for c in range(ncol):
                text = BOLD_RE.sub(r"\1", cells[c] if c < len(cells) else "")
                t.set_cell_text(r, c, text)
                t.set_cell_borders(r, c, color=BORDER)
                if r == 0:
                    t.set_cell_shading(r, c, HEADER_FILL)
        self.para("")
        return t


def parse_table(lines):
    rows = []
    for line in lines:
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if all(re.fullmatch(r":?-{2,}:?", c) for c in cells):
            continue
        rows.append(cells)
    return rows


def render(md_path, out_path, skip=()):
    lines = Path(md_path).read_text(encoding="utf-8").splitlines()
    w = Writer()
    i, skipping = 0, False
    while i < len(lines):
        line = lines[i].rstrip()
        if line.startswith("## "):
            skipping = any(s in line for s in skip)
            if not skipping:
                w.para("")
                w.para(line[3:], size=13, bold=True, color=NAVY, prefix="▌ ")
            i += 1
            continue
        if skipping or line.startswith(">"):
            i += 1
            continue
        if line.startswith("|"):
            block = []
            while i < len(lines) and lines[i].startswith("|"):
                block.append(lines[i])
                i += 1
            w.table(parse_table(block))
            continue
        if line.startswith("# "):
            w.para(line[2:], size=18, bold=True)
        elif line.startswith("- "):
            w.para(line[2:], prefix="• ")
        elif re.match(r"^\d+\. ", line):
            w.para(line)
        elif line.strip():
            w.para(line)
        i += 1
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    w.doc.save_to_path(out_path)
    return out_path


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("plan")
    ap.add_argument("--out", default=str(ROOT / "output"))
    ap.add_argument("--name", default="알아두면 쓸모있는 AI_시즌2 개편 기획서")
    ap.add_argument("--skip", action="append", default=[], help="넣지 않을 중제목(일부 글자)")
    args = ap.parse_args()
    print(render(args.plan, Path(args.out) / f"{args.name}.hwp", args.skip))


if __name__ == "__main__":
    main()
