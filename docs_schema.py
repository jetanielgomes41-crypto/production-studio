"""Form definitions. The browser draws every document form and the Settings tab from this.
Default texts are neutral samples: edit them in the forms or replace them in this file."""

CODES = ["PROP", "CLSHT", "SHTLST", "PRPT", "INV", "RLS", "LSA", "AUD", "PITCH", "STORY"]
LABELS = {"PROP": "Proposal", "CLSHT": "Call sheet", "SHTLST": "Shotlist", "PRPT": "Report",
          "INV": "Invoice", "RLS": "Release", "LSA": "Agreement", "AUD": "Audio", "PITCH": "Director's pitch", "STORY": "Storyboard"}
PREFIX = {"PROP": "PROP", "CLSHT": "CS", "SHTLST": "SL", "PRPT": "RPT", "INV": "INV", "RLS": "REL", "LSA": "AGR", "AUD": "AUD", "PITCH": "PITCH", "STORY": "SB"}
DEFAULT_NUMBERING = {c: {"pattern": "EV-" + c + "-{YYYY}-{NNNN}", "next": {"PROP": 52, "INV": 6}.get(c, 1)} for c in CODES}     # V3.11.0: the scheme decided for Eiger Visuals

# What a document needs before a number is used: the fields and tables that make it something, not an empty form (the Agreement checks its own clauses)
REQUIRED = {"PROP": ["client", "project_title", "pack"], "CLSHT": ["project_title", "days"], "SHTLST": ["production_title", "rows"],
            "PRPT": ["title", "sections"], "RLS": ["client"], "AUD": ["title", "sequences"], "PITCH": ["title"], "STORY": ["title", "acts"]}


def _empty(v):
    if v is None:
        return True
    if isinstance(v, str):
        return not v.strip()
    if isinstance(v, (list, tuple)):
        return not any(not _empty(x) for x in v)
    if isinstance(v, dict):
        return not any(not _empty(x) for k, x in v.items() if k not in ("_id", "id", "key"))
    return False


def missing_fields(code, d):
    """The labels of the required fields that are empty, so an empty form never takes a reference number."""
    sch = {f["k"]: f for f in SCHEMAS.get(code, []) if f.get("k")}
    return [sch[k].get("label") or k for k in REQUIRED.get(code, []) if k in sch and _empty(d.get(k))]

SAFE_FONTS = ["Arial", "Arial Black", "Trebuchet MS", "Verdana", "Tahoma", "Georgia", "Times New Roman", "Impact", "Courier New"]
CURRENCIES = ["EUR", "USD", "GBP", "CHF", "CAD", "AUD", "JPY", "SEK", "NOK", "DKK", "PLN", "CZK", "HUF", "BRL", "MXN", "INR", "CNY", "ZAR", "AED"]


def T(k, label, t="text", **kw):
    d = {"k": k, "label": label, "t": t}
    d.update(kw)
    return d


def L4(pt, fr, en, es):
    return {"pt": pt, "fr": fr, "en": en, "es": es}


def HEAD(k, title, hint="", toggle=None, plain=False, label_only=False, off=False):
    return {"k": k, "t": "head", "title": title, "hint": hint, "toggle": toggle, "plain": plain, "label_only": label_only, "off": off}


PROJECT = [T("project", "Start from an active project or a saved document (optional, fills client and project info)", "source"),
           T("project_title", "Project title"), T("project_ref", "Project reference")]
CLIENT = [T("client", "Client", "client"), T("client_tax", "Tax or register number"), T("client_address", "Client address")]
LANGS = ["en", "fr", "pt", "es"]

def NOTES(k):
    return T(k, "Notes in this section (each prints in italic in a coloured box)", "repeat", add="Add a note to this section", numbered="Note", items_def=[], fields=[
        T("text", "Note text", "area", rows=3)])


