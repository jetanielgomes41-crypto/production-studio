# Production Studio

Desktop program for Eiger Visuals: proposals, call sheets, shotlists, reports, releases, agreements, audio scripts and Swiss QR-bill invoices. Python, Flask and pywebview, built for Windows and Mac by GitHub Actions.

## Layout
- app.py, studio.py: launcher and program
- docs_build.py, docs_schema.py, clauses_i18n.py, invoice_pdf.py, pricelist.py: document engine
- templates/, static/, languages/: interface and language packs
- ProductionStudio.iss: Windows installer script
- docs/manual/: user manual PDFs (EN, FR, PT, ES)
- tools/: manual generator
- CHANGELOG.md: what changed in each version

## Build
Actions > Build Production Studio > Run workflow. Download ProductionStudio-Windows (exe and installer) and ProductionStudio-Mac from the run page.
