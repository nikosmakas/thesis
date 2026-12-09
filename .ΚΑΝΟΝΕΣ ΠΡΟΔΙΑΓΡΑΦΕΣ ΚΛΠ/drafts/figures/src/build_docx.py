# -*- coding: utf-8 -*-
"""Build 'Unilabs fix 3.docx' from 'Unilabs fix 1.docx' (professor's feedback)."""
import copy, glob, os, re, sys
import docx
from docx.shared import Cm, Pt
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph

sys.stdout.reconfigure(encoding="utf-8")
ROOT = r"C:\Users\nmakarounis\Desktop\UniLab\thesis"
DRAFTS = glob.glob(ROOT + r"\.*ΚΛΠ\drafts")[0]
SRC = os.path.join(DRAFTS, "Unilabs fix 1.docx")
DST = os.path.join(DRAFTS, "Unilabs fix 3.docx")
FIG = os.path.join(DRAFTS, "figures")
CODE_DIR = os.path.join(ROOT, "unilabs", "app")

NS = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main",
      "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
      "wp": "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing",
      "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
      "pic": "http://schemas.openxmlformats.org/drawingml/2006/picture"}

d = docx.Document(SRC)
body = d.element.body


# ------------------------------------------------------------------ helpers
def W(tag):
    return qn("w:" + tag)


def all_pars():
    return d.paragraphs


def find(prefix, style=None):
    hits = [p for p in all_pars() if p.text.strip().startswith(prefix)
            and (style is None or p.style.name == style)]
    assert hits, f"paragraph not found: {prefix!r} ({style})"
    return hits[0]


def mk_run(text, bold=False, italic=False, font=None, sz=None):
    r = OxmlElement("w:r")
    rpr = OxmlElement("w:rPr")
    if font:
        rf = OxmlElement("w:rFonts")
        for a in ("ascii", "hAnsi", "cs", "eastAsia"):
            rf.set(qn("w:" + a), font)
        rpr.append(rf)
    if bold:
        rpr.append(OxmlElement("w:b"))
        rpr.append(OxmlElement("w:bCs"))
    if italic:
        rpr.append(OxmlElement("w:i"))
        rpr.append(OxmlElement("w:iCs"))
    if sz:
        for t in ("sz", "szCs"):
            e = OxmlElement("w:" + t)
            e.set(qn("w:val"), str(sz))
            rpr.append(e)
    if len(rpr):
        r.append(rpr)
    t = OxmlElement("w:t")
    t.set(qn("xml:space"), "preserve")
    t.text = text
    r.append(t)
    return r


def mk_par(parts, style=None):
    """parts: str or list of (text, bold, italic)."""
    p = OxmlElement("w:p")
    if style:
        ppr = OxmlElement("w:pPr")
        ps = OxmlElement("w:pStyle")
        ps.set(qn("w:val"), style)
        ppr.append(ps)
        p.append(ppr)
    if isinstance(parts, str):
        parts = [(parts, False, False)]
    for t, b, i in parts:
        p.append(mk_run(t, b, i))
    return p


def set_text(p, text):
    el = p._p
    for ch in list(el):
        if ch.tag in (W("r"), W("proofErr"), W("hyperlink")):
            el.remove(ch)
    el.append(mk_run(text))


def last_t(el):
    ts = el.findall(".//" + W("t"))
    return ts[-1]


def cite_sdt(p, source_prefix):
    """Append an existing Word CITATION content control (deep-copied) before the paragraph's final period."""
    src = find(source_prefix)._p.find(W("sdt"))
    assert src is not None, "no citation control in " + source_prefix
    t = last_t(p._p)
    s = t.text
    m = re.search(r"([.\s]*)$", s)
    tail = m.group(1)
    t.text = s[: m.start()] + " "
    p._p.append(copy.deepcopy(src))
    p._p.append(mk_run(tail.strip() or "."))


def set_text_around_sdt(p, before, after):
    """Rewrite a paragraph but keep its existing citation control between `before` and `after`."""
    el = p._p
    sdt = el.find(W("sdt"))
    assert sdt is not None
    el.remove(sdt)
    for ch in list(el):
        if ch.tag in (W("r"), W("proofErr"), W("hyperlink")):
            el.remove(ch)
    el.append(mk_run(before + " "))
    el.append(sdt)
    el.append(mk_run(after))


class Cursor:
    def __init__(self, el):
        self.el = el

    def add(self, new):
        self.el.addnext(new)
        self.el = new
        return new


def clone_heading(like_p, text, numbered=True):
    p = copy.deepcopy(like_p._p)
    for ch in list(p):
        if ch.tag != W("pPr"):
            p.remove(ch)
    p.append(mk_run(text))
    return p


# ---- code blocks ----------------------------------------------------------
CODE_PARS = set()
SRC_TEXT = {}


def src_norm(fn):
    if fn not in SRC_TEXT:
        with open(os.path.join(CODE_DIR, fn), encoding="utf-8") as f:
            SRC_TEXT[fn] = " ".join(f.read().split())
    return SRC_TEXT[fn]


def code_block(lines, verify_file=None, size=16):
    els = []
    for i, ln in enumerate(lines):
        verbatim = not (ln.lstrip().startswith("...") or ln.startswith("~") or ln.startswith("#"))
        raw = ln[1:] if ln.startswith("~") else ln
        if verify_file and verbatim and raw.strip():
            assert " ".join(raw.split()) in src_norm(verify_file), f"snippet line not in {verify_file}: {raw!r}"
        assert len(raw) <= 91, f"too long ({len(raw)}): {raw}"
        p = OxmlElement("w:p")
        ppr = OxmlElement("w:pPr")
        for tag, attrs in (("keepLines", {}),):
            e = OxmlElement("w:" + tag); ppr.append(e)
        sp = OxmlElement("w:spacing")
        sp.set(qn("w:before"), "0"); sp.set(qn("w:after"), "0")
        sp.set(qn("w:line"), "240"); sp.set(qn("w:lineRule"), "auto")
        shd = OxmlElement("w:shd")
        shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), "F2F2F2")
        ppr.append(shd)
        ppr.append(sp)
        ind = OxmlElement("w:ind")
        ind.set(qn("w:left"), "0"); ind.set(qn("w:right"), "0"); ind.set(qn("w:firstLine"), "0")
        ppr.append(ind)
        jc = OxmlElement("w:jc"); jc.set(qn("w:val"), "left"); ppr.append(jc)
        p.append(ppr)
        p.append(mk_run(raw if raw else " ", font="Courier New", sz=size))
        CODE_PARS.add(id(p))
        els.append(p)
    # keep a listing on one page (all but the last line chain to the next)
    for e in els[:-1]:
        kn = OxmlElement("w:keepNext")
        e.find(W("pPr")).insert(0, kn)
    # spacing after the block
    last = els[-1].find(W("pPr")).find(W("spacing"))
    last.set(qn("w:after"), "240")
    return els


# ---- tables ---------------------------------------------------------------
def mk_table(headers, rows, widths_cm, sz=20):
    tbl = OxmlElement("w:tbl")
    tpr = OxmlElement("w:tblPr")
    tw = OxmlElement("w:tblW"); tw.set(qn("w:w"), str(int(sum(widths_cm) * 567))); tw.set(qn("w:type"), "dxa"); tpr.append(tw)
    jc = OxmlElement("w:jc"); jc.set(qn("w:val"), "center"); tpr.append(jc)
    bd = OxmlElement("w:tblBorders")
    for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement("w:" + side)
        e.set(qn("w:val"), "single"); e.set(qn("w:sz"), "4"); e.set(qn("w:space"), "0"); e.set(qn("w:color"), "000000")
        bd.append(e)
    tpr.append(bd)
    lay = OxmlElement("w:tblLayout"); lay.set(qn("w:type"), "fixed"); tpr.append(lay)
    mar = OxmlElement("w:tblCellMar")
    for side in ("left", "right"):
        e = OxmlElement("w:" + side); e.set(qn("w:w"), "85"); e.set(qn("w:type"), "dxa"); mar.append(e)
    tpr.append(mar)
    tbl.append(tpr)
    grid = OxmlElement("w:tblGrid")
    for w_ in widths_cm:
        g = OxmlElement("w:gridCol"); g.set(qn("w:w"), str(int(w_ * 567))); grid.append(g)
    tbl.append(grid)

    def row(cells, header=False):
        tr = OxmlElement("w:tr")
        trpr = OxmlElement("w:trPr")
        trpr.append(OxmlElement("w:cantSplit"))
        if header:
            trpr.append(OxmlElement("w:tblHeader"))
        tr.append(trpr)
        for txt, w_ in zip(cells, widths_cm):
            tc = OxmlElement("w:tc")
            tcpr = OxmlElement("w:tcPr")
            tcw = OxmlElement("w:tcW"); tcw.set(qn("w:w"), str(int(w_ * 567))); tcw.set(qn("w:type"), "dxa"); tcpr.append(tcw)
            if header:
                shd = OxmlElement("w:shd"); shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), "D9E2F3"); tcpr.append(shd)
            tc.append(tcpr)
            for line in txt.split("\n"):
                p = OxmlElement("w:p")
                ppr = OxmlElement("w:pPr")
                sp = OxmlElement("w:spacing")
                sp.set(qn("w:before"), "40"); sp.set(qn("w:after"), "40"); sp.set(qn("w:line"), "240"); sp.set(qn("w:lineRule"), "auto")
                ppr.append(sp)
                j = OxmlElement("w:jc"); j.set(qn("w:val"), "left"); ppr.append(j)
                p.append(ppr)
                p.append(mk_run(line, bold=header, sz=sz))
                tc.append(p)
            tr.append(tc)
        return tr

    tbl.append(row(headers, True))
    for r_ in rows:
        tbl.append(row(r_))
    return tbl