PROP = [
    HEAD("h_basics", "Client and basics", "Who the proposal is for, language and currency.", plain=True),
    T("project", "Start from an active project or a saved document (optional, fills client and project info)", "source"),
    *CLIENT,
    T("project_title", "Project title (saved with the proposal)"),
    T("lang", "Language of this document", "select", opts=LANGS, val="en"),
    T("currency", "Currency", "currency", val="EUR"),
    T("date", "Date", "date"),
    T("place", "Place"),
    T("valid_days", "Proposal valid for (days, empty = no limit)", val="30"),
    T("revision", "This is a new version of a proposal already made (keeps the old file, adds -R2, -R3)", "check"),
    T("pdf", "Also make a PDF to send", "check", val=True),
    HEAD("h_open", "Opening paragraph", "Short intro under the title. Not numbered.", plain=True),
    T("intro", "Introduction", "area", rows=4, key="lang", defs=L4(
        "Na sequência dos nossos contactos sobre a produção de conteúdos visuais para {client}, apresentamos a seguinte proposta. Os valores e as condições abaixo podem ser ajustados às vossas necessidades.",
        "Suite à nos échanges concernant la production de contenus visuels pour {client}, nous vous présentons la proposition suivante. Les montants et les conditions ci-dessous peuvent être adaptés à vos besoins.",
        "Following our conversations about visual content production for {client}, we are pleased to present the proposal below. The amounts and conditions can be adapted to your needs.",
        "Tras nuestras conversaciones sobre la producción de contenidos visuales para {client}, presentamos la siguiente propuesta. Los importes y las condiciones pueden adaptarse a sus necesidades.")),

    HEAD("h_proj", "The project", "What the project is: context, goal, scope. Written text, bullets allowed.", toggle="show_proj"),
    T("proj_title", "Heading", key="lang", defs=L4("O Projeto", "Le projet", "The project", "El proyecto")),
    T("proj_text", "Text (a line starting with '- ' becomes a bullet, **bold** works)", "area", rows=6, ph="Describe the project: context, goal and scope."),
    NOTES("notes_proj"),

    HEAD("h_deliv", "Deliverables", "A simple table of what is delivered, without prices. Pick items from the price list or type them.", toggle="show_deliv"),
    T("deliv_title", "Heading", key="lang", defs=L4("Entregáveis", "Livrables", "Deliverables", "Entregables")),
    T("deliv_text", "Text under the heading", "area", rows=2, key="lang", defs=L4(
        "Os conteúdos incluídos nesta proposta:", "Les contenus inclus dans cette proposition :", "The content included in this proposal:", "Los contenidos incluidos en esta propuesta:")),
    T("picker_d", "Add a deliverable from the price list (no prices are copied)", "picker", target="deliv", noprice=True),
    T("deliv", "Deliverables table", "table", plpick=True, cols=[T("name", "Deliverable"), T("detail", "Detail"), T("qty", "Quantity")], rows_def=[{"name": "", "detail": "", "qty": ""}]),
    NOTES("notes_deliv"),

    HEAD("h_s1", "Pricing", "The price of each service. Choose below to show every line price with a total, or only one general total.", toggle="show_s1"),
    T("s1_title", "Heading", key="lang", defs=L4("Preços", "Tarification", "Pricing", "Precios")),
    T("s1_text", "Text under the heading", "area", rows=2, key="lang", defs=L4(
        "Os valores abaixo não incluem IVA.", "Les montants ci-dessous s'entendent hors TVA.", "The amounts below exclude VAT.", "Los importes siguientes no incluyen IVA.")),
    T("price_mode", "How to show the prices", "select", opts=["Pack: one general total", "Itemized: price per line and a total"], val="Pack: one general total"),
    T("picker1", "Add to the pricing table from the price list", "picker", target="pack"),
    T("pack", "Pricing table", "table", plpick=True, linesum=True, cols=[T("name", "Service"), T("detail", "Detail"), T("qty", "Qty"), T("price", "Unit price"), T("disc", "Disc. %"), T("line", "Line total", ro=True)], rows_def=[{"name": "", "detail": "", "qty": "1", "price": "", "disc": "", "line": ""}]),
    T("total", "General total before the project discount (empty = sum of the line totals)", "num"),
    T("proj_disc_type", "Discount on the whole project (for example a bundle)", "select", opts=["None", "Percent", "Amount"], val="None"),
    T("proj_disc", "Discount value (a percent or an amount, as chosen above)", "num"),
    T("proj_disc_label", "Name of the discount (printed in red)", key="lang", defs=L4("Desconto de pacote", "Remise forfait", "Bundle discount", "Descuento de paquete")),
    HEAD("h_s2", "Commitment discounts (inside Pricing)", "Optional discount tiers by contract length. Any percent from 5 to 100.", toggle="show_s2", label_only=True, off=True),
    T("s2_title", "Heading", key="lang", defs=L4("Descontos por compromisso", "Remises selon l'engagement", "Commitment discounts", "Descuentos por compromiso")),
    T("discounts", "Commitment table", "table", cols=[T("label", "Label"), T("pct", "Discount %")], rows_def=[{"label": "", "pct": ""}]),
    HEAD("h_s3", "Extra services (inside Pricing)", "Optional prices for anything outside the offer.", toggle="show_s3", label_only=True, off=True),
    T("s3_title", "Heading", key="lang", defs=L4("Serviços adicionais", "Services additionnels", "Additional services", "Servicios adicionales")),
    T("picker2", "Add to the extras table from the price list", "picker", target="extras"),
    T("extras", "Extras table", "table", plpick=True, cols=[T("name", "Service"), T("detail", "Detail"), T("price", "Unit price"), T("unit", "Unit")], rows_def=[{"name": "", "detail": "", "price": "", "unit": ""}]),
    NOTES("notes_price"),

    HEAD("h_s4", "Terms and conditions", "Deposit, payment timing and what counts as extra. Short, not a contract.", toggle="show_terms"),
    T("terms_title", "Heading", key="lang", defs=L4("Termos e condições", "Termes et conditions", "Terms and conditions", "Términos y condiciones")),
    T("terms_text", "Conditions (one per line, start each with '- ')", "area", rows=6, key="lang", defs=L4(
        "- Reserva: um sinal pago na confirmação reserva a data.\n- Restante valor: pago antes da entrega dos ficheiros finais.\n- Serviços adicionais: tudo o que estiver fora desta proposta é orçamentado e faturado à parte, com a vossa aprovação prévia.",
        "- Réservation : un acompte versé à la confirmation bloque la date.\n- Solde : payé avant la livraison des fichiers finaux.\n- Services additionnels : tout ce qui sort de cette proposition est chiffré et facturé séparément, avec votre accord préalable.",
        "- Booking: a deposit paid on confirmation reserves the date.\n- Balance: paid before the final files are delivered.\n- Extra services: anything outside this proposal is quoted and billed separately, with your approval first.",
        "- Reserva: un anticipo pagado al confirmar reserva la fecha.\n- Resto: se paga antes de la entrega de los archivos finales.\n- Servicios adicionales: todo lo que quede fuera de esta propuesta se presupuesta y se factura aparte, con su aprobación previa.")),
    NOTES("notes_terms"),

    HEAD("h_add", "Additional notes", "Optional section for anything else. Off by default: tick Include to use it.", toggle="show_add", off=True),
    T("add_title", "Heading", key="lang", defs=L4("Notas adicionais", "Notes complémentaires", "Additional notes", "Notas adicionales")),
    T("add_text", "Text (bullets with '- ' allowed)", "area", rows=5, ph="Anything else the client should know."),
    NOTES("notes_add"),

    HEAD("h_sign", "Acceptance and signature", "Closing text and the boxes where the client signs to accept. Your side comes from the signature block in the settings.", toggle="show_sign"),
    T("sign_title", "Heading", key="lang", defs=L4("Aceitação", "Acceptation", "Acceptance", "Aceptación")),
    T("sign_text", "Text before the signature boxes", "area", rows=2, key="lang", defs=L4(
        "Se aceitar esta proposta, assine abaixo e devolva-nos uma cópia.", "Si vous acceptez cette proposition, veuillez signer ci-dessous et nous en retourner une copie.",
        "If you accept this proposal, please sign below and return a copy to us.", "Si acepta esta propuesta, firme abajo y devuélvanos una copia.")),
    T("closing", "Closing note (also printed with your signature block if this section is off)", "area", rows=3, key="lang", defs=L4(
        "Esta proposta serve como base e pode ser adaptada.", "Cette proposition sert de base et peut être adaptée.", "This proposal is a starting point and can be adapted.", "Esta propuesta sirve como base y puede adaptarse.")),
    T("signer_name", "Client signer name (optional)"), T("signer_role", "Client signer role (optional)"),
]

