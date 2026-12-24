"""Reads invoice data out of a PDF or image.

Order of trust:
1. Portuguese AT QR code (Portaria 195/2020): NIFs, date, number, ATCUD, VAT, total.
   Spanish VeriFactu and TicketBAI QR codes: issuer NIF, number, date, total.
2. Factur-X / ZUGFeRD / XRechnung XML embedded in the PDF.
3. Swiss QR-bill (creditor, amount, currency, Swico billing info with invoice number, date and UID).
4. EPC / GiroCode QR (SEPA transfer: beneficiary, amount).
5. Text of the PDF (guesses that must be checked).
Scans without text and without a QR code are not read: the fields are filled by hand.
"""
import io
import os
import re
import threading
import xml.etree.ElementTree as ET
from datetime import date
from decimal import Decimal, InvalidOperation


def _d(v):
    try:
        return str(Decimal(str(v).replace(",", ".")).quantize(Decimal("0.01")))
    except (InvalidOperation, ValueError):
        return ""


# ---------------------------------------------------------------- QR codes

def qr_texts_from_images(images):
    try:
        import zxingcpp
    except ImportError:
        return []
    out = []
    for im in images:
        for scale in (1.0, 1.6):
            try:
                img = im if scale == 1.0 else im.resize((int(im.width * scale), int(im.height * scale)))
                found = zxingcpp.read_barcodes(img)
            except Exception:
                found = []
            texts = [b.text for b in found if getattr(b, "text", "")]
            for t in texts:
                if t not in out:
                    out.append(t)
            if texts:
                break
    return out


# PDFium is not thread-safe: two pages opened at the same time (the preview and the reader, or several
# preview pages) can fail at random. Every PDFium call in the program goes through this lock.
PDF_LOCK = threading.RLock()


def pdf_page_images(raw, max_pages=3, dpi=220):
    try:
        import pypdfium2 as pdfium
    except ImportError:
        return []
    imgs = []
    try:
        with PDF_LOCK:
            pdf = pdfium.PdfDocument(raw)
            try:
                n = len(pdf)
                idx = list(range(min(n, max_pages - 1)))
                if n - 1 not in idx:
                    idx.append(n - 1)            # the AT QR code is often on the last page
                for i in idx:
                    page = pdf[i]
                    bm = page.render(scale=dpi / 72)
                    imgs.append(bm.to_pil().convert("L"))     # convert makes its own copy
                    bm.close()
                    page.close()
            finally:
                pdf.close()
    except Exception:
        pass
    return imgs


def parse_at_qr(text):
    if not re.match(r"^A:\d{9}\*B:", text or ""):
        return None
    f = {}
    for part in text.split("*"):
        if ":" in part:
            k, v = part.split(":", 1)
            f[k] = v
    out = {"source": "at_qr", "issuer_tax": f.get("A", ""), "buyer_tax": f.get("B", ""), "buyer_country": f.get("C", ""),
           "doc_type": f.get("D", ""), "number": f.get("G", ""), "atcud": f.get("H", ""), "currency": "EUR"}
    if re.fullmatch(r"\d{8}", f.get("F", "")):
        out["doc_date"] = f"{f['F'][:4]}-{f['F'][4:6]}-{f['F'][6:]}"
    if f.get("O"):
        out["total"] = _d(f["O"])
    if f.get("N"):
        out["vat"] = _d(f["N"])
    if f.get("B") in ("999999990", "999999999"):
        out["buyer_tax"] = ""              # final consumer
    out["cancelled"] = f.get("E") == "A"
    return out


def _query(text):
    from urllib.parse import parse_qs, urlparse
    try:
        u = urlparse(text.strip())
    except ValueError:
        return None, {}
    return u, {k: v[0] for k, v in parse_qs(u.query).items() if v}


def parse_verifactu(text):
    """Spain, VeriFactu QR (Agencia Tributaria): issuer NIF, invoice number, date and total."""
    if "agenciatributaria" not in (text or "") or "nif=" not in text:
        return None
    _, q = _query(text)
    out = {"source": "es_qr", "issuer_tax": "ES" + q.get("nif", "").strip().upper(), "number": q.get("numserie", "").strip(), "currency": "EUR"}
    m = re.fullmatch(r"(\d{2})-(\d{2})-(\d{4})", q.get("fecha", "").strip())
    if m:
        out["doc_date"] = f"{m.group(3)}-{m.group(2)}-{m.group(1)}"
    if q.get("importe"):
        out["total"] = _d(q["importe"])
    return out