# ---- images / captions ----------------------------------------------------
_img_par_tpl = None
_cap_tpl = None
_docpr_id = [5000]


def mk_img(path, width_cm):
    p = copy.deepcopy(_img_par_tpl)
    rId, image = d.part.get_or_add_image(path)
    for blip in p.xpath(".//a:blip"):
        blip.set(qn("r:embed"), rId)
    cx = int(Cm(width_cm))
    cy = int(cx * image.px_height / image.px_width)
    for e in p.xpath(".//wp:extent"):
        e.set("cx", str(cx)); e.set("cy", str(cy))
    for e in p.xpath(".//a:ext[@cx]"):
        e.set("cx", str(cx)); e.set("cy", str(cy))
    _docpr_id[0] += 1
    for e in p.xpath(".//wp:docPr"):
        e.set("id", str(_docpr_id[0]))
        e.set("name", os.path.basename(path))
        e.set("descr", os.path.basename(path))
    return p


def swap_image(img_par_el, path, width_cm):
    """Replace the picture inside an existing image paragraph."""
    rId, image = d.part.get_or_add_image(path)
    for blip in img_par_el.xpath(".//a:blip"):
        blip.set(qn("r:embed"), rId)
    cx = int(Cm(width_cm))
    cy = int(cx * image.px_height / image.px_width)
    for e in img_par_el.xpath(".//wp:extent"):
        e.set("cx", str(cx)); e.set("cy", str(cy))
    for e in img_par_el.xpath(".//a:ext[@cx]"):
        e.set("cx", str(cx)); e.set("cy", str(cy))


def mk_caption(text, chapter="3", number="1"):
    p = copy.deepcopy(_cap_tpl)
    for ch in list(p):
        if ch.tag in (W("bookmarkStart"), W("bookmarkEnd"), W("proofErr")):
            p.remove(ch)
    runs = p.findall(W("r"))
    # index of the last run holding a fldChar 'end'
    last_end = max(i for i, r in enumerate(runs)
                   if r.find(W("fldChar")) is not None and r.find(W("fldChar")).get(qn("w:fldCharType")) == "end")
    tail = runs[last_end + 1:]
    tail[0].find(W("t")).text = " " + text
    tail[0].find(W("t")).set(qn("xml:space"), "preserve")
    for r in tail[1:]:
        p.remove(r)
    # cached numbers
    nums = [r.find(W("t")) for r in runs[: last_end + 1] if r.find(W("t")) is not None and r.find(W("t")).text and r.find(W("t")).text.strip().isdigit()]
    if len(nums) >= 2:
        nums[0].text, nums[1].text = chapter, number
    return p


def retext_caption(p, text):
    runs = p.findall(W("r"))
    last_end = max(i for i, r in enumerate(runs)
                   if r.find(W("fldChar")) is not None and r.find(W("fldChar")).get(qn("w:fldCharType")) == "end")
    tail = runs[last_end + 1:]
    tail[0].find(W("t")).text = " " + text
    tail[0].find(W("t")).set(qn("xml:space"), "preserve")
    for r in tail[1:]:
        p.remove(r)
    for ch in p.findall(W("proofErr")):
        p.remove(ch)


# =========================================================================
# Template paragraphs (taken before any change)
# =========================================================================
er_caption = [p for p in all_pars() if p.style.name == "Caption" and p.text.startswith("Εικόνα 3.1")][0]
_cap_tpl = copy.deepcopy(er_caption._p)
_img_par_tpl = copy.deepcopy(er_caption._p.getprevious())
item_tpl = find("Flask-SQLAlchemy (Διαχείριση Δεδομένων)")
h2_tpl = find("QA (Quality Assurance)", "Heading 2")
h3_tpl = find("Διεπαφή Χρήστη (Frontend)", "Heading 3")
tbl_cap_tpl = find("Πίνακας 2.1")

# =========================================================================
# CHAPTER 1 – structure paragraph
# =========================================================================
set_text(find("Στο Κεφάλαιο 3 παρουσιάζεται"),
         "Στο Κεφάλαιο 3 παρουσιάζεται η ανάλυση και ο σχεδιασμός του συστήματος, περιλαμβάνοντας τη συνολική "
         "αρχιτεκτονική (διάγραμμα συστατικών), τον μηχανισμό εξουσιοδότησης (RBAC), τη βάση δεδομένων και τα "
         "διαγράμματα UML (περιπτώσεων χρήσης και ακολουθίας).")
set_text(find("Στο Κεφάλαιο 4 περιγράφεται"),
         "Στο Κεφάλαιο 4 περιγράφεται η υλοποίηση: η δομή του πηγαίου κώδικα, η τεχνική υλοποίηση τριών βασικών "
         "λειτουργιών (εγγραφή φοιτητή, ταυτοποίηση μέσω CAS, διαχείριση απουσιών), η διεπαφή χρήστη για κάθε ρόλο, "
         "οι οδηγίες εγκατάστασης και η αξιολόγηση της ορθότητας του συστήματος.")

# =========================================================================
# CHAPTER 2
# =========================================================================
js_par = find("JavaScript & AJAX")
cur = Cursor(js_par._p)
_lib = mk_par([("Λοιπές βιβλιοθήκες: ", True, False),
                ("Το Flask-Login χρησιμοποιείται μόνο για την κλάση UserMixin του μοντέλου Student· η διατήρηση της "
                 "ταυτότητας του χρήστη γίνεται μέσω του session του Flask. Η βιβλιοθήκη python-dotenv φορτώνει τις "
                 "μεταβλητές περιβάλλοντος (SECRET_KEY, AUTH_MODE), η βιβλιοθήκη requests πραγματοποιεί την HTTPS κλήση "
                 "επικύρωσης προς το CAS και το πακέτο xml.etree.ElementTree της Python αναλύει την XML απάντησή του.",
                 False, False)], style="Normal")
_old_ppr = _lib.find(W("pPr"))
if _old_ppr is not None:
    _lib.remove(_old_ppr)
_lib.insert(0, copy.deepcopy(item_tpl._p.find(W("pPr"))))
cur.add(_lib)
cur.add(mk_par([("Συνεργασία των στοιχείων: ", True, False),
                ("Ένα αίτημα του χρήστη ακολουθεί πάντα την ίδια διαδρομή. Η JavaScript του προγράμματος περιήγησης "
                 "καλεί με fetch ένα endpoint του Flask· ο decorator RBAC ελέγχει το δικαίωμα στο permission_matrix.json· "
                 "η λογική της εφαρμογής ζητά δεδομένα μέσω των μοντέλων του Flask-SQLAlchemy, τα οποία μεταφράζονται "
                 "σε εντολές SQL προς τη SQLite· το αποτέλεσμα επιστρέφει ως JSON ή ως σελίδα Jinja2 και η γλώσσα της "
                 "διεπαφής επιλέγεται από το Flask-Babel με βάση το session του χρήστη.", False, False)], style="Normal"))

# SQLite section (rewrite to be accurate)
sql2 = find("Ωστόσο, η SQLite έχει")
set_text_around_sdt(sql2,
         "Ωστόσο, η SQLite έχει έναν γνωστό περιορισμό: επιτρέπει μόνο έναν εγγραφέα (writer) τη φορά και κλειδώνει "
         "ολόκληρο το αρχείο της βάσης (database-level lock) κατά τη διάρκεια μιας εγγραφής",
         ". Τα ταυτόχρονα αιτήματα εγγραφής δεν αποτυγχάνουν αμέσως, αλλά περιμένουν σε σειρά (ο οδηγός sqlite3 της Python "
         "περιμένει εξ ορισμού έως 5 δευτερόλεπτα για το κλείδωμα).")