CLSHT = [
    HEAD("h_a", "Production", "Who and what this call sheet is for.", plain=True),
    *PROJECT, T("client", "Client"),
    T("lang", "Language of this document", "select", opts=LANGS, val="en"),
    T("variant", "Which file to make", "select", opts=["Full call sheet", "Without the media backup page", "Media backup page only", "Both files"], val="Full call sheet"),
    HEAD("h_days", "Shoot days", "One block per shoot day. Each prints as its own page.", plain=True),
    T("days", "Shoot days", "repeat", add="Add a day", numbered="Day", fields=[
        T("day_label", "Day label (e.g. DAY 1 OF 2)"), T("date_text", "Date (as printed)"),
        T("general_call", "General call"), T("shoot_call", "Shoot call"), T("wrap", "Est. wrap"),
        T("location", "Set location", "area", rows=2), T("onsite_contact", "On-site contact", "area", rows=2),
        T("hospital", "Nearest hospital", "area", rows=2),
        T("maps_dest", "Directions: destination address for Google Maps (empty = the set location)"),
        T("maps_origin", "Directions: starting point (empty = each person starts from where they are)"),
        T("maps_on", "Print a Google Maps link and QR code with public transport directions", "check", val=True),
        T("crew", "Crew", "table", cols=[T("role", "Role"), T("name", "Name"), T("contact", "Contact"), T("call", "Call"), T("kit", "Kit")]),
        T("schedule", "Shooting schedule", "table", cols=[T("tin", "In"), T("tout", "Out"), T("event", "Event / scene"), T("place", "Location / room"), T("coverage", "Coverage"), T("notes", "Notes")]),
        T("deliverables", "Deliverables this day", "area", rows=3),
        T("dept_notes", "Special instructions by department", "table", cols=[T("dept", "Department"), T("notes", "Notes")], rows_def=[
            {"dept": "Accreditation", "notes": ""}, {"dept": "Security", "notes": ""},
            {"dept": "Releases", "notes": "Carry printed release forms. Get a signed release from every person filmed, before or right after filming."},
            {"dept": "Backup", "notes": "Ingest and back up all files right after wrap."}]),
        T("general_notes", "General notes (yellow box)", "area", rows=3),
    ]),
    HEAD("h_backup", "Media backup page", "Last page of the call sheet: folder structure, backup steps, card rules, delivery tracker. Untick to leave it out.", toggle="include_backup", label_only=True),
    T("tree", "Folder structure (build it with the dropdowns)", "tree"),
    T("backup_steps", "Post-shoot backup workflow, follow in order every day", "table", cols=[T("step", "Step"), T("action", "Action"), T("detail", "Detail")], rows_def=[
        {"step": "01", "action": "Immediate card backup", "detail": "Before leaving the venue, copy every card to the RAW folder of the day on the laptop. Do not reformat any card yet."},
        {"step": "02", "action": "Verify count and integrity", "detail": "Compare file count on card and folder. Open 3 to 5 random files. If one fails, stop and troubleshoot."},
        {"step": "03", "action": "Second copy", "detail": "Copy the whole RAW folder to an external drive and verify. Two copies now exist."},
        {"step": "04", "action": "Same-day selects", "detail": "Pull the best images, quick grade, export and send the link to the client contact."},
        {"step": "05", "action": "File naming", "detail": "Use one naming pattern for every file and add a version number on each revision: v1, v2, FINAL."},
        {"step": "06", "action": "End of day check", "detail": "Both copies confirmed, selects delivered, cards untouched until then. Log it in the tracker."}]),
    T("card_rules", "Card and storage management", "table", cols=[T("rule", "Rule"), T("video", "Video"), T("photo", "Photo")], rows_def=[
        {"rule": "Card format", "video": "Never reformat until both backups are confirmed", "photo": "Never reformat until both backups are confirmed"},
        {"rule": "Shooting format", "video": "Highest quality available. Bring at least 2 cards.", "photo": "RAW only. Bring at least 2 cards."}]),
    T("tracker", "Delivery tracker", "table", cols=[T("what", "Deliverable"), T("due", "Due"), T("to", "Sent to"), T("method", "Method"), T("ok", "Confirmed")], rows_def=[
        {"what": "Same-day selects", "due": "", "to": "", "method": "", "ok": ""},
        {"what": "Final photos", "due": "", "to": "", "method": "", "ok": ""},
        {"what": "Final videos", "due": "", "to": "", "method": "", "ok": ""}]),
    T("reminders", "Critical reminders (yellow box)", "area", rows=4, val="- Never reformat a card before two separate backups are confirmed.\n- Same-day selects go out before leaving the venue.\n- If a card fails or files are corrupted, stop, do not overwrite, call the director."),
]