def parse_ticketbai(text):
    """Spain, Basque Country TicketBAI QR: issuer NIF and date from the TBAI code, series, number and total."""
    if "TBAI-" not in (text or ""):
        return None
    _, q = _query(text)
    m = re.match(r"TBAI-([0-9A-Z]{9})-(\d{2})(\d{2})(\d{2})-", q.get("id", ""))
    if not m:
        return None
    out = {"source": "es_qr", "issuer_tax": "ES" + m.group(1), "doc_date": f"20{m.group(4)}-{m.group(3)}-{m.group(2)}", "currency": "EUR"}
    num = " ".join(x for x in (q.get("s", "").strip(), q.get("nf", "").strip()) if x)
    if num:
        out["number"] = num
    if q.get("i"):
        out["total"] = _d(q["i"])
    return out


def parse_swiss_qr(text):
    lines = (text or "").replace("\r\n", "\n").replace("\r", "\n").split("\n")
    if len(lines) < 31 or lines[0] != "SPC":
        return None
    g = lambda i: lines[i].strip() if i < len(lines) else ""
    # 0 SPC, 3 IBAN, 5 creditor name, 18 amount, 19 currency, 27 ref type, 28 reference, 29 message, 30 EPD, 31 billing info
    out = {"source": "swiss_qr", "party_name": g(5), "issuer_iban": g(3), "currency": g(19) or "CHF",
           "reference": g(28), "message": g(29), "buyer_name": g(21)}
    out["total"] = _d(g(18)) if g(18) else ""
    billing = g(31)
    if billing.startswith("//S1/"):
        parts = billing[5:].split("/")
        vals = {}
        i = 0
        while i + 1 < len(parts):
            vals[parts[i]] = parts[i + 1].replace("\\/", "/")
            i += 2
        if vals.get("10"):
            out["number"] = vals["10"]
        d = vals.get("11", "")
        if re.fullmatch(r"\d{6}", d[:6]):
            out["doc_date"] = f"20{d[:2]}-{d[2:4]}-{d[4:6]}"
        if re.fullmatch(r"\d{9}", vals.get("30", "")):
            out["issuer_tax"] = "CHE" + vals["30"]
        if vals.get("32"):
            out["vat_rates"] = vals["32"]
    if not out.get("number") and out.get("message"):
        m = re.search(r"(?:facture|rechnung|invoice|fattura|nr\.?|n°|no\.?)\s*[:#]?\s*([A-Z0-9][A-Z0-9\-/.]{2,})", out["message"], re.I)
        if m:
            out["number"] = m.group(1)
    return out


def parse_epc_qr(text):
    lines = (text or "").replace("\r\n", "\n").split("\n")
    if len(lines) < 7 or lines[0] != "BCD" or lines[3] != "SCT":
        return None
    out = {"source": "epc_qr", "party_name": lines[5].strip(), "issuer_iban": lines[6].strip()}
    if len(lines) > 7 and lines[7].startswith("EUR"):
        out["total"] = _d(lines[7][3:])
        out["currency"] = "EUR"
    rest = " ".join(l for l in lines[9:12] if l.strip()) if len(lines) > 9 else ""
    m = re.search(r"([A-Z]{1,5}\s?\d{1,6}\s?[/\-]\s?\d{1,8}|[A-Z]{1,4}[\- ]?\d{3,})", rest)
    if m:
        out["number"] = m.group(1)
    return out


# ---------------------------------------------------------------- Factur-X / ZUGFeRD

def _local(tag):
    return tag.rsplit("}", 1)[-1]


def _find(el, path):
    cur = [el]
    for name in path.split("/"):
        nxt = []
        for c in cur:
            nxt += [x for x in c if _local(x.tag) == name]
        cur = nxt
        if not cur:
            return None
    return cur[0]


def _text(el, path):
    x = _find(el, path)
    return (x.text or "").strip() if x is not None and x.text else ""


def parse_cii(xml_bytes):
    try:
        root = ET.fromstring(xml_bytes)
    except ET.ParseError:
        return None
    if _local(root.tag) != "CrossIndustryInvoice":
        return parse_ubl(root)
    doc = _find(root, "ExchangedDocument")
    tr = _find(root, "SupplyChainTradeTransaction")
    if doc is None or tr is None:
        return None
    out = {"source": "facturx", "number": _text(doc, "ID")}
    d = _text(doc, "IssueDateTime/DateTimeString")
    if re.fullmatch(r"\d{8}", d):
        out["doc_date"] = f"{d[:4]}-{d[4:6]}-{d[6:]}"
    ag = _find(tr, "ApplicableHeaderTradeAgreement")
    if ag is not None:
        seller = _find(ag, "SellerTradeParty")
        buyer = _find(ag, "BuyerTradeParty")
        if seller is not None:
            out["party_name"] = _text(seller, "Name")
            for reg in [x for x in seller if _local(x.tag) == "SpecifiedTaxRegistration"]:
                v = _text(reg, "ID")
                if v:
                    out["issuer_tax"] = v
        if buyer is not None:
            out["buyer_name"] = _text(buyer, "Name")
            for reg in [x for x in buyer if _local(x.tag) == "SpecifiedTaxRegistration"]:
                v = _text(reg, "ID")
                if v:
                    out["buyer_tax"] = v
    st = _find(tr, "ApplicableHeaderTradeSettlement")
    if st is not None:
        out["currency"] = _text(st, "InvoiceCurrencyCode")
        summ = _find(st, "SpecifiedTradeSettlementHeaderMonetarySummation")
        if summ is not None:
            out["total"] = _d(_text(summ, "GrandTotalAmount") or _text(summ, "DuePayableAmount"))
            vat = _text(summ, "TaxTotalAmount")
            if vat:
                out["vat"] = _d(vat)
    return out