cur = Cursor(sql2._p)
cur.add(mk_par("Οι απαιτήσεις φόρτου του UniLabs είναι μικρές αλλά χαρακτηριστικές: πρόκειται για ένα σύστημα ενός "
               "Πανεπιστημιακού Τμήματος, με συγκέντρωση αιτημάτων σε σύντομα χρονικά παράθυρα (π.χ. στην έναρξη των "
               "εγγραφών κάθε εξαμήνου), όπου πολλοί φοιτητές διεκδικούν τις ίδιες θέσεις. Κάθε εγγραφή αποτελείται από "
               "ελάχιστες και σύντομες εγγραφές στη βάση (μία γραμμή στον πίνακα rel_group_student και μία στον "
               "rel_lab_student), ενώ η πλειονότητα των αιτημάτων είναι αναγνώσεις (λίστες μαθημάτων, τμημάτων και "
               "πληρότητας). Για αυτό το μέγεθος εφαρμογής, ο περιορισμός ενός εγγραφέα είναι αποδεκτός."))
cur.add(mk_par("Η σειριοποίηση των εγγραφών, ωστόσο, από μόνη της δεν εξασφαλίζει την ορθότητα. Αν η εφαρμογή διαβάσει "
               "πρώτα το πλήθος των εγγεγραμμένων και στη συνέχεια εκτελέσει την εισαγωγή σε ξεχωριστό βήμα, δύο αιτήματα "
               "μπορούν να διαβάσουν την ίδια τιμή (π.χ. «2 από 3 θέσεις») και να εισαχθούν και τα δύο, υπερβαίνοντας τη "
               "χωρητικότητα (συνθήκη συναγωνισμού τύπου check-then-act). Στο UniLabs ο έλεγχος και η κράτηση της θέσης "
               "γίνονται σε μία μόνο εντολή SQL (INSERT … SELECT … WHERE COUNT(*) < χωρητικότητα), η οποία εκτελείται "
               "ατομικά κάτω από το κλείδωμα εγγραφής της SQLite· αν δεν υπάρχει πλέον θέση, δεν εισάγεται καμία γραμμή και "
               "η συναλλαγή ακυρώνεται (rollback). Επιπλέον, το σύνθετο πρωτεύον κλειδί (am, group_id) του πίνακα "
               "εγγραφών αποκλείει τη διπλή εγγραφή του ίδιου φοιτητή στο ίδιο τμήμα. Η υλοποίηση περιγράφεται στην "
               "ενότητα 4.2.1 και ελέγχεται πειραματικά στην ενότητα 4.5."))
cur.add(mk_par("Οι υπόλοιποι περιορισμοί της SQLite είναι γνωστοί και αποδεκτοί για το προβλεπόμενο μέγεθος: ένα μόνο "
               "αρχείο βάσης σε έναν εξυπηρετητή, χωρίς οριζόντια κλιμάκωση και με απόδοση εγγραφών που περιορίζεται από "
               "τον ένα εγγραφέα. Επειδή η πρόσβαση στα δεδομένα γίνεται μέσω του ORM (Flask-SQLAlchemy), η μετάβαση σε "
               "εξυπηρετητή βάσης δεδομένων όπως η PostgreSQL ή η MySQL απαιτεί κυρίως αλλαγή του URI σύνδεσης "
               "(SQLALCHEMY_DATABASE_URI) και ελάχιστες προσαρμογές στις εντολές SQL· αυτή θα ήταν η προτεινόμενη "
               "εξέλιξη αν το σύστημα επεκταθεί σε πολλά Τμήματα ή σε περισσότερους του ενός εξυπηρετητές εφαρμογής. "
               "Σε αυτή την περίπτωση, ως εναλλακτική του ατομικού INSERT … SELECT θα μπορούσε να χρησιμοποιηθεί "
               "κλείδωμα γραμμής (SELECT … FOR UPDATE)."))

# =========================================================================
# CHAPTER 3
# =========================================================================
set_text(find("Η μετάβαση από τη θεωρία"),
         "Η μετάβαση από τη θεωρία στην πράξη της υλοποίησης απαιτεί ενδελεχή ανάλυση των απαιτήσεων. Στο κεφάλαιο αυτό "
         "περιγράφεται ο σχεδιασμός της «ραχοκοκαλιάς» του συστήματος. Παρουσιάζεται η συνολική αρχιτεκτονική με ένα "
         "διάγραμμα συστατικών (UML Component Diagram) που αντιστοιχεί στην πραγματική οργάνωση του πηγαίου κώδικα, το "
         "μοντέλο αδειοδότησης χρηστών (RBAC), η δομή και οι συσχετίσεις της βάσης δεδομένων, οι περιπτώσεις χρήσης και "
         "οι ροές των δεδομένων μέσω διαγραμμάτων ακολουθίας, καθώς και οι στρατηγικές ελέγχου και διασφάλισης "
         "ποιότητας που ακολουθήθηκαν κατά τον κύκλο ανάπτυξης του λογισμικού.")

# cross-reference renumbering (old 3.3 -> 3.4, 3.2 -> 3.3, 3.1 -> 3.2) done on the three paragraphs that cite them
er_p = find("Επειδή οι σχέσεις μεταξύ")
set_text(er_p, er_p.text.replace("Εικόνα 3.1", "Εικόνα 3.2") +
         " Το διάγραμμα περιλαμβάνει και τους δύο βοηθητικούς πίνακες: τον course_eligibility, που αποθηκεύει τη λίστα "
         "δικαιούχων ανά μάθημα (εισαγωγή CSV από τη Γραμματεία), και τον student_misses_pergroup, που αποθηκεύει τις "
         "ημερομηνίες απουσιών ανά τμήμα. Οι συσχετίσεις είναι λογικές: στα μοντέλα SQLAlchemy τα πεδία αναφοράς δεν "
         "δηλώνονται ως FOREIGN KEY και οι αντίστοιχοι έλεγχοι γίνονται από τον κώδικα της εφαρμογής.")

# the ER diagram is wide: place it on its own landscape page (new redrawn diagram with the 13 tables of models.py)
er_caption_p = [p for p in all_pars() if p.style.name == "Caption" and p.text.startswith("Εικόνα 3.1")][0]
er_img_par = er_caption_p._p.getprevious()
swap_image(er_img_par, os.path.join(FIG, "er.png"), 24.0)
retext_caption(er_caption_p._p, "Διάγραμμα Οντοτήτων-Συσχετίσεων (ER Diagram) της βάσης δεδομένων (13 πίνακες).")
_last_sect_par = [p for p in body.iter(W("p")) if p.find(W("pPr")) is not None and p.find(W("pPr")).find(W("sectPr")) is not None][-1]
_S3 = _last_sect_par.find(W("pPr")).find(W("sectPr"))


def _sect_par(sect_el):
    p_ = OxmlElement("w:p")
    ppr_ = OxmlElement("w:pPr")
    ppr_.append(sect_el)
    p_.append(ppr_)
    return p_


_sect_port = copy.deepcopy(_S3)                      # portrait part before the figure keeps the page numbering start
_sect_land = copy.deepcopy(_S3)
for _e in _sect_land.findall(W("pgNumType")):
    _sect_land.remove(_e)
_pg = _sect_land.find(W("pgSz"))
_pg.set(W("w"), "16838"); _pg.set(W("h"), "11906"); _pg.set(W("orient"), "landscape")
for _e in _S3.findall(W("pgNumType")):               # the part after the figure continues the numbering
    _S3.remove(_e)
er_img_par.addprevious(_sect_par(_sect_port))
er_caption_p._p.addnext(_sect_par(_sect_land))

roles_h = find("Αρχιτεκτονική και ρόλοι χρηστών", "Heading 2")
roles_p = find("Η αρχιτεκτονική του συστήματος UniLabs")
set_text(roles_p, roles_p.text.replace("Η αρχιτεκτονική του συστήματος UniLabs βασίζεται",
                                        "Η εξουσιοδότηση στο σύστημα UniLabs βασίζεται"))
set_text(roles_h, "Ρόλοι Χρηστών και Έλεγχος Πρόσβασης (RBAC)")

# ---- new section: overall architecture (inserted before the roles heading)
arch_h = clone_heading(roles_h, "Συνολική Αρχιτεκτονική του Συστήματος")
cur = Cursor(roles_h._p.getprevious())
cur.add(arch_h)
cur.add(mk_par("Το UniLabs οργανώνεται σε τρία λογικά επίπεδα, τα οποία αντιστοιχούν ένα προς ένα στα αρχεία του πηγαίου "
               "κώδικα (βλ. Εικόνα 3.1). Το επίπεδο Web (api.py, views.py, auth_routes.py) δέχεται τα αιτήματα HTTP του "
               "πελάτη και τα δρομολογεί μέσω των Flask Blueprints. Το επίπεδο Λογικής και Ασφάλειας (auth.py, "
               "helpers.py και το αρχείο permission_matrix.json) περιέχει τους ελέγχους δικαιωμάτων (RBAC), τους κανόνες "
               "εγγραφής και τα βοηθητικά τμήματα της εφαρμογής. Το επίπεδο Δεδομένων (models.py) αντιστοιχίζει τους "
               "πίνακες της βάσης SQLite σε κλάσεις Python μέσω του Flask-SQLAlchemy. Η οργάνωση ακολουθεί το πρότυπο MVC: "
               "ως Μοντέλο λειτουργεί το models.py, ως Όψη τα πρότυπα Jinja2 μαζί με τον κώδικα JavaScript του "
               "προγράμματος περιήγησης και ως Ελεγκτής οι διαδρομές (routes) των τριών blueprints."))