SHTLST = [
    *PROJECT[:1],
    T("lang", "Language of this document", "select", opts=LANGS, val="en"),
    T("production_title", "Production title"), T("sheet_no", "Sheet #"), T("director", "Director"), T("date", "Date", "date"),
    T("locations", "Locations"), T("scenes", "Scenes #"),
    T("deliverables", "Deliverables this shotlist feeds (optional, printed under the header)"),
    HEAD("h_cam", "Camera", "Set once for the whole shoot. The Eiger Monitor app on the phone uses it, and it is printed under the header.", plain=True),
    T("cam_fps", "Frame rate", "select", opts=["24p", "25p", "30p", "50p", "60p", "100p", "120p"], val="25p"),
    T("cam_format", "Picture format", "select", opts=["16:9", "9:16", "4:5", "1:1", "2.39"], val="16:9"),
    T("cam_log", "Recording in", "select", opts=["Fujifilm F-Log2 C", "Fujifilm F-Log2", "Fujifilm F-Log", "Sony S-Log3", "Canon C-Log3", "Panasonic V-Log", "Nikon N-Log", "No log"], val="Fujifilm F-Log2 C"),
    T("cam_multi", "Two cameras or separate sound", "check", val=False),
    HEAD("h_shots", "Shots", "One line per shot. Fill Camera only where a shot differs from the setting above.", plain=True),
    T("rows", "Shots", "table", cols=[
        T("scene", "Scene"), T("shot", "Shot"), T("take", "Take"),
        T("stype", "Shot type", opts=["-", "Establishing", "Master", "Two-shot", "Over-the-shoulder", "POV", "Insert", "Cutaway", "Reaction", "Detail", "B-roll", "Interview", "Pick-up", "Aerial / drone", "Tracking", "Time-lapse", "Slow motion", "Transition"]),
        T("size", "Shot size", opts=["Medium CloseUp", "CloseUp", "Medium", "Macro", "Long Shot", "Dutch", "Wide"]),
        T("move", "Movement", opts=["Stationary", "Dolly", "Steadycam", "Handheld"]),
        T("location", "Location"), T("intext", "INT/EXT", opts=["INT", "EXT"]), T("notes", "Notes"),
        T("duration", "Duration"), T("sound", "Sound", opts=["YES", "NO"]),
        T("cam", "Camera", opts=["-", "24p", "25p", "30p", "50p", "60p", "100p", "120p", "16:9", "9:16", "4:5", "1:1", "25p 9:16", "50p 9:16", "100p 9:16"])],
        rows_def=[{"stype": "-", "size": "Medium", "move": "Handheld", "intext": "INT", "sound": "NO", "cam": "-"}] * 5),
    T("blank_rows", "Extra blank rows with dropdowns for filling in Word", "num", val=5),
]

