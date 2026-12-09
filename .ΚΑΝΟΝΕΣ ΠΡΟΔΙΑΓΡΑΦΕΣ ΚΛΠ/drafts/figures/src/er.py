# -*- coding: utf-8 -*-
"""ER diagram of the UniLabs database (13 tables of models.py) - landscape, 1260 px wide."""
import math
import sys
sys.path.insert(0, ".")
from uml import Svg

W, H = 1260, 760
s = Svg(W, H)
ROW, HEAD = 23, 28
C_MAIN, C_JUNC, C_AUX = "#eaf1fb", "#fff6e0", "#eaf6e6"


def box_h(n):
    return HEAD + n * ROW + 6


def entity(x, y, w, name, attrs, color):
    h = box_h(len(attrs))
    s.rect(x, y, w, h, fill=color, sw=1.8, rx=3)
    s.rect(x, y, w, HEAD, fill="#cfdcf0" if color == C_MAIN else "#f0dcae" if color == C_JUNC else "#cfe8c8", sw=1.8, rx=3)
    s.text(x + w / 2, y + 20, name, 16, bold=True)
    for i, (typ, nm, key) in enumerate(attrs):
        yy = y + HEAD + 18 + i * ROW
        if i:
            s.line(x, yy - 17, x + w, yy - 17, 0.8, stroke="#b8b8b8")
        s.text(x + 8, yy, nm, 15, "start", bold=bool(key))
        te = x + w - (8 if not key else 52 if "," in key else 32)
        s.text(te, yy, typ, 12, "end", italic=True, fill="#555")
        s.text(x + w - 6, yy, key, 12, "end", bold=True)
    return dict(x=x, y=y, w=w, h=h)


def one(p, q):
    """'exactly one' bars at point p for a line running towards q."""
    a = math.atan2(q[1] - p[1], q[0] - p[0])
    for d in (9, 15):
        cx, cy = p[0] + d * math.cos(a), p[1] + d * math.sin(a)
        nx, ny = -math.sin(a), math.cos(a)
        s.line(cx - 7 * nx, cy - 7 * ny, cx + 7 * nx, cy + 7 * ny, 1.7)


def many(p, q):
    """crow's foot at point p for a line coming from q."""
    a = math.atan2(q[1] - p[1], q[0] - p[0])
    bx, by = p[0] + 15 * math.cos(a), p[1] + 15 * math.sin(a)
    nx, ny = -math.sin(a), math.cos(a)
    for k in (-8, 0, 8):
        s.line(bx + k * nx, by + k * ny, p[0], p[1], 1.7)


def rel(pts):
    """pts[0] = entity side (one), pts[-1] = junction side (many)."""
    s.poly(pts, sw=1.6)
    one(pts[0], pts[1])
    many(pts[-1], pts[-2])


# ------------------------------------------------------------------ geometry
SP, LC, RC, PRX = 530, 275, 800, 1040
ST_X, ST_W = 10, 230
J_W, M_W = 215, 230

I, T = "INTEGER", "TEXT"
CN = entity(SP, 10, M_W, "coursename", [(I, "course_id", "PK"), (T, "name", ""), (T, "description", ""), (T, "semester", "")], C_MAIN)
RCL = entity(SP + 8, 164, J_W + 7, "rel_course_lab", [(I, "course_id", "PK,FK"), (I, "lab_id", "PK,FK")], C_JUNC)
CL = entity(SP, 272, M_W, "course_lab", [(I, "lab_id", "PK"), (T, "name", ""), (T, "description", ""), (I, "maxusers", ""),
                                        (T, "reg_limit", ""), (I, "max_misses", "")], C_MAIN)
RLG = entity(SP + 8, 472, J_W + 7, "rel_lab_group", [(I, "lab_id", "PK,FK"), (I, "group_id", "PK,FK")], C_JUNC)
LG = entity(SP, 580, M_W, "lab_groups", [(I, "group_id", "PK"), (T, "daytime", ""), (I, "year", ""), (T, "finalize", "")], C_MAIN)