cur.add(mk_par("Οι διεπαφές του διαγράμματος παριστάνονται με τη σημειογραφία ball-and-socket της UML. Ο πελάτης (πρόγραμμα "
               "περιήγησης) χρησιμοποιεί τρεις παρεχόμενες διεπαφές HTTP: τη διεπαφή REST/JSON του api_bp (/api/*), τις "
               "σελίδες HTML του views_bp και τις διαδρομές ταυτοποίησης του auth_bp (/login, /cas_callback, /logout). "
               "Το συστατικό auth_routes.py απαιτεί, με τη σειρά του, τη διεπαφή serviceValidate του εξωτερικού "
               "συστήματος CAS, την οποία καλεί μέσω HTTPS και λαμβάνει απάντηση σε μορφή XML."))
cur.add(mk_par("Οι εξαρτήσεις (διακεκομμένα βέλη) παριστάνονται σε επίπεδο υποσυστημάτων (Web → Λογική → Δεδομένα), "
               "αντιστοιχούν στις πραγματικές εντολές import του κώδικα και αναλύονται ανά αρχείο στον Πίνακα 3.1. Και τα "
               "τρία blueprints χρησιμοποιούν το auth.py (decorators require_permission και require_role, audit_log, "
               "get_academic_year) και το helpers.py, ενώ τα ερωτήματα προς τη βάση εκτελούνται απευθείας μέσω των "
               "μοντέλων (βέλος στην αριστερή πλευρά του διαγράμματος). Το helpers.py εξαρτάται από το auth.py, ενώ το "
               "auth.py δεν εξαρτάται από κανένα blueprint· έτσι η λογική εγγραφής και εξουσιοδότησης μπορεί να ελεγχθεί "
               "ανεξάρτητα από το επίπεδο Web, όπως γίνεται στο τεστ ταυτοχρονισμού της ενότητας 4.5. Το auth.py διαβάζει "
               "το permission_matrix.json σε κάθε έλεγχο δικαιώματος, οπότε οι κανόνες RBAC τροποποιούνται χωρίς αλλαγή "
               "κώδικα. Στη δεξιά στήλη του διαγράμματος, το app.py δημιουργεί την εφαρμογή Flask, ενεργοποιεί το "
               "Flask-Babel (φάκελος translations/), ορίζει τους χειριστές σφαλμάτων (401, 403, 404) και καταχωρεί "
               "(register_blueprint) τα τρία blueprints, ενώ οι σελίδες αποδίδονται από τα πρότυπα Jinja2 "
               "(render_template) του φακέλου templates/."))
cur.add(mk_img(os.path.join(FIG, "component.png"), 15.4))
cur.add(mk_caption("Διάγραμμα Συστατικών (UML Component Diagram) του UniLabs, σύμφωνα με την οργάνωση του πηγαίου κώδικα.",
                   "3", "1"))
c = mk_par("Πίνακας 3.1: Εξαρτήσεις μεταξύ των αρχείων του πηγαίου κώδικα")
cur.add(c)
cur.add(mk_table(
    ["Αρχείο", "Εισάγει από", "Σκοπός της εξάρτησης"],
    [["app.py", "models, auth, routes.*, flask_babel", "Αρχικοποίηση βάσης (init_app, create_all), ακαδημαϊκό έτος για τα "
      "templates, καταχώρηση των blueprints, Babel"],
     ["routes/auth_routes.py", "models, auth, helpers, requests", "Αναζήτηση Student/Professor, audit_log, "
      "create_or_get_student, κλήση serviceValidate"],
     ["routes/views.py", "models, auth, helpers", "Ερωτήματα για τις σελίδες, decorators, get_group_occupancy"],
     ["routes/api.py", "models, auth, helpers", "REST λειτουργίες: εγγραφές, βαθμοί, απουσίες, CRUD, CSV"],
     ["helpers.py", "models, auth", "Πληρότητα τμημάτων, ειδοποιήσεις απουσιών, δημιουργία φοιτητή"],
     ["auth.py", "models, permission_matrix.json", "PermissionMatrix, κανόνες εγγραφής, audit log"],
     ["models.py", "flask_sqlalchemy, flask_login", "Μοντέλα ORM· UserMixin για την κλάση Student"]],
    [3.6, 4.4, 7.4]))
CAP_TABLE_31 = c

# ---- use case paragraph + image + captions
uml_p1 = find("Η αρχιτεκτονική του συστήματος και οι αλληλεπιδράσεις")
cite_sdt(uml_p1, "Σε μια σύγχρονη διαδικτυακή εφαρμογή")
uc_p = find("Στο παρακάτω Διάγραμμα Περιπτώσεων Χρήσης")
set_text(uc_p,
         "Στο Διάγραμμα Περιπτώσεων Χρήσης (Use Case Diagram) της Εικόνας 3.3 τα όρια του συστήματος παριστάνονται με το "
         "ορθογώνιο «UniLabs», οι δρώντες (actors) με μορφές stick-figure και οι περιπτώσεις χρήσης με ελλείψεις. Ο "
         "Επισκέπτης (Guest) είναι ο γενικός δρων· ο Φοιτητής και ο Καθηγητής τον εξειδικεύουν (βέλος γενίκευσης με κενή "
         "κεφαλή) και κληρονομούν τη δυνατότητα προβολής των δημόσιων σελίδων και τη σύνδεση μέσω CAS, ενώ ο Διαχειριστής "
         "εξειδικεύει τον Καθηγητή, καθώς διαθέτει όλα τα δικαιώματά του. Το ιδρυματικό σύστημα CAS εμφανίζεται ως "
         "δευτερεύων δρων (secondary actor) εκτός των ορίων του συστήματος. Οι περιπτώσεις χρήσης «Έλεγχος δικαιώματος "
         "εγγραφής», «Έλεγχος χωρητικότητας» και «Έλεγχος ιδιοκτησίας τμήματος» συμπεριλαμβάνονται (σχέση "
         "«include») στις λειτουργίες που τις απαιτούν· για τον Διαχειριστή ο έλεγχος ιδιοκτησίας παρακάμπτεται. Ο "
         "Διαχειριστής φέρει την ευθύνη των δομικών στοιχείων (δημιουργία μαθημάτων, τμημάτων, εισαγωγή λιστών φοιτητών "
         "και εγγραφή καθηγητών). Ο Καθηγητής εστιάζει στην ακαδημαϊκή διαχείριση (καταχώρηση βαθμολογιών, απουσιών και "
         "ενημέρωση των στοιχείων επικοινωνίας του). Τέλος, ο Φοιτητής αλληλεπιδρά με το σύστημα κυρίως για την εγγραφή "
         "του στα διαθέσιμα εργαστήρια και την παρακολούθηση της ακαδημαϊκής του κατάστασης.")
uc_img_par = [p for p in all_pars() if p.style.name == "Caption" and p.text.startswith("Εικόνα 3.2")][0]._p.getprevious()
swap_image(uc_img_par, os.path.join(FIG, "usecase.png"), 15.0)

cas1 = find("Πέραν των γενικών περιπτώσεων")
set_text(cas1,
         "Πέραν των γενικών περιπτώσεων χρήσης, ιδιαίτερο ενδιαφέρον παρουσιάζει η ροή ταυτοποίησης μέσω του ιδρυματικού "
         "συστήματος CAS (Central Authentication Service), η οποία ενσωματώνει αυστηρούς ελέγχους ασφαλείας. Η ροή "
         "αναλύεται σε δύο Διαγράμματα Ακολουθίας (Sequence Diagrams): η Εικόνα 3.4 δείχνει την κύρια ροή "
         "(ανακατεύθυνση στο CAS και επικύρωση του εισιτηρίου) και η Εικόνα 3.5, στην οποία παραπέμπει το τμήμα «ref» "
         "της πρώτης, την αντιστοίχιση του ρόλου και τη δημιουργία του session. Χρησιμοποιείται η σημειογραφία της UML: "
         "συγχρονικά μηνύματα με συμπαγή κεφαλή, μηνύματα επιστροφής με διακεκομμένη γραμμή, μπάρες ενεργοποίησης και "
         "συνδυασμένα τμήματα (alt, opt) για τις εναλλακτικές ροές.")