PRPT = [
    *PROJECT, T("client", "Client"),
    T("lang", "Language of this document", "select", opts=LANGS, val="en"),
    T("title", "Report title"), T("subtitle", "Event"), T("meta", "Date and venue line"),
    T("date", "Report date", "date"),
    T("to", "Submitted to"), T("cc", "CC"), T("from", "From (empty = signature block)"),
    T("intro", "Introduction", "area", rows=4),
    T("sections", "Sections (numbered automatically)", "repeat", add="Add a section", numbered="Section", fields=[
        T("heading", "Section heading"),
        T("body", "Section text (a line starting with '- ' becomes a bullet, **bold** works)", "area", rows=5),
        T("table", "Table (optional, one row per line, cells separated by |, first line is the header)", "area", rows=3),
        T("subs", "Add-ons inside this section", "repeat", add="Add to this section", numbered="Add-on",
          add_menu=["Legal notice", "Urgent action", "Position statement", "Sub-section", "Note", "Other notice"], menu_key="kind", items_def=[], fields=[
              T("kind", "Type", "select", opts=["Sub-section", "Legal notice", "Urgent action", "Position statement", "Note", "Other notice"]),
              T("heading", "Heading (for Other notice, name it yourself)"),
              T("body", "Text", "area", rows=4)])]),
]

RLS = [
    *PROJECT[:1], T("client", "Client", "client"),
    T("lang", "Language of this document", "select", opts=LANGS, val="en"),
    T("event", "Event or project line"),
    T("form_date", "Date", "date"),
    T("text", "Release text ({company} and {client} are filled in)", "area", rows=10, val=(
        "I, ____________________________________________________________, give {company} and {client} permission to record my image, my voice and my likeness in photographs, video and audio, without payment.\n"
        "I understand that these recordings may be edited, copied, published and distributed, in any medium and in any country, for communication, press, social media, publications and online video, by {company}, {client} and their partners.\n"
        "I do not need to approve the final version and I claim no fee or royalty for its use. This permission has no time limit.\n"
        "By signing, I confirm that I have read and understood this release.")),
    T("note", "Line under the box", val="This release is collected on behalf of {company}."),
]


def C(id, title, hint, text):
    return {"id": id, "title": title, "hint": hint, "text": text}


