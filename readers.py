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


def pdf_embedded_images(raw, max_pages=3):
    """Without PDFium: the pictures inside the PDF (a scan or a photo is one big picture per page)."""
    imgs = []
    try:
        from pypdf import PdfReader
        from PIL import Image
        rd = PdfReader(io.BytesIO(raw))
        if rd.is_encrypted:
            rd.decrypt("")
        n = len(rd.pages)
        idx = list(range(min(n, max_pages - 1)))
        if n - 1 not in idx:
            idx.append(n - 1)
        for i in idx:
            try:
                for im in rd.pages[i].images[:4]:
                    try:
                        imgs.append(Image.open(io.BytesIO(im.data)).convert("L"))
                    except Exception:
                        continue
            except Exception:
                continue
    except Exception:
        pass
    return imgs


def pdf_page_images(raw, max_pages=3, dpi=220):
    try:
        import pypdfium2 as pdfium
    except ImportError:
        return pdf_embedded_images(raw, max_pages)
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
        return pdf_embedded_images(raw, max_pages)
    return imgs or pdf_embedded_images(raw, max_pages)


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
    for code in ("EUR", "CHF", "USD", "GBP"):
        if re.search(r"\b%s\b" % code, text):
            out["currency"] = code
            break
    else:
        if "€" in text:
            out["currency"] = "EUR"
    totals = []
    for line in text.splitlines():
        if re.search(r"total|montant|amount due|a pagar|importe|gesamt|to pay|à payer", line, re.I) and not re.search(
                r"sub\s?-?total|total (sem|sans|excl|net|s/)|base", line, re.I):
            amts = re.findall(AMOUNT, line)
            if amts:
                totals.append(to_amount(amts[-1]))
    totals = [t for t in totals if t]
    if totals:
        out["total"] = max(totals, key=lambda x: Decimal(x))
    taxes = []
    for m in re.finditer(r"(?:NIF|NIPC|N\.?\s?I\.?\s?F\.?|contribuinte|VAT(?:\s?(?:no|number|reg))?|TVA|UID|IDE|MWST)\s*(?:n\.?\s?[°ºo]?)?\s*[:.]?\s*"
                         r"((?:PT|CHE[\s\-]?)?[\d][\d\s.\-]{7,14}\d)", text, re.I):
        v = re.sub(r"[\s.]", "", m.group(1))
        if v not in taxes:
            taxes.append(v)
    if not taxes:
        for m in re.finditer(r"CHE[\s\-]?\d{3}[.\s]?\d{3}[.\s]?\d{3}", text):
            taxes.append(m.group(0))
    m = re.search(r"ATCUD\s*[:\-]?\s*([A-Z0-9]{1,16}\s?-\s?\d{1,10})", text, re.I)
    if m:
        out["atcud"] = re.sub(r"\s", "", m.group(1)).upper()
    out["tax_candidates"] = taxes[:4]
    first = [l.strip() for l in text.splitlines() if len(l.strip()) > 3][:6]
    out["header_lines"] = first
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
    if len(text.strip()) < 40 and images:            # a scan or a photo: the page is a picture, read the words in it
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
    return {"found": found, "sources": [r["source"] for r in sources], "has_text": bool(text.strip()), "qr": qrs, "pages": page_count, "ocr": ocr, "text": text[:8000]}


# ---------------------------------------------------------------- reading scans and photos (OCR)
_OCR = {"engine": None, "failed": False}
_OCR_LOCK = threading.Lock()

try:                                   # iPhone photos (HEIC) open like any other picture
    from pillow_heif import register_heif_opener
    register_heif_opener()
    HEIC_OK = True
except Exception:
    HEIC_OK = False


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
    """'ok' when scans can be read on this computer, 'failed' when the engine broke, 'missing' when it is not in this build."""
    if _OCR["engine"] is not None:
        return "ok"
    if _OCR["failed"]:
        return "failed"
    try:
        import rapidocr_onnxruntime  # noqa: F401
        return "ok"
    except Exception:
        return "missing"