cas2 = find("Όπως διακρίνεται στο διάγραμμα")
set_text(cas2,
         "Μετά την ανακατεύθυνση στο CAS και την επιστροφή με ένα εισιτήριο (ticket), το UniLabs το επικυρώνει καλώντας το "
         "serviceValidate και αναλύει την XML απάντηση (schGrAcPersonID, displayName, eduPersonAffiliation, mail). Αν η "
         "επικύρωση αποτύχει, επιστρέφεται σφάλμα 401. Για affiliation «student», ο Αριθμός Μητρώου προκύπτει από τους "
         "τελευταίους πέντε χαρακτήρες του schGrAcPersonID και ο φοιτητής δημιουργείται αυτόματα κατά την πρώτη σύνδεση "
         "(create_or_get_student). Αντίθετα, το σύστημα δεν δημιουργεί αυτόματα προφίλ (auto-provisioning) για το "
         "διδακτικό προσωπικό: για affiliation professor, faculty ή tutor αναζητείται ο καθηγητής με βάση το email και, "
         "αν δεν έχει καταχωρηθεί από τον Διαχειριστή, η πρόσβαση απορρίπτεται με σφάλμα «403 Forbidden», αποτρέποντας "
         "την αυθαίρετη απόκτηση διδακτικών προνομίων. Για affiliation tutor ενημερώνεται επιπλέον η βαθμίδα σε "
         "«Εργαστηριακός Συνεργάτης», ενώ οποιοδήποτε άλλο affiliation απορρίπτεται (403). Σε επιτυχία αποθηκεύονται στο "
         "session το αναγνωριστικό, ο ρόλος και το όνομα του χρήστη και αυτός ανακατευθύνεται στην Αρχική Οθόνη "
         "(βλ. Εικόνες 3.4 και 3.5).")
cas_img_par = [p for p in all_pars() if p.style.name == "Caption" and p.text.startswith("Εικόνα 3.3")][0]._p.getprevious()
swap_image(cas_img_par, os.path.join(FIG, "seq_cas1.png"), 15.4)
cas_caption = [p for p in all_pars() if p.style.name == "Caption" and p.text.startswith("Εικόνα 3.3")][0]
retext_caption(cas_caption._p, "Διάγραμμα Ακολουθίας (Sequence Diagram) της ταυτοποίησης μέσω CAS: κύρια ροή.")

cur = Cursor(cas_caption._p)
cur.add(mk_img(os.path.join(FIG, "seq_cas2.png"), 15.4))
cur.add(mk_caption("Διάγραμμα Ακολουθίας της αντιστοίχισης ρόλου και της δημιουργίας του session (αναφορά «ref» της "
                   "Εικόνας 3.4).", "3", "5"))
cur.add(mk_par("Η σημαντικότερη λειτουργία του συστήματος, η εγγραφή φοιτητή σε εργαστηριακό τμήμα, απεικονίζεται σε δύο "
               "Διαγράμματα Ακολουθίας: η Εικόνα 3.6 δείχνει την επεξεργασία του αιτήματος και η Εικόνα 3.7 τη συνάρτηση "
               "register_student_to_lab και τη συναλλαγή στη βάση δεδομένων. Η σειρά των ελέγχων έχει σχεδιαστεί ώστε οι "
               "γενικοί έλεγχοι να προηγούνται. Αρχικά, ο decorator @require_permission('registrations', 'create') "
               "ελέγχει στο permission_matrix.json ότι ο ρόλος της συνεδρίας είναι φοιτητής (διαφορετικά επιστρέφεται "
               "403). Στη συνέχεια, το _check_eligibility ελέγχει το δικαίωμα εγγραφής: αν ο Διαχειριστής έχει ανεβάσει "
               "λίστα δικαιούχων για το αντίστοιχο θεωρητικό μάθημα, ο Αριθμός Μητρώου πρέπει να περιλαμβάνεται σε αυτή, "
               "αλλιώς επιστρέφεται 403 (αν δεν υπάρχει λίστα, η εγγραφή επιτρέπεται σε όλους). Ακολουθεί η κλήση της "
               "register_student_to_lab, η οποία αναλύεται στην Εικόνα 3.7."))
cur.add(mk_img(os.path.join(FIG, "seq_reg1.png"), 15.4))
cur.add(mk_caption("Διάγραμμα Ακολουθίας της εγγραφής φοιτητή: επεξεργασία του αιτήματος και έλεγχος δικαιώματος "
                   "εγγραφής.", "3", "6"))
cur.add(mk_par("Η register_student_to_lab εκτελεί πρώτα πρώιμους ελέγχους: ότι δεν έχει παρέλθει η ημερομηνία λήξης των "
               "εγγραφών (reg_limit), ότι το τμήμα δεν είναι ήδη γεμάτο και ότι ο φοιτητής δεν είναι ήδη εγγεγραμμένος στο "
               "ίδιο ή σε άλλο τμήμα του εργαστηρίου (στη δεύτερη περίπτωση χρησιμοποιείται η αλλαγή τμήματος). Οι έλεγχοι "
               "αυτοί δίνουν γρήγορα κατανοητά μηνύματα στον χρήστη, αλλά δεν είναι δεσμευτικοί, γιατί η κατάσταση της "
               "βάσης μπορεί να αλλάξει μέχρι την εισαγωγή. Ο οριστικός έλεγχος χωρητικότητας και η καταχώρηση της "
               "εγγραφής γίνονται ως μία ατομική πράξη στη βάση δεδομένων. Μια εντολή INSERT … SELECT εισάγει τη γραμμή "
               "της εγγραφής μόνο αν το πλήθος των ήδη εγγεγραμμένων του τμήματος είναι μικρότερο από τη χωρητικότητα "
               "(maxusers) του εργαστηρίου. Επειδή η SQLite επιτρέπει έναν εγγραφέα τη φορά, δύο ταυτόχρονα αιτήματα για "
               "την τελευταία θέση σειριοποιούνται: το πρώτο εισάγεται (rowcount = 1) και το δεύτερο βλέπει πλέον γεμάτο "
               "τμήμα (rowcount = 0). Στη δεύτερη περίπτωση γίνεται ROLLBACK και επιστρέφεται το σφάλμα group_full."))
cur.add(mk_img(os.path.join(FIG, "seq_reg2.png"), 15.4))
cur.add(mk_caption("Διάγραμμα Ακολουθίας της εγγραφής φοιτητή: πρώιμοι έλεγχοι, ατομική κράτηση θέσης και συναλλαγή στη "
                   "βάση δεδομένων.", "3", "7"))
cur.add(mk_par("Σε επιτυχία, ενημερώνεται ή δημιουργείται η εγγραφή του φοιτητή στον πίνακα rel_lab_student με κατάσταση "
               "«Σε Εξέλιξη», εκτελείται COMMIT και καταγράφεται το συμβάν στο audit log. Έτσι τα διαγράμματα καλύπτουν "
               "τους τρεις ζητούμενους ελέγχους: δικαίωμα εγγραφής, χωρητικότητα και ατομικότητα της συναλλαγής στη βάση "
               "δεδομένων."))

# =========================================================================
# CHAPTER 4
# =========================================================================
set_text(find("Έχοντας καθορίσει την αρχιτεκτονική"),
         "Έχοντας καθορίσει την αρχιτεκτονική και τον σχεδιασμό της βάσης δεδομένων, το παρόν κεφάλαιο εστιάζει στην "
         "πρακτική υλοποίηση. Παρουσιάζονται πρώτα η δομή του πηγαίου κώδικα και οι ευθύνες των βασικών modules "
         "(ενότητα 4.1) και στη συνέχεια η υλοποίηση τριών βασικών λειτουργιών με αντιπροσωπευτικά αποσπάσματα κώδικα "
         "(ενότητα 4.2). Ακολουθεί η λεπτομερής παρουσίαση του γραφικού περιβάλλοντος (screenshots), μέσα από την οποία "
         "αναλύεται ο τρόπος με τον οποίο αλληλεπιδρούν οι διαφορετικοί ρόλοι (Επισκέπτης, Φοιτητής, Καθηγητής, "
         "Διαχειριστής) με την πλατφόρμα (ενότητα 4.3), οι οδηγίες εγκατάστασης και εκτέλεσης (ενότητα 4.4) και η "
         "αξιολόγηση της ορθότητας του συστήματος (ενότητα 4.5).")

shots_h = find("Screenshots από το UniLabs", "Heading 2")
anchor = Cursor(shots_h._p.getprevious())

# ---- 4.1
anchor.add(clone_heading(shots_h, "Δομή του Πηγαίου Κώδικα"))
anchor.add(mk_par("Ο πηγαίος κώδικας του UniLabs είναι οργανωμένος στον φάκελο unilabs με τη δομή που φαίνεται στο "
                  "Απόσπασμα 4.1. Τα αρχεία του φακέλου app αντιστοιχούν στα συστατικά της Εικόνας 3.1."))