LSA_CLAUSES = [
    C("scope", "Scope of services", "What you deliver. Sample text: have a lawyer review it before you rely on it.",
      "{company} provides the photography and videography services for {project} on {service_dates}, as agreed with {client}. The deliverables are listed in the quotation or brief accepted by {client}. Work outside that list is quoted and approved in writing before it starts."),
    C("sub", "Subcontractors", "Remove this clause if you work without a subcontracted photographer or crew.",
      "{subcontractor} works on this project as a subcontractor of {company}. {company} stays responsible to {client} for the work and for everything delivered."),
    C("fees", "Fees and payment", "Fee table and payment terms. Edit the days and percentages to match how you work.",
      "The agreed fees are:\n{fee_table}\nInvoices are payable within 30 days of the invoice date. Late payments may be charged interest at the legal rate. {company} may pause delivery of outstanding files if an invoice is more than 15 days overdue."),
    C("delivery", "Delivery and revisions", "Delivery date and how many revision rounds are included.",
      "Final files are delivered electronically by the date agreed in writing. Each video includes two rounds of revisions. Extra rounds are billed separately. If {client} is late with feedback, the delivery date moves by the same number of days."),
    C("ip", "Ownership and license", "Who owns the work and what the client may do with it.",
      "{company} owns the copyright in the footage and photographs. When the total of {fee_total} is paid in full, {client} receives a license to use the final deliverables in its own communication, in any medium and in any country, without a time limit. The license does not allow resale of the material as a stock product."),
    C("raw", "Raw files", "Remove if raw files are not part of the deal.",
      "Raw files are not part of the delivery unless they are listed in the quotation. If they are included, they are delivered within 10 business days after full payment, under the license in clause {c:ip}."),
    C("consent", "Consent and releases", "Who handles consent for people filmed or photographed.",
      "{client} informs the people who will appear on camera before the shoot and helps collect their signed releases. {company} does not deliver or publish footage of a person who has not signed a release, unless {client} confirms in writing that the person's consent is covered by the event."),
    C("credit", "Credit", "Remove if you do not require a credit.",
      "{client} credits {company} as producer where the material is published, using the line: {credit_line}. Informal social media posts are exempt where a credit is not common practice."),
    C("portfolio", "Portfolio", "Whether you may show the work.",
      "{company} may show the final deliverables in its portfolio and on its website, unless {client} asks otherwise in writing before delivery."),
    C("liability", "Liability", "Limits what each side can claim.",
      "Neither party is liable for indirect or consequential losses. The liability of {company} under this agreement is limited to the fees paid under clause {c:fees}, except in cases of gross negligence or wilful misconduct."),
    C("termination", "Cancellation", "What is owed if the client cancels.",
      "If {client} cancels less than 48 hours before a shoot, 100% of that day's fee is due. If {client} cancels earlier, fees are due for the work already done and the costs already committed."),
    C("confidential", "Confidentiality", "Keeps commercial terms private.",
      "Both parties keep the terms of this agreement and any non-public information shared during the work confidential."),
    C("law", "Governing law and disputes", "Which law applies and where disputes go. Replace with your own jurisdiction.",
      "This agreement is governed by the law of the place of performance, {place}. The parties first try to settle any dispute by direct negotiation before taking legal action."),
    C("entire", "Entire agreement", "This document replaces earlier talks.",
      "This agreement ({ref}) is the entire agreement between the parties on its subject and replaces all earlier discussions and versions."),
]
CLAUSE_TITLES = {c["id"]: c["title"] for c in LSA_CLAUSES}


def _by_lang(table):
    out = []
    for c in LSA_CLAUSES:
        t = table.get(c["id"])
        out.append({"id": c["id"], "title": t[0] if t else c["title"], "hint": c["hint"], "text": t[1] if t else c["text"]})
    return out


from clauses_i18n import FR as _FR, PT as _PT  # noqa: E402
CL_FR, CL_PT = _by_lang(_FR), _by_lang(_PT)

LSA = [
    HEAD("h_a", "Parties and basics", "Who signs, what the job is, and the values the clauses use.", plain=True),
    *PROJECT[:2], *CLIENT,
    T("lang", "Language of this document", "select", opts=LANGS, val="en"),
    T("subcontractor", "Subcontractor name (used in the Subcontractors clause, leave empty if none)"),
    T("service_dates", "Service dates"),
    T("place", "Place of signing and performance"),
    T("date", "Agreement date", "date"),
    T("version_note", "Version note (optional)"),
    T("credit_line", "Credit line (empty = company name for the client)"),
    HEAD("h_b", "Fee table", "Printed inside the Fees clause. The total feeds the other clauses.", plain=True),
    T("currency", "Currency", "currency", val="EUR"),
    T("vat_note", "Note after the total", val="(excl. VAT)"),
    T("fees", "Fees", "table", cols=[T("item", "Item"), T("details", "Details"), T("amount", "Amount")], rows_def=[{"item": "", "details": "", "amount": ""}]),
    HEAD("h_c", "Clauses", "Sample clauses. Keep, edit or remove any clause. Numbers and references like 'clause 4' update by themselves.", plain=True),
    T("clauses", "Clauses", "repeat", add="Add a clause", numbered="Clause", items_def=LSA_CLAUSES, items_by={"en": LSA_CLAUSES, "fr": CL_FR, "pt": CL_PT, "es": LSA_CLAUSES}, key="lang", fields=[T("title", "Title"), T("text", "Text (**bold**, '- ' bullets, {company} {client} {fee_total} are filled in)", "area", rows=8)]),
    HEAD("h_d", "Signatures", "Client signer. Your side comes from Settings.", plain=True),
    T("signer_name", "Client signer name"), T("signer_role", "Client signer role"),
]

AUD = [
    *PROJECT[:1],
    T("lang", "Language of this document", "select", opts=LANGS, val="en"),
    T("title", "Title", val="ANNOTATED SOUND DESIGN SCRIPT"), T("subtitle", "Subtitle", val="On-set audio reference for production sound"),
    T("general", "General sound notes", "table", cols=[T("label", "Topic"), T("text", "Note")], rows_def=[
        {"label": "Mic setup", "text": ""}, {"label": "Recorder", "text": ""}, {"label": "Wind protection", "text": ""},
        {"label": "Room tone", "text": "Record at least 60 seconds of room tone at every location change before wrap."}]),
    T("sequences", "Sequences", "repeat", add="Add a sequence", fields=[
        T("num", "Sequence number"), T("slug", "Slug line (e.g. EXT / DAY - BOAT)"),
        T("items", "Script lines and annotations", "table", cols=[
            T("type", "Type", opts=["ACTION", "DIALOGUE", "SOUND NOTE", "ALERT", "ATMO", "ATTENTION", "PEAK"]),
            T("who", "Character"), T("text", "Text")])]),
]