def parse_ubl(root):
    if _local(root.tag) not in ("Invoice", "CreditNote"):
        return None
    out = {"source": "facturx", "number": _text(root, "ID"), "currency": _text(root, "DocumentCurrencyCode")}
    d = _text(root, "IssueDate")
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", d):
        out["doc_date"] = d
    sp = _find(root, "AccountingSupplierParty/Party")
    if sp is not None:
        out["party_name"] = _text(sp, "PartyLegalEntity/RegistrationName") or _text(sp, "PartyName/Name")
        out["issuer_tax"] = _text(sp, "PartyTaxScheme/CompanyID")
    cp = _find(root, "AccountingCustomerParty/Party")
    if cp is not None:
        out["buyer_tax"] = _text(cp, "PartyTaxScheme/CompanyID")
    out["total"] = _d(_text(root, "LegalMonetaryTotal/PayableAmount"))
    vat = _text(root, "TaxTotal/TaxAmount")
    if vat:
        out["vat"] = _d(vat)
    return out


def embedded_xml(reader):
    try:
        att = reader.attachments
    except Exception:
        return None
    for name, contents in (att or {}).items():
        if name.lower().endswith(".xml") and contents:
            r = parse_cii(contents[0])
            if r and (r.get("number") or r.get("total")):
                return r
    return None


# ---------------------------------------------------------------- text

SEP = " .\u202f\u00a0\u2009'\u2019\u2018`"            # what separates thousands: space, no-break spaces, straight and curly apostrophes (Swiss)
AMOUNT = r"(\d{1,3}(?:[" + SEP + r"]\d{3})*[.,](?:\d{2}|[-\u2013\u2014])|\d+[.,](?:\d{2}|[-\u2013\u2014]))"


def to_amount(txt):
    t = re.sub(r"[" + SEP.replace(".", "") + r"]", "", txt)
    t = re.sub(r"([.,])[-\u2013\u2014]$", r"\g<1>00", t)          # Swiss "1'250.-" means 1250.00
    if "," in t and "." in t:
        t = t.replace(".", "").replace(",", ".") if t.rfind(",") > t.rfind(".") else t.replace(",", "")
    else:
        t = t.replace(",", ".")
    return _d(t)


