# -*- coding: utf-8 -*-
"""UML component diagram of UniLabs (figure 3.1) - compact version, 900 px wide, large type."""
import sys
sys.path.insert(0, ".")
from uml import Svg, FILL, FILL2

W, H = 900, 880
s = Svg(W, H)
F = 17          # base font


def package(x, y, w, h, title):
    s.rect(x, y, w, h, fill="#fafafa", sw=1.5, dash="9,5")
    tw = len(title) * 11 + 24
    s.rect(x, y - 28, tw, 28, fill="#fafafa", sw=1.5)
    s.text(x + 10, y - 8, title, F, "start", bold=True)


def comp(x, y, w, h, title, sub=(), fill=FILL, stereo="«component»", tfs=19):
    s.rect(x, y, w, h, fill=fill, sw=1.8)
    ix, iy = x + w - 30, y + 8
    s.rect(ix, iy, 20, 13, fill="#fff", sw=1.2)
    s.rect(ix - 5, iy + 2, 10, 4, fill="#fff", sw=1.2)
    s.rect(ix - 5, iy + 8, 10, 4, fill="#fff", sw=1.2)
    s.text(x + 8, y + 19, stereo, 13, "start", italic=True)
    s.text(x + w / 2, y + 46, title, tfs, bold=True)
    for i, t in enumerate(sub):
        s.text(x + w / 2, y + 68 + i * 19, t, 15)


def dep(pts, label=None, lx=None, ly=None, anchor="middle"):
    s.poly(pts, sw=1.6, dash="8,5")
    s.arrow_head(pts[-1][0], pts[-1][1], pts[-2], filled=False)
    if label:
        s.text(lx, ly, label, 14, anchor, italic=True, bg=True)


def assembly(cx, y_ball, top_y, comp_top, label_lines, side="right"):
    s.line(cx, y_ball + 7, cx, comp_top, 1.7)
    s.circle(cx, y_ball, 7)
    s.add(f'<path d="M {cx-12} {y_ball} A 12 12 0 0 1 {cx+12} {y_ball}" fill="none" stroke="#111" stroke-width="1.7"/>')
    s.line(cx, y_ball - 12, cx, top_y, 1.7)
    anchor, dx = ("start", 18) if side == "right" else ("end", -18)
    for i, l in enumerate(label_lines):
        s.text(cx + dx, y_ball - 4 + i * 17, l, 15, anchor, bg=True)


# ------------------------------------------------------------ client and external system
comp(100, 20, 470, 82, "Web Browser (πελάτης)", ["HTML/CSS (Bootstrap 5) + JavaScript (fetch)"], fill="#fff")
comp(690, 20, 200, 82, "CAS SSO", ["sso.uoi.gr"], fill="#f3f3f3", stereo="«external system»")

# ------------------------------------------------------------ Web
package(15, 175, 640, 215, "Web")
comp(35, 235, 190, 110, "api.py", ["api_bp", "REST / JSON"])
comp(240, 235, 190, 110, "views.py", ["views_bp", "σελίδες HTML"])
comp(445, 235, 190, 110, "auth_routes.py", ["auth_bp", "ταυτοποίηση"], tfs=17)
assembly(130, 208, 102, 235, ["/api/*"])
assembly(335, 208, 102, 235, ["HTML"])
assembly(540, 208, 102, 235, ["/login,", "/cas_callback"])

# CAS interface (ball on CAS, socket on auth_routes)
s.line(790, 102, 790, 143, 1.7)
s.circle(790, 150, 7)
s.add('<path d="M 778 150 A 12 12 0 0 0 802 150" fill="none" stroke="#111" stroke-width="1.7"/>')
s.poly([(790, 162), (790, 290), (635, 290)], sw=1.7)
s.text(772, 146, "serviceValidate", 15, "end", bg=True)
s.text(712, 282, "HTTPS", 14, italic=True, bg=True)

# ------------------------------------------------------------ Logic
package(15, 450, 640, 205, "Λογική")
comp(35, 495, 250, 125, "auth.py", ["PermissionMatrix (RBAC)", "register_student_to_lab", "change_student_group, audit_log"])
comp(300, 495, 170, 125, "helpers.py", ["occupancy", "notifications", "create_or_get_student"])
comp(485, 495, 150, 125, "permission_matrix", [".json", "ρόλοι × ενέργειες"], fill=FILL2, stereo="«artifact»", tfs=15)

# ------------------------------------------------------------ Data
package(15, 700, 640, 150, "Δεδομένα")
comp(35, 745, 400, 85, "models.py", ["Flask-SQLAlchemy ORM · 13 μοντέλα"])
comp(470, 745, 165, 85, "labregister.sqlite", [], fill=FILL2, stereo="«database»", tfs=15)

# ------------------------------------------------------------ support column
comp(685, 330, 205, 100, "app.py", ["Flask app, Babel,", "error handlers"])
comp(685, 470, 205, 75, "translations/", [".po / .mo"], fill=FILL2, stereo="«artifact»", tfs=17)
comp(685, 585, 205, 75, "templates/, static/", ["Jinja2, CSS, JS"], fill=FILL2, stereo="«artifact»", tfs=16)

# ------------------------------------------------------------ dependencies
dep([(130, 390), (130, 495)], "«use»", 158, 438)           # Web -> auth.py
dep([(385, 390), (385, 495)])                               # Web -> helpers.py
dep([(300, 560), (285, 560)])                               # helpers -> auth
dep([(160, 620), (160, 640), (560, 640), (560, 620)], "«read»", 360, 633)
dep([(200, 655), (200, 745)], "«ORM»", 236, 676)           # Logic -> Data
dep([(15, 300), (5, 300), (5, 790), (35, 790)])             # Web -> models (direct ORM queries)
dep([(435, 790), (470, 790)], "SQL", 452, 778)
dep([(685, 375), (655, 375)])                               # app.py -> Web (register_blueprint)
dep([(787, 430), (787, 470)], "Babel", 830, 454)            # app.py -> translations
dep([(655, 385), (670, 385), (670, 622), (685, 622)])       # Web -> templates (render_template)

s.save("out/component2")
print("ok")
