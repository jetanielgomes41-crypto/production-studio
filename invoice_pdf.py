"""Invoice / payment notice PDF in any currency. Optional Swiss QR-bill. Fonts are bundled (Carlito, OFL)."""
import io
import os
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import simpleSplit
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

BASE = os.environ.get("PS_RES") or os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(BASE, "static", "fonts")
LOGO = os.path.join(BASE, "static", "logo.png")      # app.py points this at the user's logo

_DEFAULT_FONTS = {"Body": "Carlito-Regular.ttf", "BodyB": "Carlito-Bold.ttf", "BodyI": "Carlito-Italic.ttf", "Title": "Carlito-Bold.ttf", "Sub": "Carlito-Bold.ttf"}


F_TITLE, F_SUB = "BodyB", "BodyB"


def set_fonts(choice=None):
    """choice = {"Body": path, "BodyB": path, "BodyI": path, "Title": path, "Sub": path}. Anything missing or broken falls back to Carlito.
    Roles that use the same file share one registered font, because the PDF cannot hold the same font twice."""
    global F_TITLE, F_SUB
    choice = choice or {}
    done, alias = {}, {}
    for name, file in _DEFAULT_FONTS.items():
        path = choice.get(name) or os.path.join(FONTS, file)
        try:
            font = TTFont(name, path)
        except Exception:
            path = os.path.join(FONTS, file)
            font = TTFont(name, path)
        if path in done:
            alias[name] = done[path]
            continue
        done[path] = name; alias[name] = name
        pdfmetrics._fonts[name] = font          # registerFont keeps the first font of a name, so the entry is replaced directly
    F_TITLE, F_SUB = alias["Title"], alias["Sub"]


set_fonts()

W, H = A4
ML, MR = 54, W - 54
GREY = (0.72, 0.72, 0.72)
PAYMENT_TOP = 105 * 72 / 25.4