def parse_text(text):
    out = {"source": "text"}
    m = re.search(r"(?:fatura(?:-recibo)?|factura|facture|invoice|rechnung|recibo|receipt)\s*(?:n\.?\s?[°ºo]?|no\.?|nr\.?|#|number|número)?\s*[:\-]?\s*"
                  r"([A-Z]{1,6}\s?[A-Z0-9]{0,8}\s?/\s?\d{1,8}|[A-Z]{0,4}[\- ]?\d{3,}[\-/]?\d*)", text, re.I)
    if m:
        out["number"] = re.sub(r"\s+", " ", m.group(1)).strip()
    m = re.search(r"\b(\d{4})-(\d{2})-(\d{2})\b", text)
    if m:
        out["doc_date"] = f"{m.group(1)}-{m.group(2)}-{m.group(3)}"
    else:
        m = re.search(r"\b(\d{1,2})[/.\-](\d{1,2})[/.\-](\d{4})\b", text)
        if m and 1 <= int(m.group(2)) <= 12 and 1 <= int(m.group(1)) <= 31:
            out["doc_date"] = f"{m.group(3)}-{int(m.group(2)):02d}-{int(m.group(1)):02d}"
    counts = {c: len(re.findall(r"\b%s\b" % c, text)) for c in ("EUR", "CHF", "USD", "GBP")}
    counts["EUR"] += text.count("\u20ac")
    counts["CHF"] += len(re.findall(r"\bFr\.|\bSFr\b", text))
    if any(counts.values()):                           # V4.2: the code most used wins, not the first one in a fixed order (a CHF invoice can mention EUR once)
        out["currency"] = max(counts, key=lambda c: (counts[c], -("EUR", "CHF", "USD", "GBP").index(c)))
    totals = []
    tot_cur = {}
    for line in text.splitlines():
        if re.search(r"total|montant|amount due|a pagar|importe|gesamt|to pay|à payer", line, re.I) and not re.search(
                r"sub\s?-?total|total (sem|sans|excl|net|s/)|base", line, re.I):
            amts = re.findall(AMOUNT, line)
            if amts:
                totals.append(to_amount(amts[-1]))
                lc = [c for c in ("CHF", "EUR", "USD", "GBP") if re.search(r"\b%s\b" % c, line)] or (["EUR"] if "\u20ac" in line else [])
                if lc and to_amount(amts[-1]):
                    tot_cur[to_amount(amts[-1])] = lc[0]
    totals = [t for t in totals if t]
    # V4.2.2: our own payment notice (billed in CHF, the original invoice in EUR): the amount due is in CHF and the line "Equivalent of the
    # total" / "Contre-valeur du total" / "Contravalor do total" is the euro value of the original invoice. The euro line is never the total.
    eqm = re.search(r"(?:equivalent|contre[\s\-]?valeur|contravalor|contra[\s\-]?valor|equivalente|gegenwert)[^\n]{0,30}?(?:total)?[^\n\d]{0,12}"
                    r"(EUR|CHF|USD|GBP)?\s*(" + AMOUNT + r")\s*(EUR|CHF|USD|GBP)?", text, re.I)
    rm = re.search(r"1\s*(EUR|CHF|USD|GBP)\s*=\s*([0-9]+[.,][0-9]{2,8})\s*(EUR|CHF|USD|GBP)", text)
    if eqm:
        ecur = (eqm.group(1) or eqm.group(3) or "EUR").upper()
        eq = to_amount(eqm.group(2))
        main = [(a, c) for a, c in tot_cur.items() if c != ecur and a != eq]
        if eq and main:
            top = max(main, key=lambda x: Decimal(x[0]))
            out["total"], out["currency"] = top[0], top[1]
            out["total_eur"] = eq
            if rm:
                out["fx_rate"] = rm.group(2).replace(",", ".")
            totals = []                                  # the total is settled
    if not totals and "total" in out:
        pass
    elif not totals:                                   # V3.11.0: a recibo verde says "Valor", "Importancia liquida" or "a receber"
        for line in text.splitlines():
            if re.search(r"\bvalor\b|import[\u00e2a]ncia|l[i\u00ed]quido|a receber|honor[\u00e1a]rios", line, re.I) and not re.search(r"iva|reten|imposto|taxa|base de|unit", line, re.I):
                amts = re.findall(AMOUNT, line)
                if amts:
                    totals.append(to_amount(amts[-1]))
        totals = [t for t in totals if t]
    if totals and "total" not in out:
        out["total"] = max(totals, key=lambda x: Decimal(x))
        if out["total"] in tot_cur:                    # the currency written on the total line is the invoice currency
            out["currency"] = tot_cur[out["total"]]
    m = re.search(r"(?:prestador(?:\s+de\s+servi[\u00e7c]os)?|emitente|issued\s+by|[\u00e9e]metteur)\s*[:\-]\s*([^\n]{3,70}?)(?:\s+(?:nif|nipc|n\.?\s?[\u00ba\u00b0o])\b.*)?$", text, re.I | re.M)
    if m:
        out["party_name"] = m.group(1).strip(" .,-")
    if re.search(r"\brecibo\s+verde\b|\brecibo\b(?!.*\bfatura\b)", text, re.I) and not re.search(r"\bfatura\b|\bfactura\b|\binvoice\b", text, re.I):
        out["doc_type"] = "receipt"
    taxes = []
    for m in re.finditer(r"(?:NIF|NIPC|N\.?\s?I\.?\s?F\.?|contribuinte|VAT(?:\s?(?:no|number|reg))?|TVA|UID|IDE|MWST)\s*(?:n\.?\s?[°ºo]?)?\s*[:.]?\s*"
                         r"((?:PT|CHE[\s\-]?)?[\d][\d\s.\-]{7,14}\d)", text, re.I):
        v = re.sub(r"[\s.]", "", m.group(1))
        if v not in taxes:
            taxes.append(v)
    if not taxes:
        for m in re.finditer(r"CHE[\s\-]?\d{3}[.\s]?\d{3}[.\s]?\d{3}", text):
            taxes.append(m.group(0))
    out["tax_candidates"] = taxes[:4]
    first = [l.strip() for l in text.splitlines() if len(l.strip()) > 3][:6]
    out["header_lines"] = first
    return out



# ---------------------------------------------------------------- property documents

def _plain(t):
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFKD", t or "") if not unicodedata.combining(c)).lower()