# V4.6.0: the Creative group. Pictures are uploaded once (field type "images") and the form keeps only their ids.
PITCH_SECTIONS = [
    ("concept", "Concept", "What the film is and why it exists. Three to six sentences.", 5),
    ("vision", "Director's vision", "How you will tell it: the feeling you want people to leave with.", 5),
    ("tone", "Tone and references", "Films, photographs or scenes that set the tone. Drop reference frames below.", 4),
    ("look", "Look", "Light, colour, lenses, camera movement.", 4),
    ("board", "Visual board", "Frames that show the look. Drop as many as you need.", 2),
    ("cast", "Characters and talent", "Who is in front of the camera and what they carry.", 4),
    ("places", "Locations", "Where it is shot and what each place gives the story.", 4),
    ("sound", "Sound and music", "Sound design, music direction, voice.", 4),
    ("structure", "Structure by acts", "How the film moves from start to end.", 5),
    ("pacing", "Pacing", "Rhythm of the edit and where it speeds up or slows down.", 3),
    ("deliver", "Deliverables", "Cuts, formats, lengths, versions.", 3),
    ("team", "Team", "Who makes it.", 3),
    ("plan", "Schedule", "Key dates from pre-production to delivery.", 3),
    ("budget", "Budget note", "What the proposal covers and where the figures are.", 3),
    ("close", "Closing", "One last paragraph.", 3),
]


def _pitch_fields():
    out = [*PROJECT[:1], T("lang", "Language of this document", "select", opts=LANGS, val="en"),
           T("title", "Film title"), T("logline", "Logline (one sentence)", "area", rows=2),
           T("client", "Client"), T("director", "Director"), T("date", "Date", "date"),
           T("cover_img", "Cover picture (optional)", "images", max=1)]
    for k, title, hint, rows in PITCH_SECTIONS:
        out += [HEAD("p_" + k, title, hint, toggle="inc_" + k),
                T("txt_" + k, title, "area", rows=rows),
                T("img_" + k, "Pictures for this section", "images")]
    return out


PITCH = _pitch_fields()

STORY = [
    *PROJECT[:1],
    T("lang", "Language of this document", "select", opts=LANGS, val="en"),
    T("title", "Film title"), T("client", "Client"), T("director", "Director"), T("date", "Date", "date"),
    T("per_row", "Panels per row", "select", opts=["2", "3", "4"], val="3"),
    T("acts", "Acts", "repeat", add="Add an act", numbered="Act", items_def=[{"title": ""}], fields=[
        T("title", "Act title"),
        T("scenes", "Scenes", "repeat", add="Add a scene", numbered="Scene", items_def=[{"title": ""}], fields=[
            T("title", "Scene title"), T("location", "Location"),
            T("shots", "Shots", "repeat", add="Add a shot", numbered="Shot", items_def=[{}], fields=[
                T("img", "Frame (picture)", "images", max=1),
                T("desc", "What happens", "area", rows=2),
                T("size", "Shot size", "select", opts=["-", "Medium CloseUp", "CloseUp", "Medium", "Macro", "Long Shot", "Dutch", "Wide"], val="-"),
                T("move", "Movement", "select", opts=["-", "Stationary", "Dolly", "Steadycam", "Handheld"], val="-"),
                T("sound", "Sound or music", "text")])])]),
]

SCHEMAS = {"PROP": PROP, "CLSHT": CLSHT, "SHTLST": SHTLST, "PRPT": PRPT, "RLS": RLS, "LSA": LSA, "AUD": AUD, "PITCH": PITCH, "STORY": STORY}

# V4.6.0: every document can choose its page style (the pictures behind the text); "Default" follows Settings, Page styles.
PAGE_STYLES = ["Default", "Plain", "Mountain", "Ridge"]
for _code, _sch in SCHEMAS.items():
    _i = next((n for n, f in enumerate(_sch) if f.get("k") in ("date", "currency")), 1)
    _opts = PAGE_STYLES + (["Slate", "Black"] if _code in ("PITCH", "STORY") else [])
    _sch.insert(_i + 1, T("doc_style", "Page style (the picture behind the text, Default follows Settings)", "select", opts=_opts, val="Default"))