MONTHS = {
    "fr": ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"],
    "en": ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"],
    "pt": ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"],
    "es": ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"],
}
LABELS = {
    "en": dict(notice_title="PAYMENT NOTICE", notice_text="This is a payment notice, not an invoice. The original invoice is attached after this page.", vatword="VAT", title="INVOICE", ref="Reference", date="Date", due="Due date", provider="From", client="Bill to", uid="Reg. no.", vat="VAT no.", taxid="Tax ID",
               detail="Details", desc="Description", amount="Amount", subtotal="Subtotal", total="TOTAL DUE", taxnote="Tax note",
               original="Original invoice no.", rate="Exchange rate of", equiv="Equivalent of the total", pay="Payment details",
               holder="Account holder", bank="Bank", iban="IBAN / account", bic="BIC / SWIFT", payref="Payment reference", epc="Scan with your banking app (SEPA transfer, EUR)", epc_h="Pay by QR code", epc_w="Scan this code with your banking app. It fills in the SEPA transfer for you. This works only if your bank supports QR scanning, otherwise use the IBAN above.", link="Pay online", src="Reference rate: European Central Bank"),
    "fr": dict(notice_title="AVIS DE PAIEMENT", notice_text="Ceci est un avis de paiement, pas une facture. La facture d'origine suit cette page.", vatword="TVA", title="FACTURE", ref="Référence", date="Date", due="Échéance", provider="Prestataire", client="Client", uid="N° IDE", vat="N° TVA", taxid="N° fiscal",
               detail="Détail", desc="Description", amount="Montant", subtotal="Sous-total", total="TOTAL À PAYER", taxnote="Mention fiscale",
               original="Facture d'origine n°", rate="Taux du", equiv="Contre-valeur du total", pay="Coordonnées de paiement",
               holder="Titulaire", bank="Banque", iban="IBAN / compte", bic="BIC / SWIFT", payref="Référence de paiement", epc="À scanner avec votre application bancaire (virement SEPA, EUR)", epc_h="Payer par code QR", epc_w="Scannez ce code avec votre application bancaire. Il remplit le virement SEPA pour vous. Cela fonctionne uniquement si votre banque accepte le scan de QR, sinon utilisez l'IBAN ci-dessus.", link="Payer en ligne", src="Taux de référence : Banque centrale européenne"),
    "pt": dict(notice_title="AVISO DE PAGAMENTO", notice_text="Este documento é um aviso de pagamento, não uma fatura. A fatura original segue em anexo após esta página.", vatword="IVA", title="FATURA", ref="Referência", date="Data", due="Vencimento", provider="Prestador", client="Cliente", uid="N.º registo", vat="N.º IVA", taxid="NIF",
               detail="Detalhe", desc="Descrição", amount="Montante", subtotal="Subtotal", total="TOTAL A PAGAR", taxnote="Nota fiscal",
               original="Fatura de origem n.º", rate="Taxa de", equiv="Contravalor do total", pay="Dados de pagamento",
               holder="Titular", bank="Banco", iban="IBAN / conta", bic="BIC / SWIFT", payref="Referência de pagamento", epc="Ler com a app do banco (transferência SEPA, EUR)", epc_h="Pagar com código QR", epc_w="Leia este código com a app do seu banco. Preenche a transferência SEPA por si. Só funciona se o seu banco aceitar leitura de QR, caso contrário use o IBAN acima.", link="Pagar online", src="Taxa de referência: Banco Central Europeu"),
    "es": dict(notice_title="AVISO DE PAGO", notice_text="Este documento es un aviso de pago, no una factura. La factura original se adjunta tras esta página.", vatword="IVA", title="FACTURA", ref="Referencia", date="Fecha", due="Vencimiento", provider="Emisor", client="Cliente", uid="N.º registro", vat="N.º IVA", taxid="NIF",
               detail="Detalle", desc="Descripción", amount="Importe", subtotal="Subtotal", total="TOTAL A PAGAR", taxnote="Nota fiscal",
               original="Factura de origen n.º", rate="Tipo del", equiv="Contravalor del total", pay="Datos de pago",
               holder="Titular", bank="Banco", iban="IBAN / cuenta", bic="BIC / SWIFT", payref="Referencia de pago", epc="Escanee con su app bancaria (transferencia SEPA, EUR)", epc_h="Pagar con código QR", epc_w="Escanee este código con su app bancaria. Rellena la transferencia SEPA por usted. Solo funciona si su banco admite el escaneo de QR, de lo contrario use el IBAN anterior.", link="Pagar en línea", src="Tipo de referencia: Banco Central Europeo"),
}
COUNTRIES = {"CH": "Switzerland", "PT": "Portugal", "FR": "France", "DE": "Germany", "IT": "Italy", "ES": "Spain", "GB": "United Kingdom", "US": "United States",
             "LI": "Liechtenstein", "BE": "Belgium", "NL": "Netherlands", "LU": "Luxembourg", "AT": "Austria"}


def d2(x):
    return Decimal(str(x).replace(",", ".")).quantize(Decimal("0.01"), ROUND_HALF_UP)


def fm(x, lang):
    s = f"{abs(x):,.2f}"
    if lang in ("pt", "es"):
        return s.replace(",", "X").replace(".", ",").replace("X", ".")
    if lang == "fr":
        return s.replace(",", " ").replace(".", ",")
    return s


def fdate(iso, lang):
    d = date.fromisoformat(iso)
    day = "1er" if (lang == "fr" and d.day == 1) else str(d.day)
    return f"{day} {MONTHS[lang][d.month - 1]} {d.year}"


def hexrgb(h, default):
    h = (h or default).lstrip("#")
    try:
        return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    except ValueError:
        return hexrgb(default, default)


def epc_payload(name, iban, bic, amount, info):
    """The EPC (SEPA) QR text: version 002, UTF-8, credit transfer. One wrong line and banking apps refuse it, so the format is fixed."""
    iban = "".join(str(iban).split()).upper()
    amt = Decimal(str(amount)).quantize(Decimal("0.01"), ROUND_HALF_UP)
    lines = ["BCD", "002", "1", "SCT", "".join(str(bic or "").split()).upper(), str(name or "").strip()[:70], iban, "EUR" + format(amt, "f"), "", "", str(info or "").strip()[:140]]
    return "\n".join(lines)


def qr_png(text, scale=6, border=1):
    import segno
    b = io.BytesIO()
    segno.make(text, error="m").save(b, kind="png", scale=scale, border=border)
    return b.getvalue()