# Words that show what a property document is. Checked on the text without accents, in lower case.
# The title area (start of the text and the file name) counts three times as much as the rest.
PROP_SIGNS = [
    # Production Studio: the papers of a production project, in Portuguese, English and French
    ("call_sheet", r"call ?sheet|folha de servico|feuille de service|crew call|hora de chamada|plan de travail"),
    ("shotlist", r"shot ?list|lista de planos|liste des plans|decoupage technique"),
    ("release", r"\brelease\b|model release|location release|cedencia de direitos de imagem|autorizacao de (uso|utilizacao) (de|da) imagem|droit a l.image|autorisation (de|d.)(utilisation|exploitation)"),
    ("nda", r"\bnda\b|non[- ]disclosure|acordo de confidencialidade|accord de confidentialite|confidentiality agreement"),
    ("contrato", r"license and service agreement|service agreement|contrato de prestacao de servicos|contrato de producao|production agreement|contrat de prestation|\bagreement\b|\bcontrato\b"),
    ("adjudicacao", r"purchase order|nota de encomenda|bon de commande|adjudicacao|\bpo\s*(n|no|#)"),
    ("proposta", r"\bproposta\b|\bproposal\b|\bdevis\b|\borcamento\b|\bquote\b|\bquotation\b|\boffre\b"),
    ("orcamento_fornecedor", r"orcamento (de|do) aluguer|rental quote|quote for rental|devis de location"),
    ("brief", r"\bbrief(ing)?\b|moodboard|mood board|referencias visuais|cahier des charges"),
    ("guiao", r"\bguiao\b|\bscript\b|\bstoryboard\b|\btreatment\b|\btratamento\b|\bscenario\b|note d.intention"),
    ("autorizacao_local", r"licenca de filmagem|autorizacao de filmagem|filming permit|location agreement|autorisation de tournage|permis de tournage|cedencia de espaco|ocupacao (da|de) via publica"),
    ("seguro", r"\bapolice\b|insurance (policy|certificate)|certificado de seguro|police d.assurance|attestation d.assurance|seguro de (equipamento|responsabilidade)"),
    ("reserva_material", r"rental agreement|contrato de aluguer|reserva de material|confirmacao de reserva|booking confirmation|contrat de location|gear list|lista de material"),
    ("relatorio_producao", r"production report|relatorio de producao|rapport de production|daily report|relatorio diario"),
    ("backup_log", r"backup log|registo de backup|media backup|card log|checksum|md5"),
    ("notas_audio", r"audio (notes|annotations)|notas de (audio|som)|sound notes|notes son"),
    ("licenca_musica", r"music licen[cs]e|licenca de musica|licence musicale|sync licen[cs]e|artlist|epidemic sound|musicbed"),
    ("aprovacao", r"\bapproval\b|aprovacao (final|do cliente)|validation (finale|du client)|\bfeedback\b|\bcomentarios\b"),
    ("entrega", r"delivery (note|receipt|confirmation)|comprovativo de entrega|guia de entrega|bon de livraison|ficheiros finais|final files|wetransfer|frame\.io"),
    ("comprovativo", r"comprovativo de (transferencia|pagamento|operacao)|transferencia (sepa|bancaria|imediata|interbancaria)|iban (do )?(beneficiario|destino|ordenante)|ordem de transferencia|detalhe da (operacao|transferencia)|nome do beneficiario|avis de (debit|credit)|payment confirmation"),
]
_DATE = r"(\d{1,2}[/.\-]\d{1,2}[/.\-]\d{4}|\d{4}-\d{2}-\d{2})"
_MONTHS_PT = {"janeiro": 1, "fevereiro": 2, "marco": 3, "abril": 4, "maio": 5, "junho": 6, "julho": 7, "agosto": 8,
              "setembro": 9, "outubro": 10, "novembro": 11, "dezembro": 12}


def _iso(txt):
    txt = txt.strip()
    m = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", txt)
    if m:
        y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
    else:
        m = re.fullmatch(r"(\d{1,2})[/.\-](\d{1,2})[/.\-](\d{4})", txt)
        if not m:
            m2 = re.fullmatch(r"(\d{1,2}) ?de ?([a-z]+?) ?de ?(\d{4})", txt)
            if not m2 or m2.group(2) not in _MONTHS_PT:
                return ""
            d, mo, y = int(m2.group(1)), _MONTHS_PT[m2.group(2)], int(m2.group(3))
        else:
            d, mo, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
    try:
        return date(y, mo, d).isoformat()
    except ValueError:
        return ""


def _sq(pat):
    """The same pattern for text read from a scan with the spaces lost ("CADERNETAPREDIAL"): spaces become optional."""
    return pat.replace(r"\b", "").replace(r"\s*", "").replace(r"\s+", "").replace(r"[\s-]*", "-?").replace(" ", "")


def _find_date(pt, patterns, sq=False):
    for pat in patterns:
        full = pat + r"\s*[:\-]?\s*(?:a|em|de)?\s*" + r"(\d{1,2}[/.\-]\d{1,2}[/.\-]\d{4}|\d{4}-\d{2}-\d{2}|\d{1,2} de [a-z]+ de \d{4})"
        m = re.search(_sq(full) if sq else full, pt)
        if m:
            v = _iso(m.group(1))
            if v:
                return v
    return ""