# ---------------------------------------------------------------- what kind of document is it
_PAY_WORDS = ("comprovativo de transferencia", "comprovativo de pagamento", "transferencia efetuada", "transferencia bancaria", "ordem de transferencia", "ordem de pagamento",
              "payment confirmation", "transfer receipt", "proof of payment", "payment receipt", "bank transfer", "credit transfer", "virement", "ordre de virement", "avis de paiement",
              "uberweisung", "zahlungsbestatigung", "mb way", "multibanco", "sepa credit", "beneficiario", "beneficiary", "ordenante")
_QUOTE_WORDS = ("orcamento", "proposta comercial", "proposta de", "quotation", "quote", "devis", "estimate", "offre de prix", "proposal", "cotizacion", "presupuesto")
_CONTRACT_WORDS = ("contrato", "contract", "contrat", "acordo", "agreement", "licenca", "license", "licence", "termo de", "autorizacao de uso", "cessao de direitos",
                   "model release", "image release", "autorizacao de imagem", "release form", "call sheet", "folha de servico", "shotlist", "guiao", "script", "nda", "termos e condicoes")
_INV_WORDS = ("fatura", "factura", "facture", "invoice", "rechnung", "recibo", "receipt", "nota de credito", "ticket")


_BEN = r"(?:nome\s+do\s+benefici[aá]rio|benefici[aá]rio|destinat[aá]rio|beneficiary|payee|b[eé]n[eé]ficiaire|empf[aä]nger)"
_ORD = r"(?:nome\s+do\s+ordenante|ordenante|pagador|payer|ordering\s+party|donneur\s+d.ordre|auftraggeber)"


def parse_transfer(text, our_name=""):
    """A bank transfer receipt: who was paid (or who paid us), how much, which way. {} when nothing is found."""
    def grab(keys):
        m = re.search(keys + r"\s*[:\-]?\s*\n?\s*([^\n:]{3,80})", text, re.I)
        if not m:
            return ""
        v = re.sub(r"\s+", " ", m.group(m.lastindex)).strip(" .,-")
        return "" if re.match(r"^(iban|nib|conta|account|n[uú]mero|data|montante|valor)\b", v, re.I) else v
    ben, org = grab(_BEN), grab(_ORD)
    out = {}
    def toks(x):
        return {w for w in re.findall(r"[a-z0-9]{3,}", _plain(x)) if w not in ("lda", "unipessoal", "sociedade", "sociedad")}
    ours = toks(our_name)
    recv = bool(ours and ben and len(ours & toks(ben)) >= max(1, min(len(ours), len(toks(ben))) // 2 + (0 if len(ours) < 2 else 0)))
    if recv and org:
        out.update(transfer_name=org, direction="income")
    elif ben:
        out.update(transfer_name=ben, direction="expense")
    elif org:
        out.update(transfer_name=org, direction="income")
    for line in text.splitlines():
        if re.search(r"montante|valor|amount|montant|betrag|importe", line, re.I):
            a = re.findall(AMOUNT, line)
            if a:
                out["transfer_amount"] = to_amount(a[-1])
                break
    return out


def classify_kind(text, found):
    """('invoice' | 'payment' | 'project', subtype). A tax QR code or e-invoice data always means an invoice; otherwise the words decide."""
    if (found or {}).get("source") in ("at_qr", "es_qr", "facturx", "swiss_qr"):
        return "invoice", ""
    t = _plain(text or "")[:6000]
    pay = sum(1 for w in _PAY_WORDS if w in t)
    inv = sum(1 for w in _INV_WORDS if w in t)
    quote = sum(1 for w in _QUOTE_WORDS if w in t)
    con = sum(1 for w in _CONTRACT_WORDS if w in t)
    has_number = bool((found or {}).get("number"))
    if pay >= 2 or (pay >= 1 and not has_number and inv == 0):
        return "payment", ""
    if con >= 1 and con >= quote and not (has_number and (found or {}).get("total")):
        return "project", "contract"
    if quote >= 1 and not (has_number and inv):
        return "project", "quote"
    return "invoice", ""


def _plain(t):
    """Lower case without accents, so words match however they are typed."""
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFKD", str(t or "").lower()) if not unicodedata.combining(c))
