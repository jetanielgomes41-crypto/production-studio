# Production Studio versions

Install: V2.0.0 needs the full download, because the update installer built into V1.6.0 does not know the new records.py file. From V2.0.0 on, new versions can be installed with the UPDATE zip: Help > Install an update (or drop the zip on the window), then Restart now.

## V2.0.0
Main: Projects home screen and an invoice archive built in
- The program now opens on Projects. One line per project with budget, income, expenses and margin, per currency. A proposal creates its project by itself, and you can add one by hand.
- Project page: edit the project, see money by category, see every document, invoice and expense that belongs to it, and upload files such as a signed contract. Remove from project only removes the label.
- New Archive tab: file invoices and expenses with the PDF or a photo. One file per invoice, stored once in Clients/name/year or Suppliers/name/year. A project is a label, so moving an invoice into or out of a project never copies or moves the file. A running cost can be flagged Everyday. Expenses have categories and their own currency.
- Invoices made in the Invoice tab are filed as income automatically and can be tied to a project. Documents can be tied to a project from every document tab.
- Search across invoices, generated documents and uploaded files: text, type, client or supplier, project, category, currency, dates, Everyday only, No receipt.
- Export for the accounting firm: invoices only, income and expenses in folders by month, with an Excel list and a Check sheet for missing or changed files.
- Export per project: Internal (costs and margin) or External (no expenses, no margin) as a zip with an Excel list.
- Rename or merge a client or supplier: files move to one folder. Removed invoices and files go to a _Removed folder, never deleted outright. A file that is already filed is refused unless you confirm.
- Manuals in EN, FR, PT and ES have a new Projects and archive section. All new screens are translated.
- Install this version from the full Windows or Mac download (the update installer inside V1.6.0 does not know the new records.py file). Your data folder is kept. After this install, the UPDATE zip works for later versions.

## V1.6.0
Main: Install updates from a zip inside the program
- Help > Install an update: pick the UPDATE zip, or drop it anywhere on the window. The program checks it, installs it and offers Restart now. A zip that is not an update, an older one, or one that is already installed is refused and nothing is changed.
- Every release now has three files: the Windows zip, the Mac zip and ProductionStudio-V1.6.0-UPDATE.zip (changed files only, for Windows and Mac).
- An update in the update folder is used only when it is newer than the installed program, so an old forgotten update can never replace newer code.
- User manual updated: updates now use the zip.

## V1.5.0
Main: New icon and clean Windows and Mac downloads
- New app icon: document with a film strip down the side and the red record dot. Same icon in the program header.
- Downloads are published on the Releases page as one Windows zip and one Mac zip. Each unzips to one folder named with the version (ProductionStudio-V1.5.0-Windows, ProductionStudio-V1.5.0-Mac), no folder inside a folder.
- The version shown in the program (Help tab) now follows the release number.

## V1.4
- Data folder moved to AppData (Windows) and Documents/ProductionStudio (Mac). Old data is copied once, nothing is deleted.
- Windows installer (Inno Setup) next to the plain exe.
- New app icon and header icon.
- Build fix: lxml installed from a ready-made wheel.
- User manual in EN, FR, PT and ES (docs/manual).

Earlier versions (V1.2, V1.3) were kept in separate repositories and are replaced by this one.