# ---- payment and transfer receipts: who was paid (or who paid), how much, when. Bank receipts write the names and the
# amount after labels; the labels differ from bank to bank, so several are tried.
_TR_NAME_TO = r"(?:nome\s+do\s+)?(?:beneficiario|destinatario|benef\.?|para|a\s+favor\s+de|creditado\s+a|nome\s+do\s+destinatario)"
_TR_NAME_FROM = r"(?:nome\s+do\s+)?(?:ordenante|remetente|emissor|titular\s+da\s+conta\s+(?:de\s+)?origem|de)"
_TR_AMOUNT = r"(?:montante|valor|importancia|quantia|total)(?:\s+(?:transferido|da\s+transferencia|da\s+operacao|a\s+transferir|enviado|pago|em\s+eur|eur))?"


def read_transfer(text):
    """{'to': name of who received, 'from': name of who paid, 'amount': 123.45, 'iban_to': ...} from a receipt's text."""
    out = {}
    lines = [l.strip() for l in (text or "").splitlines() if l.strip()]
    for i, line in enumerate(lines):
        pl = _plain(line)
        for key, lab in (("to", _TR_NAME_TO), ("from", _TR_NAME_FROM)):
            if key in out:
                continue
            m = re.match(r"^(?:" + lab + r")\b\s*[:\-]?\s*(.*)$", pl)
            if not m:
                continue
            val = line[len(line) - len(m.group(1)):].strip(" :-") if m.group(1) else (lines[i + 1] if i + 1 < len(lines) else "")
            val = re.split(r"\s{2,}|\bIBAN\b|\bNIB\b|\bNIF\b|\bPT\d{2}\b", val, flags=re.I)[0].strip(" :-,.")
            if len(re.sub(r"[^A-Za-zÀ-ÿ]", "", val)) >= 3 and not re.search(r"\d{5,}", val):
                out[key] = val[:80]
        if "amount" not in out and re.match(r"^" + _TR_AMOUNT + r"\b", pl):
            nums = re.findall(r"\d{1,3}(?:[ .]\d{3})*(?:,\d{2})|\d+(?:[.,]\d{2})", line)
            if not nums and i + 1 < len(lines):
                nums = re.findall(r"\d{1,3}(?:[ .]\d{3})*(?:,\d{2})|\d+(?:[.,]\d{2})", lines[i + 1])
            if nums:
                v = to_amount(nums[0])
                if v:
                    out["amount"] = v
        if "iban_to" not in out and re.search(r"iban", pl) and re.search(_TR_NAME_TO, pl):
            m = re.search(r"\bPT\s?50(?:\s?\d){21}\b|\b[A-Z]{2}\d{2}(?:\s?[A-Z0-9]){11,30}\b", line)
            if m:
                out["iban_to"] = re.sub(r"\s", "", m.group(0))
    return out


def classify_property(text, filename="", ocr=False):
    """What kind of property document this is, with the dates and numbers that identify it.
    Returns {} when nothing points to a property document. Text read from a scan may have lost its spaces;
    then every pattern is used with optional spaces."""
    pt = _plain(text)
    sq = bool(ocr and pt.strip())
    if sq:
        pt = re.sub(r"\s+", "", pt)
    R = (lambda p: _sq(p)) if sq else (lambda p: p)
    fn = _plain(os.path.splitext(os.path.basename(filename or ""))[0]).replace("_", " ").replace("-", " ")
    head = fn + " " + pt[:900]
    scores = {}
    for key, pat in PROP_SIGNS:
        n = 3 * len(re.findall(pat, fn)) + 3 * len(re.findall(R(pat), pt[:900])) + len(re.findall(R(pat), pt[900:20000]))
        if n:
            scores[key] = scores.get(key, 0) + n
    out = {}
    if sq:
        out["ocr_squashed"] = True
    if scores:
        out["prop_type"] = max(scores, key=lambda k: (scores[k], -[x[0] for x in PROP_SIGNS].index(k)))
        out["prop_score"] = scores[out["prop_type"]]
    exp = _find_date(pt, [r"v[a]lid[oa]s? ate", r"data de validade", r"validade(?: do certificado)?", r"valido ate", r"caduca em"], sq)
    if exp:
        out["expires"] = exp
    issued = _find_date(pt, [r"data de emissao", r"emitid[oa] em", r"data do pedido", r"pedido em", r"subscrita em", r"data de registo do certificado",
                             r"\bem\b \d{1,2} de [a-z]+ de \d{4}"], sq)
    if not issued:
        # Contracts end with the place and date of signing: "Rio Maior, 15 de outubro de 2026". Otherwise the most
        # recent date in the text that is not the end of validity and not in the future.
        longs = [_iso(m.group(0)) for m in re.finditer(R(r"\d{1,2} de (?:%s) de \d{4}" % "|".join(_MONTHS_PT)), pt)]
        longs = [d for d in longs if d and d != exp]
        if longs:
            issued = longs[-1]
        else:
            today = date.today().isoformat()
            nums = [_iso(m.group(1)) for m in re.finditer(_DATE, pt)]
            nums = [d for d in nums if d and d != exp and d <= today]
            if nums:
                issued = max(nums)
    if issued:
        out["doc_date"] = issued
    m = re.search(R(r"artigo(?: matricial)?(?: urbano| rustico)?\s*(?:n\.?\s*[o\u00ba\u00b0]?\.?)?\s*[:.]?\s*([urUR]?-?\d{1,6})"), pt)
    if m:
        out["artigo"] = m.group(1)
    m = re.search(R(r"descricao(?: predial)?\s*(?:n\.?\s*[o\u00ba\u00b0]?\.?)?\s*[:.]?\s*(\d{1,6})"), pt)
    if m:
        out["descricao"] = m.group(1)
    m = re.search(R(r"(?:n\.?\s*[o\u00ba\u00b0]?\s*(?:do )?certificado|certificado n\.?\s*[o\u00ba\u00b0]?)\s*[:.]?\s*([a-z]{0,4}\d{6,}[a-z0-9]*)"), pt)
    if m:
        out["number"] = m.group(1).upper()
    m = re.search(r"([a-z]{2}-\d{4}-\d{5}-\d{6}-\d{6})", pt)     # access code of a certidão permanente
    if m and not out.get("number"):
        out["number"] = m.group(1).upper()
    return out

