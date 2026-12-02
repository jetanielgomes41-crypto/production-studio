PRODUCTION STUDIO, version 1

Proposals, call sheets, shotlists, reports, releases, agreements, audio scripts and invoices.

HOW TO GET THE PROGRAM (GitHub build, no Python needed)
1. Create a private repository on github.com.
2. Upload ProductionStudio.zip to it as one file (Add file, Upload files). Do not unzip it.
3. Create the file .github/workflows/build.yml and paste the content of build.yml.
4. Actions tab > Build Production Studio > Run workflow. Wait for the green tick.
5. Download ProductionStudio-Windows or ProductionStudio-Mac from Artifacts.

Windows: run ProductionStudio-Setup.exe once. It installs for your user only and adds a Start menu entry and a desktop shortcut.
SmartScreen: More info > Run anyway. Your data lives in %APPDATA%\ProductionStudio (type that in the Windows address bar).
If you start the plain ProductionStudio.exe from the folder of an older version, the old data folders are copied to %APPDATA%\ProductionStudio once (nothing is moved or deleted).
If you use the installer, copy your old folders data, pricelist, documents, invoices_pdf and languages into %APPDATA%\ProductionStudio before the first start.
Mac: unzip on the Mac, right-click the app > Open. Data is saved in Documents/ProductionStudio.

FIRST START
The program opens on the Setup tab. Answer the questions: language, where you are registered, tax number,
how you invoice and your bank details. The other tabs unlock when you save.
Then open Settings for header lines, signature block, logo, fonts, colours and numbering patterns.

Your files: data (clients, history, settings), documents, invoices_pdf, pricelist, languages (add your own language packs).

PRICE LIST
The price list is the Excel file pricelist/pricelist.xlsx, one sheet per currency (sheet name = EUR, CHF, USD...).
The program reads it every time and writes every edit back to it in the standard layout, so program and Excel are the same list.
To use your own list: close the program, put your pricelist.xlsx in the pricelist folder, open the program.
Close the file in Excel before saving in the program. A dated backup is kept in data/pricelist_backups.
Name the three price columns in Settings (Price list).

UPDATES WITHOUT REBUILDING
Fixes to documents, invoices, price list logic, screens and language packs can be installed by copying files:
1. Find the folder "update" in %APPDATA%\ProductionStudio (Mac: Documents/ProductionStudio/update). It is created on first start.
2. Unzip the update file you received so its files land inside that folder. Overwrite if asked.
3. Close and reopen the program. Help tab shows the version and which update files are active.
To remove an update, delete its files from the update folder. A damaged update file is ignored and the built-in one is used.
Server code is in studio.py and can also be replaced by an update file. Only new libraries or changes to app.py (the launcher) need a new build.
Language packs: put .json files in the "languages" folder (a file with the same name as a built-in pack replaces it).