anchor.add(mk_par("Απόσπασμα 4.1: Δομή του φακέλου του έργου", style="Caption"))
tree = ["unilabs/",
        "├── app/",
        "│   ├── app.py              # δημιουργία εφαρμογής, Babel, error handlers",
        "│   ├── auth.py             # RBAC, κανόνες εγγραφής, audit log",
        "│   ├── helpers.py          # πληρότητα τμημάτων, ειδοποιήσεις",
        "│   ├── models.py           # μοντέλα SQLAlchemy (13 πίνακες)",
        "│   ├── routes/",
        "│   │   ├── api.py          # REST API (JSON)",
        "│   │   ├── views.py        # σελίδες HTML",
        "│   │   └── auth_routes.py  # login, CAS callback, logout",
        "│   ├── templates/          # πρότυπα Jinja2, permission_matrix.json",
        "│   ├── static/             # CSS, JavaScript",
        "│   ├── translations/       # μεταφράσεις Flask-Babel (.po, .mo)",
        "│   └── data/               # αρχείο βάσης SQLite",
        "├── tests/                  # αυτοματοποιημένα τεστ",
        "├── seed.py                 # δοκιμαστικά δεδομένα",
        "├── compile_translations.py # μεταγλώττιση .po → .mo",
        "└── requirements.txt        # εξαρτήσεις Python"]
for el in code_block(tree):
    anchor.add(el)
anchor.add(mk_par("Οι ευθύνες των βασικών modules συνοψίζονται στον Πίνακα 4.1. Η λογική εγγραφής και εξουσιοδότησης έχει "
                  "απομονωθεί στο auth.py, ώστε να μην εξαρτάται από το επίπεδο Web, ενώ η λογική των βαθμών, των "
                  "απουσιών και της διαχείρισης βρίσκεται απευθείας στα endpoints του api.py."))
anchor.add(mk_par("Πίνακας 4.1: Ευθύνες των βασικών modules", style="Caption"))
anchor.add(mk_table(
    ["Module", "Ευθύνη", "Βασικά στοιχεία"],
    [["app.py", "Σύνθεση της εφαρμογής", "Δημιουργία Flask app, ρύθμιση SQLALCHEMY_DATABASE_URI και AUTH_MODE, επιλογή "
      "γλώσσας (Babel), error handlers, register_blueprint"],
     ["models.py", "Μοντέλο δεδομένων", "13 κλάσεις db.Model· η κλάση Student κληρονομεί το UserMixin"],
     ["auth.py", "Εξουσιοδότηση και κανόνες", "PermissionMatrix, require_permission, require_role, audit_log, mask_pii, "
      "validate_registration_period, check_group_capacity, register_student_to_lab, change_student_group"],
     ["helpers.py", "Βοηθητικές συναρτήσεις", "get_group_occupancy, get_student_notifications, create_or_get_student"],
     ["routes/auth_routes.py", "Ταυτοποίηση", "login, cas_callback (CAS και Dev Mode), logout"],
     ["routes/views.py", "Σελίδες HTML", "dashboard, registration, my-enrollments, labs, groups, professors, κ.ά."],
     ["routes/api.py", "REST API", "Δεδομένα για τα cascading dropdowns, εγγραφή, αλλαγή τμήματος, απεγγραφή, βαθμοί, "
      "απουσίες, CRUD διαχειριστή, εισαγωγή και εξαγωγή CSV"],
     ["templates/, static/", "Παρουσίαση", "Πρότυπα Jinja2 με Bootstrap 5, κλήσεις fetch (AJAX), table-sort.js"],
     ["translations/", "Πολυγλωσσία", "Καταλόγοι μηνυμάτων .po και μεταγλωττισμένα .mo (Flask-Babel)"]],
    [3.4, 3.8, 8.2]))

# ---- 4.2
anchor.add(clone_heading(shots_h, "Υλοποίηση Βασικών Λειτουργιών"))
anchor.add(mk_par("Στη συνέχεια παρουσιάζονται τρεις αντιπροσωπευτικές λειτουργίες, οι οποίες καλύπτουν τα τρία επίπεδα "
                  "της αρχιτεκτονικής: την εγγραφή φοιτητή (λογική και δεδομένα), την ταυτοποίηση μέσω CAS (εξωτερική "
                  "ενοποίηση) και τη διαχείριση απουσιών (εξουσιοδότηση βάσει ιδιοκτησίας). Τα αποσπάσματα κώδικα είναι "
                  "αυτούσια τμήματα του πηγαίου κώδικα· με «...» σημειώνονται οι παραλείψεις."))
anchor.add(clone_heading(h3_tpl, "Εγγραφή Φοιτητή σε Εργαστηριακό Τμήμα"))
anchor.add(mk_par("Η εγγραφή ξεκινά από τη φόρμα /registration, η οποία καλεί με fetch το endpoint POST /api/register-lab "
                  "(Απόσπασμα 4.2). Το endpoint προστατεύεται από τον decorator require_permission, ελέγχει το δικαίωμα "
                  "εγγραφής με τη συνάρτηση _check_eligibility και αναθέτει τη λογική στη register_student_to_lab του "
                  "auth.py, ακολουθώντας τη ροή των Εικόνων 3.6 και 3.7."))
anchor.add(mk_par("Απόσπασμα 4.2: Το endpoint εγγραφής (api.py)", style="Caption"))
for el in code_block([
        "@api_bp.route('/api/register-lab', methods=['POST'])",
        "@require_permission('registrations', 'create')",
        "def api_register_lab():",
        "    data = request.get_json()",
        "    lab_id = data.get('lab_id')",
        "    group_id = data.get('group_id')",
        "    ...",
        "    student_am = session.get('schGrAcPersonID')",
        "    ...",
        "    eligible, elig_msg = _check_eligibility(student_am, lab_id)",
        "    if not eligible:",
        "        return jsonify({'success': False, 'message': elig_msg}), 403",
        "",
        "    success, message, details = register_student_to_lab(student_am, lab_id, group_id)",
        "    status_code = 200 if success else 400",
        "~    return jsonify({'success': success, 'message': message,",
        "~                    'details': details}), status_code"], "routes/api.py"):
    anchor.add(el)
anchor.add(mk_par("Η κρίσιμη ασφάλεια έναντι ταυτόχρονων αιτημάτων βρίσκεται στη συνάρτηση _reserve_group_seat "
                  "(Απόσπασμα 4.3). Αντί να μετρήσει πρώτα τους εγγεγραμμένους και να εισάγει μετά, η συνάρτηση εκτελεί μία "
                  "εντολή INSERT … SELECT με τον έλεγχο χωρητικότητας ως συνθήκη WHERE. Η SQLite κλειδώνει τη βάση για "
                  "εγγραφή από την αρχή μιας εντολής που γράφει, οπότε ο έλεγχος και η εισαγωγή δεν μπορούν να "
                  "διασπαστούν από άλλο αίτημα. Το rowcount δείχνει αν η θέση δεσμεύτηκε (1) ή αν το τμήμα είχε γεμίσει "
                  "(0)· στη δεύτερη περίπτωση η register_student_to_lab ακυρώνει τη συναλλαγή και επιστρέφει το σφάλμα "
                  "group_full. Η συνάρτηση change_student_group εφαρμόζει την ίδια τεχνική με ένα UPDATE που εκτελείται "
                  "μόνο αν το νέο τμήμα έχει ακόμη θέση."))
anchor.add(mk_par("Απόσπασμα 4.3: Ατομική κράτηση θέσης (auth.py)", style="Caption"))
for el in code_block([
        "def _reserve_group_seat(student_am, group_id, lab_id):",
        "    lab = CourseLab.query.get(lab_id)",
        "    ...",
        "    result = db.session.execute(",
        "        text(\"\"\"",
        "~            INSERT INTO rel_group_student",
        "~                (am, group_id, group_reg_daymonth, group_reg_year)",
        "            SELECT :am, :gid, :dm, :yr",
        "~             WHERE (SELECT COUNT(*) FROM rel_group_student",
        "~                     WHERE group_id = :gid) < :max_users",
        "        \"\"\"),",
        "        {",
        "            'am': int(student_am), 'gid': group_id,",
        "            ...",
        "            'max_users': lab.maxusers,",
        "        }",
        "    )",
        "    return result.rowcount == 1",
        "",
        "# στη register_student_to_lab:",
        "        if not _reserve_group_seat(student_am, group_id, lab_id):",
        "            db.session.rollback()",
        "            return False, \"Το τμήμα δεν έχει ανοιχτές θέσεις\", {",
        "            ..."], "auth.py"):
    anchor.add(el)