def build_invoice(data, s, out_path):
    lang = data["lang"] if data.get("lang") in LABELS else "en"
    L = LABELS[lang]
    cur = (data.get("currency") or "EUR").upper()
    ACC, DARK = hexrgb(s.get("color_accent"), "FF0000"), hexrgb(s.get("color_dark"), "111111")
    client = data["client"]
    items = [(i["desc"], d2(i["amount"])) for i in data["items"]]
    taxes = [(t["label"], d2(t["amount"])) for t in data.get("tax_lines", []) if str(t.get("label", "")).strip()]
    sub = sum((a for _, a in items), Decimal("0"))
    total = sub + sum((a for _, a in taxes), Decimal("0"))
    if total <= 0:
        raise ValueError("The total must be greater than zero.")
    rate = Decimal(str(data["rate"])) if str(data.get("rate", "")).strip() else None
    ref_cur = (data.get("ref_currency") or "").upper()
    eq = (total * rate).quantize(Decimal("0.01"), ROUND_HALF_UP) if rate else None

    c = canvas.Canvas(out_path, pagesize=A4)
    c.setTitle(data["number"])
    c.setAuthor(s.get("company_legal", ""))
    top = lambda t: H - t

    # invoice stationery (V4.7.9, as in the brand picture): a dot grid at the top right and one thin red line down the right side (not in the QR-bill zone)
    try:
        import docs_build as db
        from reportlab.lib.utils import ImageReader
        m = db.brand_mask("dots.png")
        if m is not None and s.get("ui_pattern", True) is not False:
            w = 300.0; hh = w * m.size[1] / m.size[0]
            c.drawImage(ImageReader(io.BytesIO(db.tint_png(m, "4D4D4D", 0.6, width=900))), W - w + 20, H - hh * 0.66, width=w, height=hh, mask="auto")
        c.setFillColorRGB(*ACC)
        low = PAYMENT_TOP if data.get("qr") else 0
        c.rect(W - 27, low, 2.4, H - low, stroke=0, fill=1)
    except Exception:
        pass

    # header: a white pad behind the address block keeps the dot grid off the text (V4.7.9)
    hl = [x for x in s.get("header_lines", []) if x.strip()]
    hr = [x for x in s.get("header_red_lines", []) if x.strip()]
    if hl or hr:
        from reportlab.pdfbase.pdfmetrics import stringWidth
        wmax = max([stringWidth(x, "Body", 9.0) for x in hl] + [stringWidth(x, "BodyB", 9.0) for x in hr])
        n = len(hl) + len(hr)
        c.setFillColorRGB(1, 1, 1)
        c.rect(MR - wmax - 16, top(33 + 11 * (n - 1) + 12), wmax + 30, 11 * n + 18, stroke=0, fill=1)
    if os.path.exists(LOGO):
        c.drawImage(LOGO, ML, top(28 + 36), width=170, height=36, mask="auto", preserveAspectRatio=True, anchor="sw")
    c.setFillColorRGB(0, 0, 0)
    c.setFont("Body", 9.0)
    y = 33
    for line in [x for x in s.get("header_lines", []) if x.strip()]:
        c.drawRightString(MR, top(y), line)
        y += 11
    c.setFillColorRGB(*ACC)
    c.setFont("BodyB", 9.0)
    for line in [x for x in s.get("header_red_lines", []) if x.strip()]:
        c.drawRightString(MR, top(y), line)
        y += 11

    # title and reference line
    c.setFillColorRGB(0, 0, 0)
    c.setFont(F_TITLE, 26)
    c.drawString(ML, top(108), (data.get("doc_title") or (L["notice_title"] if data.get("kind") == "notice" else L["title"])).upper())
    x = ML
    for font, text in [("BodyB", L["ref"] + " : "), ("Body", data["number"] + "   |   "),
                       ("BodyB", L["date"] + " : "), ("Body", fdate(data["date"], lang) + "   |   "),
                       ("BodyB", L["due"] + " : "), ("Body", fdate(data["due"], lang))]:
        c.setFont(font, 10)
        c.drawString(x, top(130), text)
        x += pdfmetrics.stringWidth(text, font, 10)

    if data.get("kind") == "notice":
        c.setFont("BodyI", 9)
        c.setFillColorRGB(0.3, 0.3, 0.3)
        c.drawString(ML, top(145), L["notice_text"])
        c.setFillColorRGB(0, 0, 0)
    # provider and client
    ty = 170
    c.setFont(F_SUB, 11)
    c.drawString(ML, top(ty), L["provider"])
    c.drawString(310, top(ty), L["client"])
    left = [("BodyB", s.get("company_legal", ""))]
    for ln in simpleSplit(s.get("legal_address", ""), "Body", 10, 230):
        left.append(("Body", ln))
    if s.get("tax_id"):
        left.append(("Body", f"{L['taxid']} : {s['tax_id']}"))
    right = [("BodyB", t) for t in simpleSplit(client["name"], "BodyB", 10, MR - 310)]
    street = (client.get("street", "") + " " + client.get("house_num", "")).strip()
    if street:
        right.append(("Body", street))
    right.append(("Body", f"{client['pcode']} {client['city']}, {COUNTRIES.get(client['country'], client['country'])}"))
    if client.get("uid"):
        right.append(("Body", f"{L['uid']} : {client['uid']}"))
    if client.get("vat"):
        right.append(("Body", f"{L['vat']} : {client['vat']}"))
    for col_x, col in ((ML, left), (310, right)):
        yy = ty + 17
        for font, text in col:
            c.setFont(font, 10)
            c.drawString(col_x, top(yy), text)
            yy += 13
    y = ty + 17 + 13 * max(len(left), len(right)) + 18

    # items
    c.setFont(F_SUB, 11)
    c.drawString(ML, top(y), L["detail"])
    y += 9
    c.setFillColorRGB(0, 0, 0)
    c.setFont("BodyB", 10)
    c.drawString(ML, top(y + 15.5), L["desc"])
    c.drawRightString(MR, top(y + 15.5), f"{L['amount']} ({cur})")
    c.setStrokeColorRGB(0, 0, 0)
    c.setLineWidth(0.9)
    c.line(ML, top(y + 23), MR, top(y + 23))
    y += 23

    def row(desc, amt, bold=False):
        nonlocal y
        lines = simpleSplit(desc, "BodyB" if bold else "Body", 10, 360)
        h = max(24, len(lines) * 12 + 12)
        c.setFont("BodyB" if bold else "Body", 10)
        for i, ln in enumerate(lines):
            c.drawString(ML, top(y + 6 + 10 + i * 12) if h > 24 else top(y + h / 2 + 3.5), ln)
        c.drawRightString(MR, top(y + h / 2 + 3.5), ("– " if amt < 0 else "") + fm(amt, lang))
        y += h
        c.setStrokeColorRGB(0.72, 0.72, 0.72)
        c.setLineWidth(0.5)
        c.line(ML, top(y), MR, top(y))

    for desc, amt in items:
        row(desc, amt)
    if taxes:
        row(L["subtotal"], sub, bold=True)
        for label, amt in taxes:
            row(label, amt)
    c.setStrokeColorRGB(0, 0, 0)
    c.setLineWidth(0.9)
    c.line(ML, top(y + 2), MR, top(y + 2))
    c.setFont("BodyB", 13)
    c.drawString(ML, top(y + 22), (data.get("total_label") or L["total"]))
    c.drawRightString(MR, top(y + 22), f"{cur} {fm(total, lang)}")
    y += 30

    for txt, font in ((data.get("note"), "BodyI"),):
        if txt:
            c.setFont(font, 10)
            y += 12
            for ln in simpleSplit(txt, font, 10, MR - ML):
                c.drawString(ML, top(y), ln)
                y += 12.5
    if data.get("tax_note"):
        y += 14
        c.setFont("BodyB", 9)
        c.drawString(ML, top(y), L["taxnote"])
        c.setFont("Body", 9.5)
        for ln in simpleSplit(data["tax_note"], "Body", 9.5, MR - 150):
            c.drawString(150, top(y), ln)
            y += 11.5
    y += 16

    # original invoice and rate
    if data.get("original_no") or eq:
        rows = []
        if data.get("original_no"):
            rows.append((L["original"], data["original_no"]))
        if eq:
            rows.append((f"{L['rate']} {fdate(data['rate_date'], lang)}", f"1 {cur} = {rate} {ref_cur}"))
            rows.append((L["equiv"], f"{ref_cur} {fm(eq, lang)}"))
        for label, value in rows:
            c.setFillColorRGB(0, 0, 0)
            c.setFont("BodyB", 9)
            c.drawString(ML, top(y), label)
            c.setFont("Body", 10)
            c.drawString(256, top(y), value)
            c.setStrokeColorRGB(0.72, 0.72, 0.72)
            c.setLineWidth(0.5)
            c.line(ML, top(y + 5), MR, top(y + 5))
            y += 20
        if eq:
            c.setFont("BodyI", 8)
            c.setFillColorRGB(0.4, 0.4, 0.4)
            c.drawString(256, top(y - 4), L["src"])
            c.setFillColorRGB(0, 0, 0)
            y += 10

    qr = bool(data.get("qr"))
    if qr and cur not in ("CHF", "EUR"):
        raise ValueError("The Swiss QR-bill works only in CHF or EUR.")
    if not qr:
        pay = [(L["holder"], s.get("account_holder") or s.get("company_legal", "")), (L["bank"], s.get("bank_name", "")),
               (L["iban"], s.get("iban", "")), (L["bic"], s.get("bic", "")), (L["payref"], data.get("payment_ref") or data["number"])]
        pay = [(a, b) for a, b in pay if str(b).strip()]
        if s.get("iban") or s.get("bank_name"):
            y += 8
            c.setFont(F_SUB, 11)
            c.drawString(ML, top(y), L["pay"])
            y += 8
            c.setStrokeColorRGB(*ACC)
            c.setLineWidth(0.6)
            c.line(ML, top(y), MR, top(y))
            y += 14
            for a, b in pay:
                c.setFont("BodyB", 9)
                c.drawString(ML, top(y), a)
                c.setFont("Body", 10)
                c.drawString(172, top(y), str(b))
                y += 14
            for ln in simpleSplit(s.get("payment_note", ""), "BodyI", 9.5, MR - ML):
                c.setFont("BodyI", 9.5)
                c.drawString(ML, top(y), ln)
                y += 12
        # payment QR codes beside the text: SEPA transfer for euro notices, payment link when one is set
        from reportlab.lib.utils import ImageReader
        qrs = []
        if cur == "EUR" and s.get("iban") and s.get("epc_qr", True) and data.get("epc", True) is not False:
            qrs.append(("EUR " + fm(total, lang) + "|" + L["epc"], epc_payload(s.get("account_holder") or s.get("company_legal", ""), s.get("iban"), s.get("bic"), total, data.get("payment_ref") or data["number"])))
        elif cur != "EUR" and ref_cur == "EUR" and eq and s.get("iban") and s.get("epc_qr", True) and data.get("epc", True) is not False:
            # V4.7.6: the invoice is in another currency, the original is in euro: the SEPA QR carries the euro amount of the original
            qrs.append(("EUR " + fm(eq, lang) + "|" + L["epc"], epc_payload(s.get("account_holder") or s.get("company_legal", ""), s.get("iban"), s.get("bic"), eq, data.get("payment_ref") or data["number"])))
        if str(s.get("pay_link", "")).strip():
            qrs.append(((s.get("pay_link_label") or L["link"]), str(s["pay_link"]).strip()))
        other = [ln for ln in str(s.get("pay_note_other", "")).splitlines() if ln.strip()] if not s.get("iban") or cur != "EUR" else []
        if other:
            y += 6
            for t in other:
                for ln in simpleSplit(t, "Body", 10, MR - ML):
                    c.setFont("Body", 10)
                    c.drawString(ML, top(y), ln)
                    y += 12.5
        if qrs:
            size = 128
            y += 12
            if y + size + 24 > H - 40:
                raise ValueError("Too many lines for one page. Shorten the descriptions or the notes.")
            x = ML
            for label, text in qrs:
                c.drawImage(ImageReader(io.BytesIO(qr_png(text))), x, top(y + size), width=size, height=size)
                tx = x + size + 12
                if "|" in label:                       # SEPA QR: heading, amount, then the warning
                    amt, _ = label.split("|", 1)
                    c.setFillColorRGB(*ACC); c.setFont("BodyB", 12)
                    c.drawString(tx, top(y + 16), L["epc_h"])
                    c.setFillColorRGB(0, 0, 0); c.setFont("BodyB", 11)
                    c.drawString(tx, top(y + 32), amt)
                    c.setFont("Body", 9.5)
                    for i, ln in enumerate(simpleSplit(L["epc_w"], "Body", 9.5, 215)[:7]):
                        c.drawString(tx, top(y + 48 + i * 12), ln)
                else:
                    c.setFillColorRGB(0, 0, 0); c.setFont("Body", 9)
                    for i, ln in enumerate(simpleSplit(label, "Body", 9, 150)[:3]):
                        c.drawString(tx, top(y + 14 + i * 11), ln)
                x += size + 245
            y += size + 6
    limit = H - (PAYMENT_TOP if qr else 40) - 8
    if y > limit:
        raise ValueError("Too many lines for one page. Shorten the descriptions or the notes.")

    if qr:
        from qrbill import QRBill
        from reportlab.graphics import renderPDF
        from svglib.svglib import svg2rlg
        debtor = {"name": client["name"], "street": client.get("street", ""), "house_num": client.get("house_num", ""),
                  "pcode": client["pcode"], "city": client["city"], "country": client["country"]}
        try:
            bill = QRBill(
                account=s["swiss_iban"].replace(" ", ""),
                creditor={"name": s.get("swiss_holder") or s.get("company_legal", ""), "street": s.get("creditor_street", ""),
                          "house_num": s.get("creditor_house_num", ""), "pcode": s.get("creditor_pcode", ""),
                          "city": s.get("creditor_city", ""), "country": s.get("creditor_country", "CH")},
                amount=f"{total:.2f}", currency=cur, debtor=debtor,
                additional_information=(data.get("payment_ref") or data["number"])[:140],
                language=lang if lang in ("en", "fr") else "en")
            buf = io.StringIO()
            bill.as_svg(buf)
        except Exception as e:
            raise ValueError(f"The QR-bill could not be made: {e}")
        drawing = svg2rlg(io.BytesIO(buf.getvalue().encode("utf-8")))
        sc = W / drawing.width
        drawing.scale(sc, sc)
        drawing.width *= sc
        drawing.height *= sc
        renderPDF.draw(drawing, c, 0, -1 * 72 / 25.4)
    if not qr:                                    # V4.7.9: the website bottom left, as in the brand picture
        web = next((x.strip() for x in list(s.get("header_red_lines", [])) + list(s.get("header_lines", [])) if "www." in x.lower() or x.strip().lower().startswith("http")), "")
        if web:
            c.setFillColorRGB(*ACC)
            c.setFont("BodyB", 9)
            c.drawString(ML, 34, web)
    c.showPage()
    c.save()
    return {"total": str(total), "eq": str(eq) if eq else ""}


