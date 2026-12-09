# Minimal UML (SVG) drawing helpers: sequence, use-case and component diagrams.
import pymupdf
from xml.sax.saxutils import escape

FONT = "Arial, Helvetica, sans-serif"
INK = "#111"
FILL = "#eaf1fb"
FILL2 = "#fff6e0"


class Svg:
    def __init__(self, w, h):
        self.w, self.h, self.o = w, h, []

    def add(self, s):
        self.o.append(s)

    def rect(self, x, y, w, h, fill="#fff", stroke=INK, sw=1.6, rx=0, dash=None):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d}/>')

    def line(self, x1, y1, x2, y2, sw=1.6, dash=None, stroke=INK):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{stroke}" stroke-width="{sw}"{d}/>')

    def poly(self, pts, sw=1.6, dash=None, fill="none", stroke=INK):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        p = " ".join(f"{x},{y}" for x, y in pts)
        self.add(f'<polyline points="{p}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d}/>')

    def ellipse(self, cx, cy, rx, ry, fill="#fff", sw=1.6):
        self.add(f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="{fill}" stroke="{INK}" stroke-width="{sw}"/>')

    def circle(self, cx, cy, r, fill="#fff", sw=1.6):
        self.add(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{fill}" stroke="{INK}" stroke-width="{sw}"/>')

    def text(self, x, y, s, size=18, anchor="middle", bold=False, italic=False, fill=INK, bg=False):
        if bg:
            w = len(s) * size * 0.54 + 8
            x0 = x - w / 2 if anchor == "middle" else (x - 4 if anchor == "start" else x - w + 4)
            self.add(f'<rect x="{x0:.1f}" y="{y - size * 0.95:.1f}" width="{w:.1f}" height="{size * 1.2:.1f}" fill="#fff"/>')
        st = (' font-weight="bold"' if bold else "") + (' font-style="italic"' if italic else "")
        self.add(f'<text x="{x}" y="{y}" font-family="{FONT}" font-size="{size}" text-anchor="{anchor}"{st} fill="{fill}">{escape(s)}</text>')

    def lines(self, x, y, lines, size=18, lh=None, anchor="middle", bold=False, italic=False):
        lh = lh or size * 1.25
        for i, l in enumerate(lines):
            self.text(x, y + i * lh, l, size, anchor, bold, italic)

    def arrow_head(self, x, y, ang_from, filled=True, size=11):
        """Arrow head at (x,y) pointing away from (ang_from)=(fx,fy)."""
        import math
        fx, fy = ang_from
        a = math.atan2(y - fy, x - fx)
        p1 = (x - size * math.cos(a - 0.4), y - size * math.sin(a - 0.4))
        p2 = (x - size * math.cos(a + 0.4), y - size * math.sin(a + 0.4))
        if filled:
            self.add(f'<polygon points="{x},{y} {p1[0]:.1f},{p1[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}" fill="{INK}" stroke="{INK}" stroke-width="1"/>')
        else:
            self.poly([p1, (x, y), p2], sw=1.6)

    def tri_head(self, x, y, ang_from, size=15):
        """Hollow triangle (generalization)."""
        import math
        fx, fy = ang_from
        a = math.atan2(y - fy, x - fx)
        p1 = (x - size * math.cos(a - 0.45), y - size * math.sin(a - 0.45))
        p2 = (x - size * math.cos(a + 0.45), y - size * math.sin(a + 0.45))
        self.add(f'<polygon points="{x},{y} {p1[0]:.1f},{p1[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}" fill="#fff" stroke="{INK}" stroke-width="1.6"/>')

    def actor(self, cx, cy, label_lines, size=18):
        """Stick figure with head centre at (cx, cy)."""
        self.circle(cx, cy, 11)
        self.line(cx, cy + 11, cx, cy + 46)
        self.line(cx - 20, cy + 24, cx + 20, cy + 24)
        self.line(cx, cy + 46, cx - 17, cy + 72)
        self.line(cx, cy + 46, cx + 17, cy + 72)
        self.lines(cx, cy + 94, label_lines, size)

    def save(self, base):
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" viewBox="0 0 {self.w} {self.h}">'
               f'<rect width="{self.w}" height="{self.h}" fill="#fff"/>' + "".join(self.o) + "</svg>")
        open(base + ".svg", "w", encoding="utf-8").write(svg)
        d = pymupdf.open(base + ".svg")
        d[0].get_pixmap(dpi=216).save(base + ".png")


# ---------------------------------------------------------------- sequence
class Seq:
    def __init__(self, width, parts, top=30, head_h=64, font=18, bottom=False):
        """parts: list of (id, [label lines], kind) kind in {'actor','box'}"""
        self.W, self.parts, self.font, self.bottom = width, parts, font, bottom
        n = len(parts)
        self.x = {p[0]: int(width * (i + 0.5) / n) for i, p in enumerate(parts)}
        self.top, self.head_h = top, head_h
        self.y = top + head_h + 40
        self.items = []          # drawing ops after layout
        self.act = {p[0]: [] for p in parts}   # list of [y0, y1]
        self.open = {p[0]: [] for p in parts}
        self.frames, self.stack = [], []

    # --- helpers
    def _xs(self, p):
        base = self.x[p]
        lv = len(self.open[p])
        return base, lv

    def _edge(self, p, toward_x, active):
        base = self.x[p]
        if not active:
            return base
        return base + (7 if toward_x > base else -7)

    def msg(self, a, b, text, kind="sync", act_to=False, deact_from=False, gap=None):
        lines = text.split("\n") if text else []
        fs = self.font
        need = len(lines) * (fs + 4)
        self.y += need + 3
        y = self.y
        if act_to:
            self.open[b].append(y)
        a_act = bool(self.open[a])
        b_act = bool(self.open[b])
        xa = self._edge(a, self.x[b], a_act)
        xb = self._edge(b, self.x[a], b_act)
        self.items.append(("msg", xa, xb, y, lines, kind))
        if deact_from and self.open[a]:
            y0 = self.open[a].pop()
            self.act[a].append((y0, y, len(self.open[a])))
        self.y += gap if gap is not None else 9

    def selfmsg(self, p, text, act=False):
        lines = text.split("\n")
        self.y += 14
        y = self.y
        x = self.x[p] + (7 if self.open[p] else 0)
        self.items.append(("self", x, y, lines))
        self.y += 30 + (len(lines) - 1) * (self.font + 3)

    def activate(self, p):
        self.open[p].append(self.y)

    def deactivate(self, p):
        if self.open[p]:
            y0 = self.open[p].pop()
            self.act[p].append((y0, self.y, len(self.open[p])))

    def note(self, p, text, w=250):
        lines = text.split("\n")
        self.y += 8
        h = len(lines) * (self.font + 3) + 14
        self.items.append(("note", self.x[p] - w - 14, self.y, w, h, lines))
        self.y += h + 6

    def gap(self, d):
        self.y += d

    def frag(self, kind, cond, parts=None):
        self.y += 6
        self.stack.append({"kind": kind, "y0": self.y, "parts": parts or [p[0] for p in self.parts],
                           "ops": [(self.y, cond)], "depth": len(self.stack)})
        self.y += 26

    def other(self, cond):
        self.y += 6
        self.stack[-1]["ops"].append((self.y, cond))
        self.y += 26

    def end(self):
        f = self.stack.pop()
        self.y += 6
        f["y1"] = self.y
        self.frames.append(f)
        self.y += 12

    def ref(self, text, lines=1):
        """UML interaction-use fragment ('ref') spanning all lifelines."""
        self.y += 10
        h = 20 + lines * (self.font + 8)
        self.items.append(("ref", self.y, self.y + h, text.split("\n")))
        self.y += h + 14

    # --- render
    def render(self, base, title_note=None):
        # close dangling activations
        for p in list(self.open):
            while self.open[p]:
                y0 = self.open[p].pop()
                self.act[p].append((y0, self.y, len(self.open[p])))
        H = int(self.y + 40 + (self.head_h + 20 if self.bottom else 0))
        s = Svg(self.W, H)
        fs = self.font
        # lifelines
        for pid, lab, kind in self.parts:
            x = self.x[pid]
            s.line(x, self.top + self.head_h, x, self.y + 20, 1.3, dash="7,5")
        # frames
        conds = []
        for f in sorted(self.frames, key=lambda f: f["depth"]):
            xs = list(self.x.values())
            inset = 16 * (len(self.stack) + f["depth"])
            x0, x1 = max(8, min(xs) - 62 + f["depth"] * 10), min(self.W - 8, max(xs) + 62 - f["depth"] * 10)
            s.rect(x0, f["y0"], x1 - x0, f["y1"] - f["y0"], fill="none", sw=1.6)
            tw = 22 + 11 * len(f["kind"])
            s.poly([(x0, f["y0"]), (x0 + tw, f["y0"]), (x0 + tw, f["y0"] + 17), (x0 + tw - 9, f["y0"] + 27), (x0, f["y0"] + 27), (x0, f["y0"])], fill="#fff")
            s.text(x0 + 8, f["y0"] + 19, f["kind"], fs - 2, "start", bold=True)
            for i, (oy, cond) in enumerate(f["ops"]):
                if i > 0:
                    s.line(x0, oy, x1, oy, 1.4, dash="8,5")
                conds.append((x0 + tw + 10, oy + 19, "[" + cond + "]"))
        # activation bars
        for p, bars in self.act.items():
            for y0, y1, lv in bars:
                x = self.x[p] - 7 + lv * 6
                s.rect(x, y0 - 4, 14, max(10, y1 - y0 + 8), fill="#fff", sw=1.4)
        for cx, cy, ct in conds:
            s.text(cx, cy, ct, fs - 1, 'start', italic=True, bg=True)
        # items
        for it in self.items:
            if it[0] == "msg":
                _, xa, xb, y, lines, kind = it
                dash = "8,5" if kind == "return" else None
                s.line(xa, y, xb, y, 1.7, dash=dash)
                s.arrow_head(xb, y, (xa, y), filled=(kind != "return"))
                mid = (xa + xb) / 2
                for i, l in enumerate(lines):
                    yy = y - 8 - (len(lines) - 1 - i) * (fs + 4)
                    s.text(mid, yy, l, fs, bg=True)
            elif it[0] == "self":
                _, x, y, lines = it
                s.poly([(x, y), (x + 46, y), (x + 46, y + 22), (x, y + 22)])
                s.arrow_head(x, y + 22, (x + 46, y + 22))
                for i, l in enumerate(lines):
                    s.text(x + 56, y + 12 + i * (fs + 3), l, fs, "start", bg=True)
            elif it[0] == "ref":
                _, y0, y1, lines = it
                xs = list(self.x.values())
                x0, x1 = max(8, min(xs) - 48), min(self.W - 8, max(xs) + 48)
                s.rect(x0, y0, x1 - x0, y1 - y0, fill="#fff", sw=1.7)
                tw = 22 + 14 * 3
                s.poly([(x0, y0), (x0 + tw, y0), (x0 + tw, y0 + 20), (x0 + tw - 10, y0 + 30), (x0, y0 + 30), (x0, y0)], fill="#fff")
                s.text(x0 + 8, y0 + 22, "ref", fs - 2, "start", bold=True)
                for i, l in enumerate(lines):
                    s.text((x0 + x1) / 2, y0 + 26 + i * (fs + 6) + (fs - 6), l, fs, bold=True)
            elif it[0] == "note":
                _, x, y, w, h, lines = it
                s.poly([(x, y), (x + w - 12, y), (x + w, y + 12), (x + w, y + h), (x, y + h), (x, y)], fill=FILL2, sw=1.3)
                for i, l in enumerate(lines):
                    s.text(x + 8, y + 19 + i * (fs + 3), l, fs - 1, "start")
        # headers (top and bottom)
        for yy in ((self.top, H - self.head_h - 20) if self.bottom else (self.top,)):
            for pid, lab, kind in self.parts:
                x = self.x[pid]
                if kind == "actor":
                    s.actor(x, yy + 4, lab, fs)
                else:
                    w = max(170, max(len(l) for l in lab) * fs * 0.6 + 28)
                    s.rect(x - w / 2, yy + 10, w, 60, fill=FILL, rx=6)
                    s.lines(x, yy + 38 - (len(lab) - 1) * 10, lab, fs, lh=fs + 3)
        s.h = H
        s.save(base)
        return base + ".png"