anchor.add(clone_heading(h3_tpl, "Ταυτοποίηση μέσω CAS"))
anchor.add(mk_par("Η ταυτοποίηση υλοποιείται στη διαδρομή /cas_callback του auth_routes.py (Απόσπασμα 4.4), σύμφωνα με τις "
                  "Εικόνες 3.4 και 3.5. Στο περιβάλλον παραγωγής ο χρήστης ανακατευθύνεται στο CAS και επιστρέφει με ένα "
                  "εισιτήριο (ticket), το οποίο το UniLabs επικυρώνει με HTTPS κλήση στο serviceValidate. Η XML απάντηση "
                  "αναλύεται με το xml.etree.ElementTree, χρησιμοποιώντας το namespace του CAS. Ο ρόλος προκύπτει από "
                  "την ιδιότητα eduPersonAffiliation: οι φοιτητές δημιουργούνται αυτόματα, με Αριθμό Μητρώου τους "
                  "τελευταίους πέντε χαρακτήρες του schGrAcPersonID, ενώ οι καθηγητές και οι εργαστηριακοί συνεργάτες "
                  "πρέπει να υπάρχουν ήδη στη βάση, με αναζήτηση βάσει email. Για τη δοκιμή χωρίς πρόσβαση στο CAS, η ίδια "
                  "διαδρομή σε κατάσταση AUTH_MODE=dev δέχεται ένα όνομα από τη λίστα δοκιμαστικών χρηστών (FAKE_USERS) "
                  "και δημιουργεί το ίδιο session με την παραγωγική ροή."))
anchor.add(mk_par("Απόσπασμα 4.4: Επικύρωση εισιτηρίου και αντιστοίχιση ρόλου (auth_routes.py)", style="Caption"))
for el in code_block([
        "    ticket = request.args.get('ticket')",
        "    ...",
        "    params = {'service': SERVICE_URL, 'ticket': ticket}",
        "    response = http_requests.get(CAS_VALIDATE_URL, params=params, verify=True)",
        "    if response.status_code != 200 or 'authenticationSuccess' not in response.text:",
        "        return \"CAS authentication failed\", 401",
        "",
        "    root = ET.fromstring(response.text)",
        "    ns = {'cas': 'http://www.yale.edu/tp/cas'}",
        "    ...",
        "    schGrAcPersonID = schGrAcPersonID.text[-5:] if schGrAcPersonID is not None else None",
        "    ...",
        "    if 'student' in affiliation.lower():",
        "        student, created = create_or_get_student(schGrAcPersonID, displayName, email)",
        "        ...",
        "        session['role'] = 'student'",
        "~    elif ('professor' in affiliation.lower() or 'faculty' in affiliation.lower()",
        "~          or 'tutor' in affiliation.lower()):",
        "        prof = Professor.query.filter_by(email=email).first()",
        "        if not prof:",
        "~            return (\"Professor not registered in system. \"",
        "~                    \"Please contact the administrator.\"), 403",
        "        ...",
        "        session['schGrAcPersonID'] = str(prof.prof_id)",
        "        session['role'] = 'professor'",
        "    else:",
        "        return \"Unknown user affiliation\", 403"], "routes/auth_routes.py"):
    anchor.add(el)

anchor.add(clone_heading(h3_tpl, "Διαχείριση Απουσιών"))
anchor.add(mk_par("Οι απουσίες καταχωρούνται από τον καθηγητή του τμήματος (βλ. Εικόνα 4.7). Το endpoint POST "
                  "/api/professor/group/<id>/student/<am>/absence (Απόσπασμα 4.5) εφαρμόζει δύο επίπεδα ελέγχου: τον "
                  "decorator require_permission, που επιτρέπει την ενέργεια μόνο σε καθηγητές και διαχειριστές, και τη "
                  "συνάρτηση _check_group_ownership (Απόσπασμα 4.6), που για έναν καθηγητή ελέγχει στον πίνακα "
                  "rel_group_prof ότι ο ίδιος είναι υπεύθυνος του τμήματος. Ο διαχειριστής παρακάμπτει τον έλεγχο "
                  "ιδιοκτησίας. Στη συνέχεια επαληθεύεται ότι ο φοιτητής ανήκει στο τμήμα, ότι η ημερομηνία δεν έχει ήδη "
                  "καταχωρηθεί και η νέα ημερομηνία προστίθεται στη λίστα, ενώ το συμβάν καταγράφεται στο audit log."))
anchor.add(mk_par("Οι ημερομηνίες απουσιών αποθηκεύονται ως κείμενο, διαχωρισμένες με κόμμα, στο πεδίο misses του πίνακα "
                  "student_misses_pergroup, δομή που κληρονομήθηκε από το παλαιό σύστημα. Η λύση είναι απλή και επιτρέπει "
                  "την άμεση εμφάνιση των ημερομηνιών στον φοιτητή. Η ανάγνωση και επανεγγραφή της λίστας δεν είναι "
                  "ατομική, αλλά ο κίνδυνος ταυτόχρονων τροποποιήσεων είναι ουσιαστικά μηδενικός, αφού τις απουσίες ενός "
                  "τμήματος επεξεργάζεται μόνο ο υπεύθυνος καθηγητής. Ο υπολογισμός των ειδοποιήσεων προς τον φοιτητή "
                  "(helpers.py) βασίζεται στο πλήθος των ημερομηνιών: εμφανίζεται προειδοποίηση όταν οι απουσίες φτάσουν "
                  "το όριο max_misses του εργαστηρίου μείον ένα και κρίσιμη ειδοποίηση όταν φτάσουν το όριο."))
anchor.add(mk_par("Απόσπασμα 4.5: Καταχώρηση απουσίας (api.py)", style="Caption"))
for el in code_block([
        "~@api_bp.route(",
        "~    '/api/professor/group/<int:group_id>/student/<int:am>/absence',",
        "~    methods=['POST'])",
        "@require_permission('absences', 'edit_group_absences')",
        "def api_add_absence(group_id, am):",
        "    err = _check_group_ownership(group_id)",
        "    if err:",
        "        return err",
        "    ...",
        "    if not RelGroupStudent.query.filter_by(am=am, group_id=group_id).first():",
        "        return jsonify({'success': False, 'message': 'Student not in this group'}), 404",
        "",
        "    try:",
        "        rec = StudentMissesPerGroup.query.filter_by(am=am, group_id=group_id).first()",
        "        if rec and rec.misses:",
        "            existing = [d.strip() for d in rec.misses.split(',') if d.strip()]",
        "            if date_str in existing:",
        "~                return jsonify({'success': False, 'message':",
        "~                    'Absence already recorded for this date'}), 400",
        "            existing.append(date_str)",
        "            rec.misses = ', '.join(existing)",
        "        ...",
        "        db.session.commit()",
        "        audit_log('absence_added',",
        "                  new_value=f\"Student {am} group {group_id}: {date_str}\",",
        "                  reason='Professor recorded absence')"], "routes/api.py"):
    anchor.add(el)
anchor.add(mk_par("Απόσπασμα 4.6: Έλεγχος ιδιοκτησίας τμήματος (api.py)", style="Caption"))
for el in code_block([
        "def _check_group_ownership(group_id):",
        "    if session.get('role') not in ['professor', 'admin']:",
        "        return jsonify({'success': False, 'message': 'Professors only'}), 403",
        "    if session.get('role') == 'professor':",
        "        if not RelGroupProf.query.filter_by(",
        "            prof_id=session.get('schGrAcPersonID'), group_id=group_id",
        "        ).first():",
        "            return jsonify({'success': False, 'message': 'Access denied'}), 403",
        "    return None"], "routes/api.py"):
    anchor.add(el)

# ---- 4.5 evaluation (after the installation section)
last_ch4 = find("Η χρήση αυτών των λογαριασμών")
cur = Cursor(last_ch4._p)
cur.add(clone_heading(shots_h, "Αξιολόγηση και Έλεγχος Ορθότητας"))
cur.add(mk_par("Η ορθότητα του συστήματος ελέγχθηκε σε τέσσερα επίπεδα. Πρώτον, με χειροκίνητο έλεγχο σε κατάσταση Dev Mode, "
               "με τη λίστα ελέγχου του αποθετηρίου (docs/TESTING_CHECKLIST.md) και με δοκιμαστικούς λογαριασμούς για "
               "κάθε ρόλο, όπως περιγράφεται στην ενότητα 3.5. Δεύτερον, με το αυτοματοποιημένο τεστ "
               "tests/test_dev_auth.py, το οποίο συνδέει τους δοκιμαστικούς χρήστες της Dev Mode και ελέγχει ότι "
               "αποθηκεύεται ο σωστός ρόλος στο session. Τρίτον, με το τεστ ταυτοχρονισμού "
               "tests/test_enrollment_concurrency.py, που ελέγχει το πιο ευαίσθητο σημείο του συστήματος: τη μη "
               "υπέρβαση της χωρητικότητας ενός τμήματος. Τέταρτον, με τη σουίτα tests/test_rbac_absences.py, που "
               "ελέγχει τον έλεγχο πρόσβασης (RBAC), τη διαχείριση απουσιών και τους κανόνες εγγραφής."))
