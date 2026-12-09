# Production Studio

Desktop program for Eiger Visuals: projects, proposals, call sheets, shotlists, reports, releases, agreements, audio scripts, Swiss QR-bill invoices, an invoice and expense archive with search and exports, and a tax deadlines tracker with VAT suggestions. Python, Flask and pywebview, built for Windows and Mac by GitHub Actions.

## Layout
- app.py, studio.py: launcher and program
- records.py: projects, invoice and expense records, filing, search, exports, tax deadlines, VAT suggestion
- docs_build.py, docs_schema.py, clauses_i18n.py, invoice_pdf.py, pricelist.py: document engine
- templates/, static/, languages/: interface and language packs
- ProductionStudio.iss: Windows installer script
- docs/manual/: user manual PDFs (EN, FR, PT, ES)
- tools/: manual generator
- CHANGELOG.md: what changed in each version

## Updates
Each release has an UPDATE zip. In the program: Help > Install an update (or drop the zip on the window), then Restart now. Needs V2.0.0 or newer installed (V1.6.0 and V1.6.x cannot install V2.0.0 by zip, use the full download once).

## Build
Actions > Build Production Studio > Run workflow. Download ProductionStudio-Windows (exe and installer) and ProductionStudio-Mac from the run page.
