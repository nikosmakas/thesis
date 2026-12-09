# -*- coding: utf-8 -*-
"""Uniform formatting pass for 'Unilabs fix 3.docx' (Times New Roman, 16/14/12, 1.5 spacing, ...)."""
import copy, glob, os, re, sys
import docx
from docx.shared import Cm
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

sys.stdout.reconfigure(encoding="utf-8")
DRAFTS = glob.glob(r"C:\Users\nmakarounis\Desktop\UniLab\thesis\.*ΚΛΠ\drafts")[0]
PATH = os.path.join(DRAFTS, "Unilabs fix 3.docx")
d = docx.Document(PATH)
body = d.element.body
TNR = "Times New Roman"


def W(t):
    return qn("w:" + t)


PPR_ORDER = ["pStyle", "keepNext", "keepLines", "pageBreakBefore", "framePr", "widowControl", "numPr",
             "suppressLineNumbers", "pBdr", "shd", "tabs", "suppressAutoHyphens", "kinsoku", "wordWrap",
             "overflowPunct", "topLinePunct", "autoSpaceDE", "autoSpaceDN", "bidi", "adjustRightInd", "snapToGrid",
             "spacing", "ind", "contextualSpacing", "mirrorIndents", "suppressOverlap", "jc", "textDirection",
             "textAlignment", "textboxTightWrap", "outlineLvl", "divId", "cnfStyle", "rPr", "sectPr", "pPrChange"]
RPR_ORDER = ["rStyle", "rFonts", "b", "bCs", "i", "iCs", "caps", "smallCaps", "strike", "dstrike", "outline", "shadow",
             "emboss", "imprint", "noProof", "snapToGrid", "vanish", "webHidden", "color", "spacing", "w", "kern",
             "position", "sz", "szCs", "highlight", "u", "effect", "bdr", "shd", "fitText", "vertAlign", "rtl", "cs",
             "em", "lang", "eastAsianLayout", "specVanish", "oMath"]


def local(el):
    return el.tag.split("}")[1]


def sort_children(el, order):
    kids = list(el)
    kids.sort(key=lambda k: order.index(local(k)) if local(k) in order else len(order))
    for k in kids:
        el.remove(k)
    for k in kids:
        el.append(k)


def get_ppr(p, create=True):
    ppr = p.find(W("pPr"))
    if ppr is None and create:
        ppr = OxmlElement("w:pPr")
        p.insert(0, ppr)
    return ppr


def set_child(parent, tag, **attrs):
    e = parent.find(W(tag))
    if e is None:
        e = OxmlElement("w:" + tag)
        parent.append(e)
    for k, v in attrs.items():
        e.set(W(k), str(v))
    return e


def rm(parent, *tags):
    for t in tags:
        for e in parent.findall(W(t)):
            parent.remove(e)


# ====================================================================== styles
styles = d.styles.element


def style_el(sid):
    for s in styles.findall(W("style")):
        if s.get(W("styleId")) == sid:
            return s
    raise KeyError(sid)


def rebuild_rpr(st, size=None, bold=False, italic=False, color_black=True):
    rpr = st.find(W("rPr"))
    if rpr is None:
        rpr = OxmlElement("w:rPr")
        st.append(rpr)
    rm(rpr, "rFonts", "b", "bCs", "i", "iCs", "color", "sz", "szCs")
    rf = OxmlElement("w:rFonts")
    for a in ("ascii", "hAnsi", "cs", "eastAsia"):
        rf.set(W(a), TNR)
    rpr.append(rf)
    if bold:
        rpr.append(OxmlElement("w:b")); rpr.append(OxmlElement("w:bCs"))
    if italic:
        rpr.append(OxmlElement("w:i")); rpr.append(OxmlElement("w:iCs"))
    if color_black:
        c = OxmlElement("w:color"); c.set(W("val"), "000000"); rpr.append(c)
    if size:
        for t in ("sz", "szCs"):
            e = OxmlElement("w:" + t); e.set(W("val"), str(size)); rpr.append(e)
    sort_children(rpr, RPR_ORDER)