cur.add(mk_par("Στο τεστ ταυτοχρονισμού N νήματα, τα οποία απελευθερώνονται ταυτόχρονα με barrier, προσπαθούν να εγγραφούν "
               "σε τμήμα με χωρητικότητα 3 θέσεων. Η βάση είναι ένα προσωρινό αρχείο SQLite και όχι η πραγματική βάση. "
               "Η ορθή συμπεριφορά είναι να πετύχουν ακριβώς 3 εγγραφές και οι υπόλοιπες να απορριφθούν με σφάλμα "
               "group_full. Το τεστ εκτελέστηκε αρχικά πάνω στην πρώτη υλοποίηση, όπου ο έλεγχος χωρητικότητας "
               "(COUNT) και η εισαγωγή ήταν ξεχωριστά βήματα, και αποκάλυψε υπερκράτηση θέσεων: και τα 12 νήματα "
               "εγγράφηκαν σε τμήμα 3 θέσεων, σε όλες τις εκτελέσεις. Μετά τη μεταφορά του ελέγχου μέσα στην εντολή "
               "INSERT … SELECT (Απόσπασμα 4.3), το αποτέλεσμα ήταν σταθερά σωστό (Πίνακας 4.2). Το ίδιο τεστ "
               "επαληθεύει και την αλλαγή τμήματος, όπου 8 φοιτητές προσπαθούν ταυτόχρονα να μετακινηθούν σε τμήμα 3 "
               "θέσεων και μετακινούνται ακριβώς 3."))
cur.add(mk_par("Πίνακας 4.2: Αποτελέσματα του τεστ ταυτοχρονισμού (χωρητικότητα τμήματος: 3 θέσεις)", style="Caption"))
cur.add(mk_table(
    ["Σενάριο", "Υλοποίηση", "Νήματα", "Επιτυχείς εγγραφές", "Απορρίψεις (group_full)"],
    [["Εγγραφή (3 εκτελέσεις)", "Αρχική: COUNT και μετά INSERT", "12", "12, 12, 12 (υπερκράτηση)", "0, 0, 0"],
     ["Εγγραφή (3 εκτελέσεις)", "Τελική: ατομικό INSERT … SELECT", "12", "3, 3, 3", "9, 9, 9"],
     ["Εγγραφή (1 εκτέλεση)", "Τελική: ατομικό INSERT … SELECT", "30", "3", "27"],
     ["Αλλαγή τμήματος (3 εκτελέσεις)", "Τελική: ατομικό UPDATE", "8", "3, 3, 3", "5, 5, 5"]],
    [3.4, 4.4, 1.6, 3.4, 2.6]))
cur.add(mk_par("Η σουίτα tests/test_rbac_absences.py αποτελείται από 19 τεστ και στηρίζεται στον ίδιο μηχανισμό: κάθε τεστ "
               "δημιουργεί ένα προσωρινό αρχείο SQLite και μια εφαρμογή Flask με τα πραγματικά blueprints, και προσομοιώνει "
               "τον ρόλο του χρήστη γράφοντας στο session τα ίδια κλειδιά που γράφει η σύνδεση μέσω CAS "
               "(schGrAcPersonID και role). Οι έλεγχοι γίνονται στο επίπεδο των HTTP αιτημάτων προς το REST API, οπότε "
               "καλύπτουν και τους decorators πρόσβασης και τη λογική των endpoints (Πίνακας 4.3). Και τα 19 τεστ "
               "περνούν. Για να επιβεβαιωθεί ότι τα τεστ μπορούν και να αποτύχουν, εισήχθησαν σκόπιμα δύο σφάλματα: "
               "ο πίνακας δικαιωμάτων επέτρεπε τα πάντα σε όλους τους ρόλους, και αφαιρέθηκε ο έλεγχος ιδιοκτησίας "
               "τμήματος από τον καθηγητή. Στην πρώτη περίπτωση απέτυχαν 4 τεστ και στη δεύτερη 1, οπότε τα τεστ "
               "ανιχνεύουν τα σφάλματα αυτά."))
cur.add(mk_par("Πίνακας 4.3: Σύνοψη της σουίτας tests/test_rbac_absences.py (19 τεστ)", style="Caption"))
cur.add(mk_table(
    ["Ομάδα ελέγχων", "Τεστ", "Τι επαληθεύεται"],
    [["Πίνακας δικαιωμάτων (RBAC)", "3",
      "Οι 4 ρόλοι, άρνηση για άγνωστους ρόλους, πόρους και ενέργειες, και 11 συγκεκριμένοι κανόνες "
      "(π.χ. ο φοιτητής δεν επεξεργάζεται απουσίες, ο καθηγητής δεν εγγράφεται ως φοιτητής)"],
     ["Πρόσβαση μέσω HTTP", "6",
      "Ο επισκέπτης και ο φοιτητής λαμβάνουν 403 στα προστατευμένα endpoints, ο καθηγητής επεξεργάζεται μόνο "
      "τμήματα που του έχουν ανατεθεί, ο διαχειριστής μπορεί σε κάθε τμήμα, το endpoint διαχειριστή απορρίπτει καθηγητή"],
     ["Απουσίες", "6",
      "Προσθήκη και προσάρτηση ημερομηνιών, απόρριψη διπλής ημερομηνίας, μετατροπή YYYY-MM-DD σε dd/mm/yyyy, "
      "φοιτητής που δεν ανήκει στο τμήμα, διαγραφή, και όρια ειδοποιήσεων (πληροφορία, προειδοποίηση στο όριο μείον ένα, "
      "κρίσιμη κατάσταση στο όριο)"],
     ["Κανόνες εγγραφής", "4",
      "Έλεγχος λίστας δικαιούχων, ελεύθερη εγγραφή όταν δεν υπάρχει λίστα, απόρριψη μετά την προθεσμία, "
      "απόρριψη διπλής εγγραφής στο ίδιο τμήμα"]],
    [3.6, 1.2, 10.6]))
cur.add(mk_par("Τα αποτελέσματα έχουν ορισμένους περιορισμούς. Η ταυτοχρονία προσομοιώνεται με νήματα μέσα σε μία διεργασία "
               "και όχι με πολλαπλούς εξυπηρετητές, οπότε το τεστ επαληθεύει την ορθότητα και όχι την απόδοση ή την "
               "κλιμάκωση. Επιπλέον, δεν υπάρχουν αυτοματοποιημένα τεστ για τη διεπαφή χρήστη (UI), η οποία ελέγχθηκε "
               "χειροκίνητα, ούτε για την ταυτοποίηση μέσω του πραγματικού CAS, που ελέγχεται μόνο με το Dev Mode. Οι "
               "κατευθύνσεις αυτές αποτελούν φυσική συνέχεια της εργασίας. Τα τεστ εκτελούνται από τον φάκελο unilabs "
               "με τις εντολές python tests/test_enrollment_concurrency.py και python tests/test_rbac_absences.py."))

# =========================================================================
# CHAPTER 5 – truthful wording
# =========================================================================
c5 = find("Τέλος, το κομμάτι του ελέγχου ποιότητας")
t5 = c5.text.replace(
    "Για να λυθεί οριστικά, χρειάστηκε να προσθέσω αυστηρούς συναλλακτικούς ελέγχους (transactional locks) βαθιά μέσα στον κώδικα του backend.",
    "Η πρώτη υλοποίηση (έλεγχος χωρητικότητας και εισαγωγή σε ξεχωριστά βήματα) αποδείχθηκε με αυτοματοποιημένο τεστ ότι "
    "επέτρεπε υπερκράτηση θέσεων. Για να λυθεί οριστικά, ο έλεγχος και η κράτηση της θέσης μεταφέρθηκαν σε μία ατομική "
    "εντολή SQL βαθιά μέσα στον κώδικα του backend (βλ. ενότητες 4.2.1 και 4.5).")
assert t5 != c5.text, "chapter 5 sentence not found"
set_text(c5, t5)

# =========================================================================
# Abbreviations / glossary additions
# =========================================================================
def append_lines(par, lines):
    el = par._p
    runs = el.findall(W("r"))
    for ln in lines:
        r = OxmlElement("w:r")
        r.append(OxmlElement("w:br"))
        el.append(r)
        lab, rest = ln.split(":", 1)
        el.append(mk_run(lab, bold=True))
        el.append(mk_run(":" + rest))

append_lines(find("API: Application Programming Interface"),
             ["SQL: Structured Query Language (Γλώσσα Ερωτημάτων Δομημένης Μορφής)",
              "UML: Unified Modeling Language (Ενοποιημένη Γλώσσα Μοντελοποίησης)"])
append_lines(find("Backend: Σύστημα"),
             ["Blueprint: Αρθρωτή ομάδα διαδρομών (routes) μιας εφαρμογής Flask",
              "Transaction: Συναλλαγή (ατομική ομάδα πράξεων σε βάση δεδομένων)"])

# =========================================================================
# mark special paragraphs for the formatting pass
d.save(DST)
print("saved", DST)
