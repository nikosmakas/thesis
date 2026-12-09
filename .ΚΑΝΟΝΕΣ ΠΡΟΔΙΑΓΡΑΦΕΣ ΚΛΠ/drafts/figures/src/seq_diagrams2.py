# -*- coding: utf-8 -*-
"""Sequence diagrams of UniLabs, split in four readable figures (3.4 - 3.7)."""
import sys
sys.path.insert(0, ".")
from uml import Seq

W, FS = 900, 20

# ================================================================ Fig 3.4  CAS login (main flow)
s = Seq(W, [
    ("u", ["Χρήστης", "(πρόγραμμα περιήγησης)"], "actor"),
    ("a", ["UniLabs", "auth_routes.py"], "box"),
    ("c", ["CAS SSO", "(sso.uoi.gr)"], "box"),
], head_h=135, font=FS, bottom=True)
s.msg("u", "a", "GET /login", act_to=True)
s.msg("a", "u", "302 Redirect προς το CAS\n(service = /cas_callback)", kind="return", deact_from=True)
s.msg("u", "c", "Διαπιστευτήρια (username / password)", act_to=True)
s.msg("c", "u", "302 Redirect → /cas_callback?ticket=ST-…", kind="return", deact_from=True)
s.msg("u", "a", "GET /cas_callback\n?ticket=ST-…", act_to=True)
s.msg("a", "c", "GET /serviceValidate\n(ticket, service)", act_to=True)
s.msg("c", "a", "XML: schGrAcPersonID,\ndisplayName, mail,\neduPersonAffiliation", kind="return", deact_from=True)
s.frag("alt", "η επικύρωση απέτυχε")
s.msg("a", "u", "401 CAS authentication\nfailed", kind="return")
s.other("επιτυχής επικύρωση")
s.ref("Αντιστοίχιση ρόλου και δημιουργία\nsession (Εικόνα 3.5)", lines=2)
s.msg("a", "u", "302 Redirect → /dashboard", kind="return", deact_from=True)
s.end()
s.render("out/seq_cas1")

# ================================================================ Fig 3.5  role mapping inside cas_callback
r = Seq(W, [
    ("u", ["Χρήστης"], "actor"),
    ("a", ["UniLabs", "cas_callback()"], "box"),
    ("d", ["Βάση", "Δεδομένων"], "box"),
], head_h=100, font=FS, bottom=True)
r.frag("alt", "affiliation = student")
r.msg("a", "d", "create_or_get_student(\nAM, όνομα, email)", act_to=True)
r.msg("d", "a", "Student (υπάρχων ή νέος)", kind="return", deact_from=True)
r.selfmsg("a", "session: AM, role = student")
r.other("affiliation = professor | faculty | tutor")
r.msg("a", "d", "SELECT Professor\nWHERE email = mail", act_to=True)
r.msg("d", "a", "Professor ή NULL", kind="return", deact_from=True)
r.frag("alt", "δεν βρέθηκε Professor")
r.msg("a", "u", "403 Professor not registered\nin system", kind="return")
r.other("βρέθηκε Professor")
r.frag("opt", "affiliation = tutor")
r.msg("a", "d", "UPDATE status =\n«Εργαστηριακός Συνεργάτης»", act_to=True)
r.msg("d", "a", "OK", kind="return", deact_from=True)
r.end()
r.selfmsg("a", "session: prof_id,\nrole = professor")
r.end()
r.other("άλλο affiliation")
r.msg("a", "u", "403 Unknown user\naffiliation", kind="return")
r.end()
r.render("out/seq_cas2")

# ================================================================ Fig 3.6  registration – request handling
q = Seq(W, [
    ("s", ["Φοιτητής", "(registration.html)"], "actor"),
    ("p", ["api.py", "api_register_lab()"], "box"),
    ("d", ["Βάση", "Δεδομένων"], "box"),
], head_h=135, font=FS, bottom=True)
q.msg("s", "p", "POST /api/register-lab\n{lab_id, group_id}", act_to=True)
q.selfmsg("p", "@require_permission\n('registrations', 'create')")
q.frag("opt", "ο ρόλος δεν είναι student")
q.msg("p", "s", "403 Insufficient\npermissions", kind="return")
q.end()
q.msg("p", "d", "_check_eligibility:\nSELECT course_eligibility", act_to=True)
q.msg("d", "p", "λίστα δικαιούχων /\nεγγραφή φοιτητή", kind="return", deact_from=True)
q.frag("opt", "ο φοιτητής δεν είναι δικαιούχος")
q.msg("p", "s", "403 «Δεν έχετε\nδικαίωμα εγγραφής»", kind="return")
q.end()
q.ref("register_student_to_lab(am, lab_id, group_id)\n(Εικόνα 3.7)", lines=2)
q.frag("alt", "(True, μήνυμα, details)")
q.msg("p", "s", "200 JSON {success: true}", kind="return")
q.other("(False, μήνυμα, error_type)")
q.msg("p", "s", "400 JSON {success: false,\nerror_type}", kind="return", deact_from=True)
q.end()
q.render("out/seq_reg1")

# ================================================================ Fig 3.7  registration – atomic seat reservation
t = Seq(W, [
    ("p", ["api.py", "api_register_lab()"], "box"),
    ("l", ["auth.py", "register_student_to_lab()"], "box"),
    ("d", ["Βάση", "Δεδομένων (SQLite)"], "box"),
], head_h=80, font=FS, bottom=True)
t.msg("p", "l", "register_student_to_lab\n(am, lab_id, group_id)", act_to=True)
t.msg("l", "d", "πρώιμοι έλεγχοι:\nreg_limit, COUNT,\nυπάρχουσα εγγραφή", act_to=True)
t.msg("d", "l", "reg_limit, πλήθος,\nκατάσταση εγγραφής", kind="return", deact_from=True)
t.frag("opt", "λήξη εγγραφών | ήδη εγγεγραμμένος | γεμάτο")
t.msg("l", "p", "(False, μήνυμα, error_type)", kind="return")
t.end()
t.note("d", "Ατομική κράτηση θέσης:\nένα statement (write lock)", w=250)
t.msg("l", "d", "INSERT INTO rel_group_student\nSELECT … WHERE\nCOUNT(τμήμα) < maxusers", act_to=True)
t.msg("d", "l", "rowcount\n(1 = θέση, 0 = γεμάτο)", kind="return", deact_from=True)
t.frag("alt", "rowcount = 0")
t.msg("l", "d", "ROLLBACK")
t.msg("l", "p", "(False, …, group_full)", kind="return", deact_from=True)
t.other("rowcount = 1")
t.msg("l", "d", "INSERT / UPDATE\nrel_lab_student", act_to=True)
t.msg("d", "l", "OK", kind="return", deact_from=True)
t.msg("l", "d", "COMMIT")
t.selfmsg("l", "audit_log(…)")
t.msg("l", "p", "(True, μήνυμα, details)", kind="return", deact_from=True)
t.end()
t.render("out/seq_reg2")

import pymupdf
for n in ("seq_cas1", "seq_cas2", "seq_reg1", "seq_reg2"):
    print(n, pymupdf.open(f"out/{n}.svg")[0].rect)