SETTINGS_FORM = [
    HEAD("s_head", "Header and signature", "Printed on every document and invoice.", plain=True),
    T("header_lines", "Header lines, address (one per line)", "area", rows=3),
    T("header_red_lines", "Header lines in the accent colour (phone, website, one per line)", "area", rows=3),
    T("sign_lines", "Signature block (first line prints bold)", "area", rows=5),
    HEAD("s_brand", "Brand", "Choose the font for each role. Your own fonts (.ttf or .otf) go in the fonts folder, see Fonts below. Word uses the font installed on the computer that opens the file.", plain=True),
    T("font_title", "Title font", "select", opts=SAFE_FONTS, val="Arial Black"),
    T("font_sub", "Subtitle font", "select", opts=SAFE_FONTS, val="Trebuchet MS"),
    T("font_body", "Body font", "select", opts=SAFE_FONTS, val="Arial"),
    T("color_accent", "Accent colour (6 hex digits, no #)", val="FF0000"),
    T("color_dark", "Dark colour for table bars", val="111111"),
    T("color_price", "Price colour in proposals", val="2E9E5B"),
    HEAD("s_style", "Page styles", "The picture behind the text of each document. Mountain is one large faint mountain, Ridge is the ridge pattern with a red line. The Brand kit supplies the images.", plain=True),
    T("style_PROP", "Proposal", "select", opts=["Plain", "Mountain", "Ridge"], val="Ridge"),
    T("style_PITCH", "Director's pitch", "select", opts=["Plain", "Mountain", "Ridge", "Slate", "Black"], val="Black"),
    T("style_STORY", "Storyboard", "select", opts=["Plain", "Mountain", "Ridge", "Slate", "Black"], val="Slate"),
    T("style_LSA", "Agreement", "select", opts=["Plain", "Mountain", "Ridge"], val="Mountain"),
    T("style_RLS", "Release", "select", opts=["Plain", "Mountain", "Ridge"], val="Mountain"),
    T("style_PRPT", "Report", "select", opts=["Plain", "Mountain", "Ridge"], val="Plain"),
    T("style_CLSHT", "Call sheet", "select", opts=["Plain", "Mountain", "Ridge"], val="Plain"),
    T("style_SHTLST", "Shotlist", "select", opts=["Plain", "Mountain", "Ridge"], val="Plain"),
    T("style_AUD", "Audio notes", "select", opts=["Plain", "Mountain", "Ridge"], val="Plain"),
    T("wm_opacity", "Strength of the picture behind the text (percent, 2 to 25)", "num", val=8),
    T("wm_color", "Colour of the picture behind the text (6 hex digits, no #)", val="B8B8B8"),
    HEAD("s_inv", "Invoicing defaults", "Defaults for new invoices. Your company, tax number and bank accounts are in the Setup tab.", plain=True),
    T("default_currency", "Default currency for clients outside Switzerland", "currency", val="EUR"),
    T("ref_currency", "Currency of your original invoices (for the exchange rate)", "currency", val="EUR"),
    T("invoice_lang", "Default invoice language", "select", opts=LANGS, val="en"),
    T("date_format", "Date format in lists", "select", opts=["DD/MM/YYYY", "DD.MM.YYYY", "MM/DD/YYYY", "YYYY-MM-DD"], val="DD/MM/YYYY"),
    T("payment_days", "Payment term in days", "num", val=30),
    T("default_tax_note", "Tax note printed under the total (optional)", "area", rows=2),
    T("payment_note", "Extra payment instructions (optional)", "area", rows=2),
    T("epc_qr", "Put a SEPA QR code (EPC) on payment notices in EUR, so a banking app can fill in the transfer", "check", val=True),
    T("pay_note_other", "Payment instructions for clients in other countries (printed on the notice, for example bank details or how to pay)", "area", rows=3),
    T("pay_link", "Payment link, printed as a QR code on the notice (optional)"),
    T("pay_link_label", "Text next to the link QR code (for example Pay by card)"),
    HEAD("s_num", "Numbering and file names", "One pattern per document type. {YYYY} year, {YY} short year, {MM} month, {NNNN} counter (more N means more digits). The counter only grows.", plain=True),
    T("numbering", "Document numbers", "table", cols=[T("doc", "Document", ro=True), T("pattern", "Number pattern"), T("next", "Next number")]),
    T("file_pattern", "File name pattern ({number} {client} {project} {date})", val="{number}_{client}"),
    HEAD("s_scan", "Scans", "A small background task checks your scan folders about once a minute and tells you when a scan arrives, even if the program is closed. It uses no memory between checks.", plain=True),
    T("scan_watch", "Tell me when new scans arrive", "check", val=False),
    T("scan_folders", "Folders to watch (one per line). Empty means only the program's own inbox folder.", "area", rows=3),
    HEAD("s_look", "Look of the program", "The brand picture behind the screens.", plain=True),
    T("ui_pattern", "Show the ridge pattern faintly on empty screens and the Settings header", "check", val=True),
]