def set_ppr(st, **kw):
    ppr = st.find(W("pPr"))
    if ppr is None:
        ppr = OxmlElement("w:pPr")
        # pPr must precede rPr in a style
        rpr = st.find(W("rPr"))
        if rpr is not None:
            rpr.addprevious(ppr)
        else:
            st.append(ppr)
    for tag in ("keepNext", "keepLines", "pageBreakBefore"):
        if kw.get(tag):
            set_child(ppr, tag)
    if "spacing" in kw:
        rm(ppr, "spacing")
        sp = OxmlElement("w:spacing")
        for k, v in kw["spacing"].items():
            sp.set(W(k), str(v))
        ppr.append(sp)
    if "ind" in kw:
        rm(ppr, "ind")
        e = OxmlElement("w:ind")
        for k, v in kw["ind"].items():
            e.set(W(k), str(v))
        ppr.append(e)
    if "jc" in kw:
        rm(ppr, "jc")
        e = OxmlElement("w:jc"); e.set(W("val"), kw["jc"]); ppr.append(e)
    sort_children(ppr, PPR_ORDER)


# docDefaults: Times New Roman 12 pt, no right indent
dd = styles.find(W("docDefaults"))
rf = dd.find(".//" + W("rFonts"))
for k in list(rf.attrib):
    del rf.attrib[k]
for a in ("ascii", "hAnsi", "cs", "eastAsia"):
    rf.set(W(a), TNR)
for t in ("sz", "szCs"):
    dd.find(".//" + W(t)).set(W("val"), "24")
ind = dd.find(".//" + W("ind"))
if ind is not None:
    ind.set(W("right"), "0")

rebuild_rpr(style_el("Normal"), size=24, color_black=False)
set_ppr(style_el("Normal"), jc="both")

rebuild_rpr(style_el("Heading1"), 32, bold=True)
set_ppr(style_el("Heading1"), keepNext=1, keepLines=1, pageBreakBefore=1,
        spacing={"before": 0, "after": 360, "line": 240, "lineRule": "auto"}, jc="left")
rebuild_rpr(style_el("Heading2"), 28, bold=True)
set_ppr(style_el("Heading2"), keepNext=1, keepLines=1,
        spacing={"before": 360, "after": 120, "line": 240, "lineRule": "auto"}, jc="left")
rebuild_rpr(style_el("Heading3"), 24, bold=True)
set_ppr(style_el("Heading3"), keepNext=1, keepLines=1,
        spacing={"before": 240, "after": 120, "line": 240, "lineRule": "auto"}, jc="left")
rebuild_rpr(style_el("Caption"), 20, bold=False)
set_ppr(style_el("Caption"), keepLines=1,
        spacing={"before": 60, "after": 240, "line": 240, "lineRule": "auto"}, jc="center")
# TOC Heading is based on Heading 1: do not inherit the page break
_th = style_el("TOCHeading").find(W("pPr"))
_pb = OxmlElement("w:pageBreakBefore"); _pb.set(W("val"), "0"); _th.append(_pb)
sort_children(_th, PPR_ORDER)
# Bibliography
try:
    bs = style_el("Bibliography")
    rebuild_rpr(bs, 24, color_black=False)
    set_ppr(bs, spacing={"before": 0, "after": 120, "line": 360, "lineRule": "auto"},
            ind={"left": 567, "hanging": 567}, jc="left")
except KeyError:
    pass

# ===================================================================== margins
for s in d.sections:
    s.left_margin = Cm(3.0)
    s.right_margin = Cm(2.5)
    s.top_margin = Cm(2.5)
    s.bottom_margin = Cm(2.5)

# ===================================================================== paragraphs
KEEP_RPR = {"b", "bCs", "i", "iCs", "u", "vertAlign", "rStyle", "noProof", "webHidden"}


def strip_rpr(rpr):
    for ch in list(rpr):
        if local(ch) not in KEEP_RPR:
            rpr.remove(ch)


def strip_runs(p):
    for r in p.iter(W("r")):
        rpr = r.find(W("rPr"))
        if rpr is not None:
            strip_rpr(rpr)
            if len(rpr) == 0:
                r.remove(rpr)
    ppr = p.find(W("pPr"))
    if ppr is not None and ppr.find(W("rPr")) is not None:
        strip_rpr(ppr.find(W("rPr")))
        if len(ppr.find(W("rPr"))) == 0:
            ppr.remove(ppr.find(W("rPr")))


def pstyle(p):
    ppr = p.find(W("pPr"))
    if ppr is None:
        return None
    ps = ppr.find(W("pStyle"))
    return ps.get(W("val")) if ps is not None else None


def ptext(p):
    return "".join(t.text or "" for t in p.iter(W("t")))


def is_code(p):
    r = p.find(W("r"))
    if r is None:
        return False
    rf = r.find(".//" + W("rFonts"))
    return rf is not None and rf.get(W("ascii")) == "Courier New"


