"""Amounts on invoices as Swiss, Portuguese and French invoices write them. Usage: python3 tools/amount_test.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import readers, arc_readers
cases = [("Total CHF 1'250.00", "1250.00"), ("Total CHF 1\u2019250.00", "1250.00"), ("Montant total CHF 3\u2019420.50", "3420.50"), ("Total CHF 1\u00a0250.00", "1250.00"),
         ("Total CHF 1\u2019250.\u2013", "1250.00"), ("Total CHF 480.-", "480.00"), ("Total TTC CHF 1 250,00", "1250.00"), ("Total a pagar 1.250,00 EUR", "1250.00"),
         ("Total EUR 12,30", "12.30"), ("Gesamt CHF 12\u2019345.60", "12345.60")]
bad = 0
for m in (readers, arc_readers):
    for t, want in cases:
        got = m.parse_text(t).get("total")
        ok = got == want
        bad += not ok
        print(("ok    " if ok else "FAIL  ") + m.__name__ + " " + repr(t) + " -> " + str(got))
print("all amounts read right" if not bad else "FAILED %d" % bad)
sys.exit(1 if bad else 0)