# ---------------------------------------------------------------- main entry

def read_document(path):
    """Returns {found: {...best values...}, sources: [...], text: bool, qr: [...]}."""
    ext = os.path.splitext(path)[1].lower()
    with open(path, "rb") as f:
        raw = f.read()
    sources, qrs, text = [], [], ""
    images = []
    page_count = 1
    if ext == ".pdf":
        try:
            from pypdf import PdfReader
            reader = PdfReader(io.BytesIO(raw))
            if reader.is_encrypted:
                reader.decrypt("")
            page_count = len(reader.pages)
            x = embedded_xml(reader)
            if x:
                sources.append(x)
            text = "\n".join((p.extract_text() or "") for p in reader.pages[:4])
        except Exception:
            pass
        images = pdf_page_images(raw)
    else:
        try:
            from PIL import Image, ImageOps
            im = ImageOps.exif_transpose(Image.open(io.BytesIO(raw))).convert("L")
            images = [im]
        except Exception:
            images = []
    for t in qr_texts_from_images(images):
        qrs.append(t)
        for parser in (parse_at_qr, parse_verifactu, parse_ticketbai, parse_swiss_qr, parse_epc_qr):
            r = parser(t)
            if r:
                sources.append(r)
                break
    ocr = False
    if len(text.strip()) < 40 and images:            # a scan: the page is a picture, read the words in it
        t2 = ocr_text(images[:2])
        if t2.strip():
            text, ocr = t2, True
    if text.strip():
        sources.append(parse_text(text))
    order = {"at_qr": 0, "es_qr": 0, "facturx": 1, "swiss_qr": 2, "epc_qr": 3, "text": 4}
    sources.sort(key=lambda r: order.get(r["source"], 9))
    found = {}
    for r in sources:
        for k, v in r.items():
            if v not in ("", None, []) and k not in found:
                found[k] = v
    if sources:
        found["source"] = sources[0]["source"]
    else:
        found["source"] = "manual"
    if found.get("doc_date"):
        try:
            date.fromisoformat(found["doc_date"])
        except ValueError:
            found.pop("doc_date")
    # Invoice or property document. A tax QR code or e-invoice data means an invoice; otherwise the words decide.
    prop = classify_property(text, path, ocr=ocr)
    found["prop"] = prop
    structured = found["source"] in ("at_qr", "es_qr", "swiss_qr", "facturx")
    inv_words = len(re.findall(r"\b(fatura|factura|facture|invoice|recibo|nota de credito|rechnung)\b", _plain(text)[:3000]))
    if structured:
        found["family"] = "invoice"
    elif prop.get("prop_score", 0) >= 2 or (prop.get("prop_type") and prop.get("prop_score", 0) > inv_words):
        found["family"] = "property"
    elif inv_words and found.get("total"):
        found["family"] = "invoice"
    else:
        found["family"] = "property"          # a scan without text: most of what is scanned here is property paperwork
    page_types = []
    if ext == ".pdf" and 2 <= page_count <= 12 and not structured:
        page_types = pages_by_title(raw, page_count)
    return {"found": found, "sources": [r["source"] for r in sources], "has_text": bool(text.strip()), "qr": qrs, "pages": page_count,
            "text": text[:20000], "ocr": ocr, "page_types": page_types}