ST = entity(ST_X, 270, ST_W, "student", [(I, "am", "PK"), (T, "name", ""), (I, "semester", ""), (T, "pwd", ""), (T, "email", "")], C_MAIN)
ELIG = entity(LC, 100, J_W, "course_eligibility", [(I, "id", "PK"), (I, "course_id", "FK"), (I, "am", "FK")], C_AUX)
RLS = entity(LC, 222, J_W, "rel_lab_student", [(I, "id", "PK"), (I, "am", "FK"), (I, "lab_id", "FK"), (I, "misses", ""), (I, "grade", ""),
                                               (I, "reg_month", ""), (I, "reg_year", ""), (T, "status", "")], C_JUNC)
MIS = entity(LC, 460, J_W, "student_misses_pergroup", [(I, "am", "PK,FK"), (I, "group_id", "PK,FK"), (T, "misses", "")], C_AUX)
RGS = entity(LC, 578, J_W, "rel_group_student", [(I, "am", "PK,FK"), (I, "group_id", "PK,FK"), (T, "group_reg_daymonth", ""), (I, "group_reg_year", "")], C_JUNC)

CTP = entity(RC, 90, J_W, "coursetoprof", [(I, "course_id", "PK,FK"), (I, "prof_id", "PK,FK")], C_JUNC)
PR = entity(PRX, 230, 210, "professor", [(I, "prof_id", "PK"), (T, "name", ""), (T, "status", ""), (T, "office", ""), (T, "email", ""), (T, "tel", "")], C_MAIN)
RGP = entity(RC, 520, J_W, "rel_group_prof", [(I, "prof_id", "PK,FK"), (I, "group_id", "PK,FK")], C_JUNC)

mid = SP + M_W / 2
# ------------------------------------------------------------------ relationships (one -> many)
rel([(mid, CN["y"] + CN["h"]), (mid, RCL["y"])])
rel([(mid, CL["y"]), (mid, RCL["y"] + RCL["h"])])
rel([(mid, CL["y"] + CL["h"]), (mid, RLG["y"])])
rel([(mid, LG["y"]), (mid, RLG["y"] + RLG["h"])])

rel([(SP, 100), (LC + J_W, 150)])                       # coursename - course_eligibility
rel([(ST_X + ST_W / 2, ST["y"]), (LC, 170)])            # student - course_eligibility
rel([(ST_X + ST_W, 345), (LC, 345)])                    # student - rel_lab_student
rel([(SP, 340), (LC + J_W, 340)])                       # course_lab - rel_lab_student
rel([(ST_X + 150, ST["y"] + ST["h"]), (ST_X + 150, 510), (LC, 510)])   # student - student_misses_pergroup
rel([(SP, 600), (LC + J_W, 520)])                       # lab_groups - student_misses_pergroup
rel([(ST_X + 60, ST["y"] + ST["h"]), (ST_X + 60, 655), (LC, 655)])    # student - rel_group_student
rel([(SP, 660), (LC + J_W, 650)])                       # lab_groups - rel_group_student

rel([(SP + M_W, 75), (RC, 125)])                        # coursename - coursetoprof
rel([(PRX + 105, PR["y"]), (RC + J_W, 135)])            # professor - coursetoprof
rel([(PRX + 105, PR["y"] + PR["h"]), (PRX + 105, 560), (RC + J_W, 560)])   # professor - rel_group_prof
rel([(SP + M_W, 630), (RC, 565)])                       # lab_groups - rel_group_prof

# ------------------------------------------------------------------ legend
s.text(W - 10, 722, "PK: πρωτεύον κλειδί · FK: ξένο κλειδί (λογική συσχέτιση)", 15, "end")
s.text(W - 10, 746, "—||——<  σχέση «ένα προς πολλά» (πολλά = πίνακας συσχέτισης)", 15, "end")
s.save("out/er")
print("ok", W, H)
