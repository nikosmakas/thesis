import sys, math; sys.path.insert(0, ".")
from uml import Svg, FILL, FILL2

W = 900
FS = 18
RX, RY = 145, 29
C1, C2, RX2 = 360, 690, 100

groups = [
    ("guest", ["Επισκέπτης", "(Guest)"], [
        "Προβολή εργαστηρίων\nκαι τμημάτων", "Προβολή καταλόγου\nκαθηγητών", "Ταυτοποίηση μέσω\nCAS (σύνδεση)"]),
    ("student", ["Φοιτητής", "(Student)"], [
        "Εγγραφή σε τμήμα\nεργαστηρίου", "Αλλαγή τμήματος", "Απεγγραφή από\nεργαστήριο", "Προβολή εγγραφών,\nαπουσιών και βαθμών"]),
    ("professor", ["Καθηγητής", "(Professor)"], [
        "Διαχείριση απουσιών\nφοιτητών", "Καταχώρηση\nβαθμολογίας", "Προσθήκη / αφαίρεση\nφοιτητή σε τμήμα",
        "Εξαγωγή λίστας\nτμήματος (CSV)", "Επεξεργασία προφίλ και\nπεριγραφής εργαστηρίου"]),
    ("admin", ["Διαχειριστής", "(Admin)"], [
        "Διαχείριση μαθημάτων,\nεργαστηρίων και τμημάτων", "Ανάθεση καθηγητή\nσε τμήμα",
        "Διαχείριση λογαριασμών\nκαθηγητών", "Εισαγωγή λίστας\nδικαιούχων (CSV)"]),
]

y = 110
STEP, GGAP = 66, 34
ucs, act = {}, {}
for gid, lab, items in groups:
    ys = []
    for t in items:
        ys.append(y); y += STEP
    ucs[gid] = [(C1, yy, t) for yy, t in zip(ys, items)]
    act[gid] = (lab, (ys[0] + ys[-1]) / 2 - 60)
    y += GGAP
H = int(y - GGAP + 40)
s = Svg(W, H)

# system boundary
BX0, BX1, BY0 = 150, 800, 40
s.rect(BX0, BY0, BX1 - BX0, H - BY0 - 20, fill="#fff", sw=2)
s.text(BX0 + 14, BY0 + 28, "UniLabs", 20, "start", bold=True)

def edge(cx, cy, rx, ry, tx, ty):
    dx, dy = tx - cx, ty - cy
    k = math.sqrt((dx / rx) ** 2 + (dy / ry) ** 2)
    return cx + dx / k, cy + dy / k

def uc(cx, cy, t, rx=RX, fill="#fff"):
    s.ellipse(cx, cy, rx, RY, fill=fill, sw=1.6)
    ls = t.split("\n")
    s.lines(cx, cy + 5 - (len(ls) - 1) * 10, ls, FS, lh=FS + 3)

for g in ucs.values():
    for cx, cy, t in g:
        uc(cx, cy, t)

# included use cases (column 2)
inc = {
    "elig": (C2, ucs["student"][0][1], "Έλεγχος δικαιώματος\nεγγραφής"),
    "cap": (C2, ucs["student"][1][1], "Έλεγχος\nχωρητικότητας"),
    "own": (C2, (ucs["professor"][0][1] + ucs["professor"][1][1]) / 2, "Έλεγχος ιδιοκτησίας\nτμήματος"),
}
for cx, cy, t in inc.values():
    uc(cx, cy, t, RX2, FILL)

def dep(a, b, label, rxa=RX, rxb=RX2):
    (ax, ay, _), (bx, by, _) = a, b
    p0 = edge(ax, ay, rxa, RY, bx, by)
    p1 = edge(bx, by, rxb, RY, ax, ay)
    s.line(*p0, *p1, 1.5, dash="8,5")
    s.arrow_head(p1[0], p1[1], p0, filled=False)
    mx, my = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
    s.text(mx, my - 6, label, FS - 2, italic=True, bg=True)

st, pr = ucs["student"], ucs["professor"]
dep(st[0], inc["elig"], "«include»")
dep(st[0], inc["cap"], "«include»")
dep(st[1], inc["cap"], "«include»")
dep(pr[0], inc["own"], "«include»")
dep(pr[1], inc["own"], "«include»")

# actors
AX = 62
pos = {}
for gid, (lab, cy) in act.items():
    s.actor(AX, cy, lab)
    pos[gid] = cy
# CAS secondary actor
cas_y = ucs["guest"][2][1] - 60
s.actor(855, cas_y, ["CAS SSO", "(sso.uoi.gr)"])

# associations
for gid, g in ucs.items():
    cy = pos[gid]
    for cx, yy, t in g:
        p1 = edge(cx, yy, RX, RY, AX, cy + 24)
        s.line(AX + 20, cy + 24, p1[0], p1[1], 1.5)
p1 = edge(C1, ucs["guest"][2][1], RX, RY, 855, cas_y + 24)
s.line(835, cas_y + 24, *p1, 1.5)

# generalizations (actor inheritance): Student -> Guest, Professor -> Guest, Admin -> Professor
gy = pos["guest"]
s.line(AX, pos["student"] - 11, AX, gy + 130, 1.6)
s.tri_head(AX, gy + 130, (AX, pos["student"] - 11))
s.poly([(AX - 22, pos["professor"] + 24), (22, pos["professor"] + 24), (22, gy + 24), (AX - 22, gy + 24)])
s.tri_head(AX - 22, gy + 24, (22, gy + 24))
s.line(AX, pos["admin"] - 11, AX, pos["professor"] + 130, 1.6)
s.tri_head(AX, pos["professor"] + 130, (AX, pos["admin"] - 11))

s.save("out/usecase")
print(W, H)