def has_drawing(p):
    return p.find(".//" + W("drawing")) is not None


def only_page_break(p):
    brs = p.findall(".//" + W("br"))
    return bool(brs) and all(b.get(W("type")) == "page" for b in brs) and not ptext(p).strip() \
        and get_ppr(p, False) is not None and get_ppr(p, False).find(W("sectPr")) is None


children = list(body)
started = False
TOC_STYLES = {"TableofFigures", "TOC1", "TOC2", "TOC3", "TOCHeading", "Header", "Footer", "BalloonText"}
for i, el in enumerate(children):
    if el.tag != W("p"):
        continue
    st = pstyle(el)
    txt = ptext(el).strip()
    if st == "Heading1" and txt.startswith("ΠΕΡΙΛΗΨΗ"):
        started = True
    if not started or st in TOC_STYLES or is_code(el):
        continue
    ppr = get_ppr(el)
    if has_drawing(el):
        for t in ("spacing", "jc", "ind", "keepNext"):
            rm(ppr, t)
        set_child(ppr, "keepNext")
        sp = OxmlElement("w:spacing")
        for k, v in {"before": 120, "after": 60, "line": 240, "lineRule": "auto"}.items():
            sp.set(W(k), v if isinstance(v, str) else str(v))
        ppr.append(sp)
        ind = OxmlElement("w:ind"); ind.set(W("left"), "0"); ind.set(W("right"), "0"); ind.set(W("firstLine"), "0")
        ppr.append(ind)
        jc = OxmlElement("w:jc"); jc.set(W("val"), "center"); ppr.append(jc)
        sort_children(ppr, PPR_ORDER)
        continue
    strip_runs(el)
    if st in ("Heading1", "Heading2", "Heading3"):
        rm(ppr, "jc", "spacing")
        for rs in el.iter(W("rStyle")):
            if rs.get(W("val")) in ("Heading1Char", "Heading2Char", "Heading3Char"):
                rs.getparent().remove(rs)
    elif st == "Caption":
        rm(ppr, "jc", "spacing", "ind")
        if txt.startswith(("Πίνακας", "Απόσπασμα")):
            set_child(ppr, "keepNext")
    else:
        # body paragraph (Normal / Normal (Web) / Default ...)
        if st in ("NormalWeb", "Default", "CM9", "CM14"):
            rm(ppr, "pStyle")
        rm(ppr, "jc", "spacing")
        if ppr.find(W("numPr")) is None:
            rm(ppr, "ind")
        if re.match(r"^(Πίνακας|Απόσπασμα) \d", txt) and len(txt) < 160:
            # typed table / listing caption
            ps = OxmlElement("w:pStyle"); ps.set(W("val"), "Caption"); ppr.insert(0, ps)
            set_child(ppr, "keepNext")
    sort_children(ppr, PPR_ORDER)

# ---- abbreviations / glossary: left aligned, keep soft-break lines readable
for el in list(body):
    if el.tag == W("p") and (ptext(el).startswith("API: Application") or ptext(el).startswith("Backend: ")):
        ppr = get_ppr(el)
        rm(ppr, "jc")
        j = OxmlElement("w:jc"); j.set(W("val"), "left"); ppr.append(j)
        sort_children(ppr, PPR_ORDER)

# ---- keep an introductory line ending with ':' together with the list that follows
for el in list(body):
    if el.tag == W("p") and ptext(el).rstrip().endswith(":") and pstyle(el) in (None, "NormalWeb") and not is_code(el):
        set_child(get_ppr(el), "keepNext")
        sort_children(get_ppr(el), PPR_ORDER)