def proposal_pdf(d, s, logo, out_path):
    """V3.11.0: the proposal as a PDF to send (same texts and prices as the Word file)."""
    from decimal import Decimal as _D
    from xml.sax.saxutils import escape
    from reportlab.lib import colors
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, KeepTogether
    import docs_build as db
    from reportlab.lib.fonts import addMapping
    for nm in ("Body", "BodyB", "BodyI", "Title", "Sub"):      # platypus finds a font through its family mapping
        for b_ in (0, 1):
            for i_ in (0, 1):
                addMapping(nm, b_, i_, nm)
    lang = d.get("lang") if d.get("lang") in ("pt", "fr", "en", "es") else "en"
    T = db.PROP_T.get(lang, db.PROP_T["en"])
    cur = (d.get("currency") or "EUR").strip().upper()
    ACC, DARK = hexrgb(s.get("color_accent"), "FF0000"), hexrgb(s.get("color_dark"), "111111")
    acc, dark = colors.Color(*ACC), colors.Color(*DARK)
    base = ParagraphStyle("b", fontName="Body", fontSize=10, leading=13.5, spaceAfter=5)
    small = ParagraphStyle("s", parent=base, fontSize=9, leading=11.5, textColor=colors.Color(.3, .3, .3))
    h1 = ParagraphStyle("h1", fontName=F_TITLE, fontSize=16, leading=20, spaceAfter=4)
    h2 = ParagraphStyle("h2", fontName=F_SUB, fontSize=11.5, leading=15, spaceBefore=10, spaceAfter=4)
    cell = ParagraphStyle("c", parent=base, fontSize=9.5, leading=12, spaceAfter=0)
    cellw = ParagraphStyle("cw", parent=cell, textColor=colors.white)
    cellb = ParagraphStyle("cb", parent=cellw, fontName="BodyB")
    P = lambda t, st=base: Paragraph(escape(str(t or "")).replace("\n", "<br/>"), st)
    story = []
    if logo and os.path.exists(logo):
        story.append(Image(logo, width=150, height=32, kind="proportional", hAlign="LEFT"))
        story.append(Spacer(1, 6))
    client = (d.get("client") or "").strip()
    story.append(P(f"{T['title']} - {client.upper()}", h1))
    vu = db.valid_until_of(d)
    vt = ({"pt": "Proposta válida até", "fr": "Proposition valable jusqu'au", "es": "Propuesta válida hasta"}.get(lang, "Proposal valid until") + " " + db.fdate(vu, lang)) if vu else ""
    place = (d.get("place") or "").strip()
    story.append(P(f"{T['ref']} {d['number']}\n{place + ', ' if place else ''}{db.fdate(d.get('date'), lang)}" + ("\n" + vt if vt else ""), small))
    if (d.get("intro") or "").strip():
        story.append(P(d["intro"]))
    n = 0
    packs = [r for r in d.get("pack", []) if (r.get("name") or "").strip()]

    def line_of(r):
        q = db.num(r.get("qty")) if str(r.get("qty", "")).strip() else _D(1)
        return (q if q > 0 else _D(1)) * db.num(r.get("price")) * (_D(100) - db.disc_of(r)) / _D(100)
    amt = db.proposal_amounts(d)
    subtotal, pdisc, total = amt["subtotal"], amt["discount"], amt["total"]       # total = what the client pays, after every discount

    def section(title, text):
        nonlocal n
        n += 1
        story.append(P(f"{n}. {title}", h2))
        if (text or "").strip():
            story.append(P(text))

    def grid(rows, widths, head_fill):
        t = Table(rows, colWidths=widths, repeatRows=1)
        t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), head_fill), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                               ("GRID", (0, 0), (-1, -1), 0.4, colors.Color(.75, .75, .75)), ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
        story.append(t)
    W_ = W - 2 * ML
    if d.get("show_proj", True) and (d.get("proj_text") or "").strip():
        section(d.get("proj_title", ""), d.get("proj_text"))
    if d.get("show_deliv", True):
        section(d.get("deliv_title", ""), d.get("deliv_text"))
        dl = [r for r in d.get("deliv", []) if (r.get("name") or "").strip()]
        if dl:
            grid([[P(T["cold"][0], cellb), P(T["cold"][1], cellb)]] + [[P(r["name"], cell), P(r.get("detail", ""), cell)] for r in dl], [W_ * .35, W_ * .65], dark)
    if d.get("show_s1", True):
        section(d.get("s1_title", ""), d.get("s1_text"))
        itemized = str(d.get("price_mode", "")).startswith("Itemized")
        rows = [[P(T["cols1"][0], cellb), P(T["cols1"][1], cellb), P(T["cols1"][2] + f" ({cur})", cellb)]]
        green = ParagraphStyle("g", parent=cell, fontName="BodyB", textColor=colors.Color(.18, .62, .36))
        red = ParagraphStyle("r", parent=cell, fontName="BodyB", textColor=colors.red)
        for r in packs:
            has = str(r.get("price", "")).strip() != ""
            dp = db.disc_of(r)
            amount = P(db.money(line_of(r), cur, lang) if (itemized and has) else "", cell)
            if itemized and has and dp > 0:
                amount = [P(db.money(line_of(r), cur, lang), cell), P(f"-{dp.normalize():f}%", red)]
            rows.append([P(r["name"], cell), P(r.get("detail", ""), cell), amount])
        dlabel = (d.get("proj_disc_label") or "").strip() or {"pt": "Desconto", "fr": "Remise", "es": "Descuento"}.get(lang, "Discount")
        if amt["kind"] == "Percent" and pdisc > 0:
            dlabel += f" (-{amt['value'].normalize():f}%)"
        if pdisc > 0:
            rows.append([P(T["subtotal"], cell), "", P(db.money(subtotal, cur, lang), cell)])
            rows.append([P(dlabel, red), "", P("-" + db.money(pdisc, cur, lang), red)])
        rows.append([P(T["total"], green), "", P(db.money(total, cur, lang), green)])         # the price to pay is green, red is kept for discounts
        grid(rows, [W_ * .30, W_ * .42, W_ * .28], acc)
        rec = db.eur_record(d, total, cur, lang)
        if rec:
            story.append(P(rec, ParagraphStyle("rec", parent=cell, fontSize=8.5, textColor=colors.Color(.4, .4, .4))))
        disc = [r for r in d.get("discounts", []) if (r.get("label") or "").strip()]
        if d.get("show_s2", False) and disc:
            story.append(P(d.get("s2_title", ""), h2))
            grid([[P(x, cellb) for x in T["cols2"]]] + [[P(r["label"], cell), P("-%s%%" % db.num(r.get("pct")).normalize(), cell),
                  P(db.money(total * (_D(100) - db.num(r.get("pct"))) / _D(100), cur, lang), cell)] for r in disc], [W_ * .5, W_ * .2, W_ * .3], acc)
        ex = [r for r in d.get("extras", []) if (r.get("name") or "").strip()]
        if d.get("show_s3", False) and ex:
            story.append(P(d.get("s3_title", ""), h2))
            grid([[P(x, cellb) for x in T["cols3"]]] + [[P(r["name"], cell), P(r.get("detail", ""), cell),
                  P((db.money(r["price"], cur, lang) + (" / " + r["unit"].strip() if (r.get("unit") or "").strip() else "")) if str(r.get("price", "")).strip() else "", cell)] for r in ex], [W_ * .32, W_ * .42, W_ * .26], dark)
    if d.get("show_terms", True) and (d.get("terms_text") or "").strip():
        section(d.get("terms_title", ""), d["terms_text"])
    if d.get("show_add", False) and (d.get("add_text") or "").strip():
        section(d.get("add_title", ""), d["add_text"])
    sl = [x for x in s.get("sign_lines", []) if x.strip()]
    if d.get("show_sign", True):
        section(d.get("sign_title", ""), d.get("sign_text"))
    if (d.get("closing") or "").strip():
        story.append(Spacer(1, 6)); story.append(P(d["closing"]))
    if sl:
        story.append(P("\n".join(sl), small))
    if d.get("show_sign", True):
        L = T["sign"]
        t = Table([[P(L["provider"] + "\n" + s.get("company_legal", "") + "\n\n______________________\n" + L["date"] + ": ____________", cell),
                    P(L["client"] + "\n" + client + "\n\n______________________\n" + L["date"] + ": ____________", cell)]], colWidths=[W_ / 2, W_ / 2])
        story.append(Spacer(1, 10)); story.append(KeepTogether(t))

    style = db.style_of(s, "PROP", d)
    art, _dark = db.page_art(style if style in db.STYLES_LIGHT else "Plain", s, 21.0, 29.7)       # the same picture behind the text as in the Word file

    def footer(c, doc):
        from reportlab.lib.utils import ImageReader
        c.saveState()
        for a in art:
            c.drawImage(ImageReader(io.BytesIO(a["png"])), a["x"] / 2.54 * 72, (29.7 - a["y"] - a["h"]) / 2.54 * 72, a["w"] / 2.54 * 72, a["h"] / 2.54 * 72, mask="auto")
        c.setFont("Body", 8); c.setFillColorRGB(.4, .4, .4)
        c.drawString(ML, 28, " | ".join(x for x in [s.get("company_legal", ""), s.get("website", ""), d["number"]] if x))
        c.drawRightString(MR, 28, str(doc.page)); c.restoreState()
    SimpleDocTemplate(out_path, pagesize=A4, leftMargin=ML, rightMargin=ML, topMargin=48, bottomMargin=48, title=d["number"]).build(story, onFirstPage=footer, onLaterPages=footer)