def pdf_text(path, max_pages=30):
    """The words of a PDF, for searching. Scans without text give nothing."""
    if not path.lower().endswith(".pdf"):
        return ""
    try:
        from pypdf import PdfReader
        reader = PdfReader(path)
        if reader.is_encrypted:
            reader.decrypt("")
        return "\n".join((p.extract_text() or "") for p in reader.pages[:max_pages])[:60000]
    except Exception:
        return ""


# ---------------------------------------------------------------- reading scans (OCR)
_OCR = {"engine": None, "failed": False}
_OCR_LOCK = threading.Lock()


def ocr_text(images):
    """The words on scanned pages, read by the text recognition built into the program. '' when it is not available."""
    if _OCR["failed"]:
        return ""
    try:
        import numpy as np
        with _OCR_LOCK:
            if _OCR["engine"] is None:
                from rapidocr_onnxruntime import RapidOCR
                _OCR["engine"] = RapidOCR()
            out = []
            for im in images:
                im = im.convert("RGB")
                k = 1800 / max(im.size)
                if k < 1:
                    im = im.resize((int(im.size[0] * k), int(im.size[1] * k)))
                out.append("\n".join(_ocr_lines(_OCR["engine"](np.array(im)))))
            return "\n".join(out)
    except Exception as e:
        print("OCR not available:", repr(e), flush=True)
        _OCR["failed"] = True
        return ""



# Documents that start with their own title page; only these split a scan in several documents.
TITLE_TYPES = {"imt_is", "licenca_obras", "contrato_empreitada", "orcamento_obra", "registo_al", "contrato_trespasse", "promessa_trespasse", "licenca_atividade", "caderneta", "certidao_permanente", "certificado_energetico", "licenca_utilizacao", "ficha_tecnica", "cpcv", "contrato_mediacao",
               "contrato_arrendamento", "escritura", "condominio", "distrate", "imi", "procuracao", "habilitacao", "id_owner"}


def pages_by_title(raw, n):
    """For a PDF of a few pages: the kind of document each page starts, read from the title at its top (None: no title,
    a page that continues the one before). Several titles in one file mean several documents scanned together."""
    out = []
    try:
        from pypdf import PdfReader
        reader = PdfReader(io.BytesIO(raw))
        texts = [(reader.pages[i].extract_text() or "") for i in range(n)]
    except Exception:
        texts = [""] * n
    for i in range(n):
        t, ocr = texts[i], False
        if len(t.strip()) < 40:
            imgs = pdf_page_images_at(raw, i)
            t, ocr = ocr_text(imgs) if imgs else "", True
        top = "\n".join(t.strip().splitlines()[:2])          # the title area
        c = classify_property(top, "", ocr=ocr) if top else {}
        out.append(c.get("prop_type") if c.get("prop_score", 0) >= 3 and c.get("prop_type") in TITLE_TYPES else None)
    return out


def pdf_page_images_at(raw, i, dpi=200):
    try:
        import pypdfium2 as pdfium
        with PDF_LOCK:
            pdf = pdfium.PdfDocument(raw)
            try:
                bm = pdf[i].render(scale=dpi / 72)
                im = bm.to_pil().convert("RGB")
                bm.close()
            finally:
                pdf.close()
        return [im]
    except Exception:
        return []


def split_groups(page_types):
    """Consecutive pages that belong together: a page with its own title starts a new document."""
    groups, cur = [], None
    for i, k in enumerate(page_types):
        if not groups or (k and k != cur):
            groups.append([i])
            cur = k or cur
        else:
            groups[-1].append(i)
    return groups if len([g for g in groups]) > 1 and len({k for k in page_types if k}) > 1 else []



def _ocr_lines(res):
    """The recognised lines, whatever shape the engine version returns: (boxes, time) or an object with txts."""
    if isinstance(res, tuple):
        res = res[0]
    if hasattr(res, "txts"):
        return [str(x) for x in (res.txts or [])]
    out = []
    for r in res or []:
        if isinstance(r, (list, tuple)) and len(r) > 1:
            out.append(str(r[1][0] if isinstance(r[1], (list, tuple)) else r[1]))
    return out


def ocr_status():
    """'ok' when scans can be read on this computer, otherwise the reason."""
    if _OCR["engine"] is not None:
        return "ok"
    if _OCR["failed"]:
        return "failed"
    if _OCR.get("status"):                      # V4.2.3: answered once. A failed import is tried again on every screen update and takes seconds on Windows.
        return _OCR["status"]
    try:
        import importlib.util
        _OCR["status"] = "ok" if importlib.util.find_spec("rapidocr_onnxruntime") else "missing: ModuleNotFoundError"
    except Exception as e:
        _OCR["status"] = "missing: " + type(e).__name__
    return _OCR["status"]