# ---- appendix: heading-like paragraph and JSON block
for el in list(body):
    if el.tag != W("p"):
        continue
    txt = ptext(el).strip()
    if txt.startswith("Παράρτημα Α:") and pstyle(el) is None:
        ppr = get_ppr(el)
        rm(ppr, "jc", "spacing", "ind")
        ps = OxmlElement("w:pStyle"); ps.set(W("val"), "Heading2"); ppr.insert(0, ps)
        npr = OxmlElement("w:numPr")
        il = OxmlElement("w:ilvl"); il.set(W("val"), "0"); npr.append(il)
        ni = OxmlElement("w:numId"); ni.set(W("val"), "0"); npr.append(ni)
        ppr.append(npr)
        ind = OxmlElement("w:ind"); ind.set(W("left"), "0"); ind.set(W("firstLine"), "0"); ppr.append(ind)
        sort_children(ppr, PPR_ORDER)
    if txt.startswith("{") and '"roles"' in txt:
        ppr = get_ppr(el)
        rm(ppr, "jc", "spacing", "ind", "shd", "pStyle")
        shd = OxmlElement("w:shd"); shd.set(W("val"), "clear"); shd.set(W("color"), "auto"); shd.set(W("fill"), "F2F2F2")
        ppr.append(shd)
        sp = OxmlElement("w:spacing")
        for k, v in {"before": 0, "after": 240, "line": 240, "lineRule": "auto"}.items():
            sp.set(W(k), str(v))
        ppr.append(sp)
        ind = OxmlElement("w:ind"); ind.set(W("left"), "0"); ind.set(W("firstLine"), "0"); ppr.append(ind)
        jc = OxmlElement("w:jc"); jc.set(W("val"), "left"); ppr.append(jc)
        sort_children(ppr, PPR_ORDER)
        for r in el.iter(W("r")):
            rpr = r.find(W("rPr"))
            if rpr is None:
                rpr = OxmlElement("w:rPr"); r.insert(0, rpr)
            rm(rpr, "rFonts", "sz", "szCs")
            rf = OxmlElement("w:rFonts")
            for a in ("ascii", "hAnsi", "cs", "eastAsia"):
                rf.set(W(a), "Courier New")
            rpr.append(rf)
            for t in ("sz", "szCs"):
                e = OxmlElement("w:" + t); e.set(W("val"), "16"); rpr.append(e)
            sort_children(rpr, RPR_ORDER)

# ---- remove page-break-only paragraphs that directly precede a Heading 1 (pageBreakBefore handles it)
def blank_par(p):
    """No text, no picture, no section properties, no field."""
    ppr = p.find(W("pPr"))
    return (p.tag == W("p") and not ptext(p).strip() and not has_drawing(p) and p.find(".//" + W("fldChar")) is None
            and (ppr is None or ppr.find(W("sectPr")) is None))


removed = 0
for h in [e for e in list(body) if e.tag == W("p") and pstyle(e) == "Heading1"]:
    prev = h.getprevious()
    while prev is not None and prev.tag == W("p") and blank_par(prev) and \
            (not ptext(prev).strip()):
        # only blank paragraphs and manual page breaks; stop at anything else
        nxt = prev.getprevious()
        body.remove(prev)
        removed += 1
        prev = nxt
print("removed blank / page-break paragraphs before chapters:", removed)

for c in body:
    gal = c.find(".//" + W("docPartGallery")) if c.tag == W("sdt") else None
    if gal is not None and gal.get(W("val")) == "Table of Contents":
        first = c.find(W("sdtContent")).find(W("p"))
        if first is not None and not ptext(first).strip() and pstyle(first) == "TOCHeading":
            first.getparent().remove(first)

# ---- existing Word bibliography block: Greek title, unnumbered, placed before the appendix
bib = None
for c in body:
    if c.tag == W("sdt") and c.find(".//" + W("docPartGallery")) is not None and \
            c.find(".//" + W("docPartGallery")).get(W("val")) == "Bibliographies":
        bib = c
assert bib is not None
bp = bib.find(W("sdtContent")).find(W("p"))
for r in bp.findall(W("r")):
    bp.remove(r)
bp.insert(1, OxmlElement("w:r"))
bp[1].append(OxmlElement("w:t"))
bp[1].find(W("t")).text = "ΒΙΒΛΙΟΓΡΑΦΙΑ"
bppr = bp.find(W("pPr"))
rm(bppr, "rPr", "numPr", "ind")
npr = OxmlElement("w:numPr")
il = OxmlElement("w:ilvl"); il.set(W("val"), "0"); npr.append(il)
ni = OxmlElement("w:numId"); ni.set(W("val"), "0"); npr.append(ni)
bppr.append(npr)
ind = OxmlElement("w:ind"); ind.set(W("left"), "0"); ind.set(W("firstLine"), "0"); bppr.append(ind)
sort_children(bppr, PPR_ORDER)
appendix_h = [e for e in body if e.tag == W("p") and pstyle(e) == "Heading1" and ptext(e).strip().startswith("ΠΑΡΑΡΤΗΜΑ")][0]
appendix_h.addprevious(bib)
# bibliography entries: uniform font (Times New Roman 12 via style), left aligned, hanging indent
for p in bib.iter(W("p")):
    if pstyle(p) == "Bibliography":
        pp = get_ppr(p)
        rm(pp, "ind", "rPr")
        pp.append(OxmlElement("w:ind"))
        pp.find(W("ind")).set(W("left"), "567"); pp.find(W("ind")).set(W("hanging"), "567")
        sort_children(pp, PPR_ORDER)
        for r in p.iter(W("r")):
            rpr = r.find(W("rPr"))
            if rpr is not None:
                strip_rpr(rpr)

# ---- blank paragraphs create uneven gaps: drop them (keep those touching tables or carrying section breaks)
nblank = 0
kids = list(body)
for i, el in enumerate(kids):
    if el.tag == W("p") and blank_par(el) and el.find(".//" + W("br")) is None and el.find(".//" + W("pict")) is None:
        started_here = any(ptext(k).strip().startswith("ΠΕΡΙΛΗΨΗ") for k in kids[: i + 1] if k.tag == W("p"))
        prev_el = kids[i - 1] if i else None
        next_el = kids[i + 1] if i + 1 < len(kids) else None
        if started_here and not (prev_el is not None and prev_el.tag == W("tbl")) and                 not (next_el is not None and next_el.tag == W("tbl")):
            body.remove(el)
            nblank += 1
print("removed blank paragraphs:", nblank)

# ====================================================================== tables
for tbl in body.iter(W("tbl")):
    for p in tbl.iter(W("p")):
        ppr = get_ppr(p)
        rm(ppr, "pStyle", "jc", "spacing", "ind")
        sp = OxmlElement("w:spacing")
        for k, v in {"before": 40, "after": 40, "line": 240, "lineRule": "auto"}.items():
            sp.set(W(k), str(v))
        ppr.append(sp)
        jc = OxmlElement("w:jc"); jc.set(W("val"), "left"); ppr.append(jc)
        sort_children(ppr, PPR_ORDER)
        for r in p.iter(W("r")):
            rpr = r.find(W("rPr"))
            if rpr is None:
                rpr = OxmlElement("w:rPr"); r.insert(0, rpr)
            strip_rpr(rpr)
            for t in ("sz", "szCs"):
                e = OxmlElement("w:" + t); e.set(W("val"), "20"); rpr.append(e)
            sort_children(rpr, RPR_ORDER)

# ---- no trailing blank paragraphs / page breaks after the last real content
kids = list(body)
k = len(kids) - 2   # last element is the final sectPr
def _is_trailing_blank(el):
    if el.tag != W("p") or ptext(el).strip() or has_drawing(el):
        return False
    pp = el.find(W("pPr"))
    return pp is None or pp.find(W("sectPr")) is None


while k > 0 and _is_trailing_blank(kids[k]):
    body.remove(kids[k])
    k -= 1

# the document ends with an (now) empty last section: merge the previous section's properties into the body-level
# sectPr so that no blank page is produced after the appendix
last = kids[k]
if last.tag == W("p") and last.find(W("pPr")) is not None and last.find(W("pPr")).find(W("sectPr")) is not None:
    final_sect = body.find(W("sectPr"))
    prev_sect = last.find(W("pPr")).find(W("sectPr"))
    new_sect = copy.deepcopy(prev_sect)
    body.replace(final_sect, new_sect)
    last.find(W("pPr")).remove(prev_sect)
    # the paragraph that carried the section break is now blank: remove it and a preceding page-break paragraph
    prv = last.getprevious()
    body.remove(last)
    while prv is not None and prv.tag == W("p") and not ptext(prv).strip() and not has_drawing(prv):
        nxt_prv = prv.getprevious()
        body.remove(prv)
        prv = nxt_prv
    print("merged trailing empty section")

for tbl in body.iter(W("tbl")):
    rows = tbl.findall(W("tr"))
    if len(rows) <= 10:
        for tr in rows[:-1]:
            for p in tr.iter(W("p")):
                ppr = get_ppr(p)
                set_child(ppr, "keepNext")
                sort_children(ppr, PPR_ORDER)
# ---- a little air between a table and the paragraph that follows it
for tbl in body.findall(W("tbl")):
    nxt = tbl.getnext()
    if nxt is not None and nxt.tag == W("p") and ptext(nxt).strip() and pstyle(nxt) is None:
        ppr = get_ppr(nxt)
        set_child(ppr, "spacing", before=240)
        sort_children(ppr, PPR_ORDER)
d.save(PATH)
print("formatted", PATH)
