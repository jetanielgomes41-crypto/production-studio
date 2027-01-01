# Production Studio versions

Install: V2.0.0 needs the full download, because the update installer built into V1.6.0 does not know the new records.py file. From V2.0.0 on, new versions can be installed with the UPDATE zip: Help > Install an update (or drop the zip on the window), then Restart now.

## V4.7.14

Main: The program now carries its maker's mark and has motion. Settings > Motion has three levels: Off, Subtle (default) and Full. The program follows the system: if Windows or the Mac reports that animations are off, nothing moves, whatever is chosen here.
Mark: a start screen with the program name and "by EIGER VISUALS". It stays only until the program has loaded, and at least half a second so it can be read. The left rail shows "Production Studio, by EIGER VISUALS" and the version at the bottom. Click it to open About. Settings > Help > About shows the name, version, legal name and address from Settings, a copyright line, and a Licences list with the third-party notices. No source code or repository link. The exe properties now name EIGER VISUALS as the company and carry a copyright line.
Subtle: the page fades in when you change tab or section, the red marker on the rail slides to the chosen item, menus and pop-ups open softly, buttons react on hover and press, messages fade in, a thin red line runs across the top while something takes more than a quarter of a second to load, and Generate and Preview show a working dot and ignore a second click until they finish.
Full adds the themed moments: the ridge line draws itself on the start screen, a ridge climbs in the message line while a document or preview is built, a clapperboard closes when a document is generated, the preview opens like an iris, errors shake once and carry a peak-shaped warning icon. The empty project list shows a mountain line.
Tests run with motion off. New tools/motion_test.py.
Not in this version: the filed stamp, the update flag, the Archive app screens (they keep their own look), the quick-jump box and the unsaved dot.

## V4.7.13

Main: Archive, Documents: the document types (All, Proposal, Contract, Release, Call sheet and the others) are a menu on the left, as in the other pages, instead of a row of pills under the filters. The type list above is gone (the menu does its job). The Inbox no longer has its own Refresh next to the top bar's Refresh.

## V4.7.12

Main: The sub tabs of Documents, Media and Settings are now a menu on the left (as the Settings sections already were), and long pages show one section at a time. Fewer buttons on the surface, nothing removed.
Documents: the nine types are in the left menu. Generate and Preview stay on the card, Undo and Redo too. Reset all fields, Show documents folder and Edit the price list are under More.
Media: the library toolbar keeps Up, New folder, Rename and Delete. Move to, Copy to, Send to project, Show in file manager and Refresh folder are under More.
Settings: its eight views are the left menu. The section list inside Settings stays.
Taxes: a section menu: Deadlines (with your own obligations), Reports and exports (VAT worksheet, accountant bundle), Mileage log, Check a VAT number.
Billing: a section menu: Client, Document and lines, Original invoice and rate, Issued invoices. Generate, Preview and Reset stay visible in the first three.

## V4.7.11

Main: On the Brand page and on the payment notice and invoice, the red side line is thicker (about 5 pt) and runs only between the logo line at the top and the bottom margin. The dot grid is a block at the top right, inside the margins, level with the logo.

## V4.7.10

Main: Every document tab has a Preview button. It shows the page as a PDF before you generate: no number is used and nothing is filed, even with an empty form. It needs LibreOffice (free) or Microsoft Word on the computer.
All white Word documents (proposal, production report, call sheet, shotlist, release, agreement, audio notes) now use a new page style, Brand, as in the brand picture: dot grid top right, one thin red line down the right side, no red rule under the header. The Pitch and Storyboard keep their dark pages. Settings and each document can still choose Plain, Mountain or Ridge.
The blank Word stationery in the Templates folder includes the Brand page.
On the Brand page the header holds only the logo and the dot grid is clear: the address lines move to the foot of the page. The payment notice and the invoice no longer print the address block at the top, it is already in the From block.

## V4.7.9

Main: The payment notice and the invoice follow the brand picture. One thin red line runs down the right side, the dot grid sits top right, the title is large, the table has thin rules instead of a black band, the thick red line under the header is gone, and the website is printed bottom left.
The Swiss QR-bill page keeps its payment part untouched.
The dot grid keeps clear of the address block, and the red side line is a little thicker (2.4 pt).
Preview works without an original PDF, original number or rate.
The SEPA QR is larger and sits under a red heading with the amount and a plain warning: it works only if the bank supports QR scanning, otherwise use the IBAN.

## V4.7.8

Main: Preview the payment notice before you generate it. The new Preview button on the billing screen shows the real PDF (with the original attached) in the preview pane. Nothing is saved, the number is not used and nothing is filed.
The SEPA QR stays optional for every euro notice (Portugal, France, Spain, Germany and the rest), switchable on each notice.

## V4.7.7

Main: Billing now takes the quote from the project. Pick the project on a payment notice and it fills the amount, the currency and the exchange rate the proposal was quoted with, so the euro figure on the notice is the one you gave the client. The price stays fixed in the quoted currency (CHF, USD).
A proposal in another currency now always prints its euro equivalent for the record: when the rate box is empty the ECB rate of the proposal date is fetched and saved with the proposal. If the ECB cannot be reached you are told to type the rate or untick the line.

## V4.7.6

Main: A notice in your client's currency (CHF, USD) for a euro original now carries the SEPA QR for the euro amount of the original, so a client without a CHF route can pay the exact euros by scanning. The exchange rate fields disappear when the notice is in the same currency as the original (for example a Portuguese or EU client in EUR).
When your setup says the invoices come from the Portuguese program, the billing screen speaks of payment notices (heading, number, button, list), has no tax lines and no extra lines, only the amount to pay.
Switch per notice stays: the SEPA checkbox reads "for the euro amount of the original" in that case.

## V4.7.5

Main: The program now tells you when an update zip is waiting. When it opens, a window says "Update V... is ready" with Install now and Later. Help has a new button, Check for updates, that shows which folders were searched when nothing is found.
It looks in Downloads, Desktop and Documents (also inside OneDrive and iCloud) and accepts names like "...-UPDATE (1).zip", "...-UPDATE.zip.zip" and "Production Studio V4.7.5 UPDATE.zip".

## V4.7.4

Main: You can type in every project list. Click the field and write part of the name, the client or the group (ongoing, done, archived) and the list narrows as you type. Arrow keys and Enter pick, Escape closes, a second click closes.
Where: project fields on Invoices, Documents, Archive, Search, Inbox, Media and Resolve, the category filter and the "which invoice does it settle" list.
Accents are ignored (type "lumiere" to find "Lumière").

## V4.7.3

Main: Menus close when you click their button again, Left and Right keep working after you click a slide button, and Billing is its own top tab.

- Slide, Insert and the "..." buttons: a second click closes the menu. The font field: a second click hides the list.
- Slide buttons keep the keyboard focus after a click, so the arrow keys move between slides straight away. The keys now work anywhere on the page while a pitch is open and no text field has the focus.
- Billing moved out of Documents into its own top tab next to Documents.

## V4.7.2

Main: Menus open everywhere, the font list floats over the page with real previews and every installed font, slide arrow keys work, backgrounds can be changed, and the storyboard and shotlist pull from each other.

- Fixed: the menu element lived inside the Media Manager, so right click menus, the Slide and Insert menus and the "..." menus on repeated blocks never showed anywhere else.
- Font picker: a list that floats over the page (above the field when there is no room below), filtered while you type, arrow keys and Enter work, every font shown in its own face. Used for the deck title and body fonts and for each text box.
- Fonts: the list now reads every font installed on the computer (Windows registry, per-user and collection .ttc files included). The canvas loads the real font file, the same one the PDF uses.
- Slide buttons: Left and Right (also Page Up, Page Down, Home, End) move between slides.
- Background: double click an empty part of a slide (or use Slide, Background, or right click) for colour or a picture; a picture can be removed again.
- Storyboard and shotlist: open one for a film that already has the other (same project or same title) and a bar offers to pull its shots. Pictures, sizes, movements, notes and sound come across by act, scene and shot number; what you typed stays.

## V4.7.1

Main: Right click, touch and trackpad work on the new features, and the pitch canvas toolbar is now menus instead of a row of buttons.

- Menus can have submenus (they open in place, so they work with mouse, trackpad and finger).
- Every list row (clients, projects, price list, archive and search results) shows its own actions on right click or press and hold.
- Form tables: right click a row to duplicate, move or remove it. Picture fields: right click a thumbnail to move or remove it.
- Pitch canvas: Slide and Insert menus, right click on a slide, object or slide number, Arrange menu, undo and redo (Ctrl+Z, Ctrl+Y), Ctrl+D duplicates, Enter edits, double tap on a touch screen, bigger resize handle on touch screens.
- Fixed: press and hold stopped working on a text after it had been edited once.
- The pitch form says "Generate slides (PowerPoint and PDF)".

## V4.7.0

Main: The Director's pitch is now a slide deck you build on a canvas, saved as an editable PowerPoint file and a PDF.

- Canvas editor: move and resize every picture, text box, rectangle and circle by dragging. Double click a text to type, a picture box to add a picture, drop a file on it. Arrow keys nudge, Delete removes.
- Layouts from the Enoport style: Cover, Text, Act, Visual reference, Interviews, Contact, Thank you, Blank. A new pitch starts with ten slides in that order.
- Fonts: any font installed on this computer, chosen per deck (title and body) or per text box. The PowerPoint file names the font; the PDF embeds it when it is a TrueType file, otherwise it falls back to Carlito and the app says which font was missing.
- The PowerPoint file is written without extra libraries, so it opens in PowerPoint, Keynote and Google Slides with all objects editable.
- Removed: the Word version of the pitch.

## V4.6.0
Main: the brand in the documents and in the program, a Settings page with a menu and search, a SEPA QR on payment notices, Director's pitch and Storyboard, and a scan notification.
- Page styles for every document: Plain, Mountain (one large faint mountain behind the text), Ridge (the ridge pattern and a red line). Chosen per document, with a default per document type in Settings, Page styles. The picture is a real Word floating picture repeated on every page, so Word users can restyle it. The proposal PDF uses the same style.
- Settings: a menu on the left with nine groups, a search box, a Save bar that stays visible with a dot when something is unsaved.
- Brand kit (Settings, Brand): your own logo for dark pages, mountain, ridge, dot grid and cross images (the Eiger Visuals ones are the default). The images are recoloured from the brand colours. "Make the templates" writes blank Word stationery in five styles to the Templates folder, to use outside the program. They are also made on first start of each version.
- Payment notice: a faint dot grid at the top and a red line at the right edge. For notices in EUR with a bank account, a SEPA (EPC) QR code is added so a banking app can fill in the transfer. It can be turned off in Settings, Invoicing and payment, or for one notice. A payment link can be printed as a QR code, and a free text for clients in other countries. The text still says the document is not an invoice. A notice with or without a project is filed as income in the archive.
- Documents, Director's pitch: sections you include or leave out, pictures per section (drop files, reorder), a cover picture, a visual board in viewfinder frames. Word file, landscape, black or slate pages.
- Documents, Storyboard: Act, Scene, Shot with a picture, description, shot size, movement and sound; panels per row 2 to 4. "Make shotlist from storyboard" fills a shotlist and keeps the frames in a Frame column.
- Scan notification (Settings, Scans): a tiny scheduled task (Windows Task Scheduler, or launchd on a Mac) checks the watched folders about once a minute and shows a notification for each new scan, also when the program is closed. When the program opens it offers to add the waiting scans to the inbox. The files stay in the scan folder until you accept.
- The ridge pattern shows faintly on the program background; one switch in Settings, Look of the program.
- Page styles Slate and Black are only for the Pitch and the Storyboard, because the other documents print black text.

## V4.5.1
Main: discounts in the proposal, per line and on the whole project; the price to pay is always green and discounts are red.
- Proposal, Pricing table: a new Disc. % column per line. In the one-total mode the discount lowers the total; in the itemized mode the line shows its price and the red percent.
- Discount on the whole project (for example a bundle): choose Percent or Amount, a value and a name. The proposal prints Subtotal, the discount in red with the amount taken off, then the total after the discount. The same in the Word file, the PDF and the live total in the form.
- The total to pay is green in every mode (the itemized table used a red band before). Red is kept for discounts.
- The Commitment discounts table now applies to the total after the project discount.
- The project started by a proposal gets the fee after the discount, also when no general total was typed.
- Price list: the name and detail in a language start empty and show the main name as a hint. When you change the main name, a language name that was equal to it changes too; one you wrote differently stays.

## V4.5.0
Main: a new Price list page with markets, sections, Excel import and crew linked to the list; Entities moved to Settings.
- Markets: the price list is now one list per market, each with its own currency (Portugal EUR, Switzerland CHF, and any market you add: UK, USA, Spain). Two markets can share a currency. Prices are never converted between markets. The conversion of invoices (CHF quote to EUR at the ECB rate of the day) is unchanged.
- The Price list page has a market switch, search, and sections (Services, Monthly packs, Quarterly packs, Add-ons, Crew and third party, Other). One line per row; a click opens the details, the translations, the type, the internal switch and the code. A dot shows when something is not saved.
- Packs can list their contents ("2 x Shoot day; 6 x Social reel") and suggest their price from the services of the same market. The price is still yours to set.
- Excel: the file has one sheet per market with the currency in a column. A Portuguese company's old EUR and CHF sheets are renamed Portugal and Switzerland. Excel, Bring in a price list: a file from another program (any column names, a title above the table, a market or currency column, only translated names) is read, you check the columns on a mapping screen, and it is rewritten in the program's layout. The original is kept in data/pricelist_backups.
- Crew and gear: a crew member can be picked from the crew and third party rows of the price list, which fills the role and the regular rate. Both stay editable.
- Entities moved: Settings, Entities has its own item. The card is no longer under Settings, Archive.

## V4.4.0
Main: own productions, entities (independent or company) and optional starting funds.
- Own production: a new kind of project for what you make with your own money (spec ad, commercial, documentary). It has no client, proposal, payment plan or invoicing, four steps (pre-production, shoot, post-production, delivered) and its own reference (EV-OWN-2026-001). Everything you spend counts as money put in, against an optional budget. Revenue (a sale, licensing, a platform payout) is added on the last step with its source. You can change the kind of a project later, in Edit; nothing is lost.
- Entities: the profit page has a Books card for one entity at a time (independent or company), with income and costs that were paid, without VAT. A new entity starts on a date you choose (for example when the company opens) and the one that was open ends the day before. Nothing is deleted or moved: every document belongs to the entity of its date. Settings lists the entities.
- Starting funds are optional on every entity (your savings, or the opening capital of a company). Without them nothing changes and there is no funds line. With them the Books card shows funds left (starting funds plus income received, minus costs paid, plus money you put in, minus money you take out) and months left at your recent spend. Money you put in or take out (capital, owner loan, withdrawal, salary, dividend, loan paid back) is its own list and never counts as income or cost.
- The Books card also lists the own productions: put in, earned back, still open.
- This is a management view. Your accountant's figures stay the legal ones.

## V4.3.6
Main: fixes the start error of V4.3.5 ("No module named cProfile").
- V4.3.5 used a tool that the Windows program does not include, and stopped at start. The first screen update is now followed with a sampler that needs nothing extra, and its result goes to startup_times.txt.

## V4.3.5
Main: the first screen update is profiled and written to startup_times.txt, to find the slow step.
- Nothing else changed.

## V4.3.4
Main: Settings, Help shows the program's data folder and opens it.
- The folder holds studio.log and startup_times.txt. The path is written under the version line, with a button to open it.

## V4.3.3
Main: the first screen no longer waits for the inbox, and the start writes a timing report.
- Projects (and the other first screens) are shown as soon as the program state is loaded. The inbox is read after that.
- startup_times.txt, next to studio.log, lists each step of the start with the seconds since the program began: window, archive engine, first screen update, first screen shown, inbox. It is rewritten at every start.

## V4.3.2
Main: the faster start of V4.2.3 and the phone features of V4.3.1 (Eiger Monitor) in one version.
- Nothing else changed. If you installed V4.3.1 or V4.2.3 on its own, this one carries both.

## V4.3.1
- Name the clips for Resolve: takes recorded on the phone itself (Eiger Monitor V1.3.0) are found by their file name. Takes from the camera's card are still found by their recording time, and both can be in the same folder.

## V4.3.0
Main: shotlists go to the phone and come back. The Eiger Monitor app opens the shoot by QR code, and the takes, stills and report return to the project.
- Shotlist: a Camera section set once for the shoot (frame rate, picture format, log, two cameras or separate sound), and a Camera column for the shots that differ. Both are printed.
- Send to phone: shows a QR code on the same Wi-Fi, or saves the file for Quick Share, AirDrop, a cable or a message. A .cube look can go with it.
- Receive from phone (in the shotlist and in Shoot days of the project): stills go to the project media, the shoot report to its documents, and the Take column shows how many takes there are.
- Start the production report from the results, with the filmed and the missing shots already written.
- Name the clips for Resolve: finds which clip is which take by its recording time and makes a metadata file for DaVinci Resolve.
- The connection exists only while the code is on the screen, only on the local network, and closes by itself after 15 minutes.

## V4.2.3
Main: faster start of Projects and Archive on Windows.
- Every screen update opened the archive database about 160 times and each time checked its structure, its folders and wrote a test file. This is now done once per run, and the folder check once a minute.
- The scan-reading (OCR) check no longer retries a failed import on every update.
- A screen update that takes more than 1.5 seconds is written to studio.log with the number of projects and documents, so a slow start can be traced.

## V4.2.2
Main: the list of projects and the archive open much faster when there are many documents.
- The project list asked every project for its invoices and costs without an index, and looked up the same words again for every document. On a test archive of 150 projects and 3000 documents, loading the screen went from about 5 seconds to under 1 second.
- Indexes are made once, by themselves, for the tables that belong to a project.

## V4.2.1
Main: an invoice in Swiss francs is no longer read as euros, the same number no longer blocks an invoice with another amount, and the Inbox shows where the invoice already filed is and lets you open it.
- Currency: the code on the total line is the invoice currency. A CHF invoice that mentions EUR somewhere (a conversion note) stays CHF.
- Same number: an invoice with the number of one already filed is treated as a duplicate only when the amount is the same. Old invoices from before the program that share a number with another client's invoice are filed normally. The same file is always caught.
- The "already in the archive" notice says whether it is the same file or only the same number, shows client, amount, date, project and folder, and has Open the filed invoice (change its number, client, amount or project, or take it out), File anyway and Discard.
- Invoices you issue: the client is taken from the project when you leave it empty, and the field is called Client (Supplier for expenses).

## V4.2.0
Main: old-project import without errors, every client filed as a client, a right-click menu for projects that were not accepted, a Calendar tab, Reports with clickable insights and printing, and post-production by shoot day.
- Old projects: ticking "delete the originals" no longer gives an error. The confirmation returns to the window with everything you typed if you cancel.
- The client typed on an old project, a proposal or a new project is saved as a client and shows in Clients and suppliers. At every start the program looks at what was filed before and adds every client of a project that is missing, without touching what you saved.
- Not accepted and closed projects have a right-click menu: open, accepted after all (brings it back and confirms it), reopen, and delete when the project has no documents.
- The Make a document button is gone from the list of projects (Documents does that). The Back button in the header is gone. Calendar is its own main tab.
- Reports: clickable figures for proposals, production and money, a chart by month, top clients, costs by category, locations, pipeline and types. All years or one year. Print as PDF or export to Excel.
- Retainers: the invoice made from a retainer line marks that period as done.
- Costs and mileage are available from Confirmed to Delivered (flights and hotels before the shoot, costs after it), with a total line. The fee card no longer overflows.
- Notes: double-click to edit, right-click to edit, copy, make a task or remove.
- Shoot days: add several days at once. In Post-production, each shoot day has its own steps (footage copied, selects, rough cut, final) with the date kept.

## V4.1.0
Main: the program knows every kind of document, asks each one only for its own fields, adapts to Portugal, Switzerland or both, keeps every proposal in the client's folder, and rearranges the archive by itself when the folder structure changes.
- Document kinds: invoice, invoice-receipt, simplified invoice, receipt, credit note, debit note, sales slip, quote or pro forma, contract, other; for payments: bank transfer, direct debit, payment to the State, bank statement. Each has its own required fields. A receipt, a sales slip or a payment proof is no longer held back for a missing invoice number, and a bank statement or a payment to the State is no longer held back for a missing supplier.
- The Inbox form and the single editor start from the kind of document. The kind chosen decides what is marked as required, what the number is called (invoice, receipt, credit note...), whether it counts as paid, and whether it settles or corrects an invoice. A one-line help text says what the kind is and does. A cost chosen in the Inbox used to be filed as "invoice" whatever it was: the kind read from the document or chosen is now what is filed.
- A receipt or a bank transfer links to the invoice it settles (the invoice becomes paid). A credit note or a debit note links to the invoice it corrects without paying it. The credit note counts as a negative amount.
- Project documents and papers of a person or company are no longer asked for an invoice number or an amount.
- The setup decides what you see: with Portugal only, Switzerland only, or both, the kinds of document offered, the name of the tax number (NIF, UID/IDE number, both) and the currency symbol on lists, totals and forms follow it.
- Every proposal is also kept in the client's folder (Clients / client / Proposals / year), accepted or not. The copy follows the proposal when it is edited, moved, removed or restored, and goes away if the document stops being a proposal. Not accepted proposals keep their project in Archive / year / Proposals not accepted as before.
- Old folders: a folder that holds only a proposal starts at Proposal sent, like a project started from Documents. A proposal left for more than three months is offered as Proposal not accepted. A folder with a contract or a call sheet goes ahead as before.
- The archive follows its folder structure. When the folder language, the month folders, the file names or the date format change (or a new version changes where things are kept), every document is moved to match, one by one, with the same checks as a filing, and every copy is verified before and after. Nothing is deleted. Settings, File names has a button to do it at once and shows what was done. Folder language can now be French or Spanish too.
- Inbox: the File button no longer waits for you to leave the field you are typing in.
- New test tools/doc_model_test.py (every kind of document filed with only its own fields, relations, Inbox rules, markets, proposals, old folders, reorganization, and the screens).

## V4.0.0
Main: one editor for every document, thumbnails to see all documents, a way to delete discarded files for good, and the Inbox no longer loses what you type.
- One editor: Archive Documents, Invoices and the project Files window all open the same "Edit, classify and read" window. A filed document can be changed to any other kind (cost, income, payment, project document, client or supplier document) as many times as needed. The old limited "Correct invoice" window is gone. The side panel has one Edit button instead of two.
- The editor for a payment says which invoice the transfer pays.
- Thumbnails: the project Files window opens on thumbnails of every document in the project (list view one click away, remembered). The Archive Documents list has the same Thumbnails and List switch.
- Removed and discarded: one window from every Archive tab. Each removed document can be restored or deleted for good, several at once, or the whole list emptied. Files discarded from the Inbox are listed too, with Put back and Delete for good. Changing a document's kind no longer leaves a copy in the removed list.
- Archive Documents: right-click on a row opens the full menu. Selecting rows offers Export, Move to another project and Remove (with Undo).
- Inbox: a client or supplier typed by hand is kept, and clicking from one field to the next no longer drops what you type. Picking a known client fills the tax number and category, the list closes and does not reopen when you click the tax number. Enter files the document. Same-name entries (one with tax number, one without) are shown once.
- Empty Add note, Add task, Add hours, Add trip and New lead now put the cursor in the missing field instead of doing nothing or failing.
- New checks: tools/click_audit.py and tools/shell_click_audit.py click every button of every screen; tools/inbox_party_test.py covers the Inbox typing and picker flows.

## V3.12.0
Main: the program works with a finger as well as a mouse, and the repeated buttons are merged.
- Touch screens: press and hold on a row, a card or a calendar day opens the same menu as a right-click, in both the shell and the Projects and Archive frame. On a touch screen buttons, fields, checkboxes and menu items are bigger. The menu stays on screen and can scroll.
- The calendar menu showed two raw words instead of "Add a task" and "Add a tax deadline". Fixed in English, Portuguese, French and Spanish.
- Documents tabs: every repeated item (agreement clause, call sheet day, shotlist row, note and so on) had four or five buttons. Each now has up, down and one "..." menu (add one after, reset, remove), also on right-click or press and hold. Agreement: 70 buttons became 28. "Reset section" is a small ↺ and also on right-click.
- Settings: the sub-tab "Settings" is now "General"; the two "Open the folder" buttons say backup folder and archive folder.
- Project costs and documents: "Link an existing file" and "Add" were separate buttons repeated on every page. One "+ Add" menu now offers a file from this computer or a file already in the archive.
- Project page: one Files button that shows how many documents the project holds, the second "Open the calendar" button is gone.
- Archive, Invoices: Excel, Send to the accountant and Import from Invoice Archive are now one menu "Export and import".
- The layout check now also reports raw translation keys left on screen and runs at two touch sizes.

## V3.11.2

Main: One editor for every document, with the file beside the fields and a button to read it again. An All documents list in every project.

- Right-click on any document, on any stage, in the archive panel or on a cost line: "Edit, classify and read" opens one editor with the file on the left and every Inbox field on the right: what it is (cost, income invoice, payment proof, project document, supplier, client or person document), date, number, party, tax number, amounts, VAT, category, project, validity and note. Read the file again fills the fields from the file the way the Inbox does.
- The party field says what it is: an income invoice asks for the Client and shows our company as "Issued by"; a cost asks for the Supplier and shows our company as "Billed to".
- Every project has All documents (button on each stage and first tab of Files and links): every paper, cost, income invoice and payment proof of the project in one list, with search, a kind filter and the full right-click menu.
- A stage with no required documents but with papers filed in it no longer says "asks for no documents".

## V3.11.1
Main: Documents inside a project can be edited, reclassified, moved and removed, with full right-click menus. One list of everything that waits on someone else, and one backup instead of two.
- Right-click on any document of a project, or on the unclassified list: Open, Show in folder, Edit details, Change classification, Move to another project, Take out of this project (costs and income, they stay in the archive), Remove as duplicate, Remove from archive, and the task link. Edit details changes type, date, party, number, validity, amounts and project. Removal moves the file to the removed folder and Undo brings it back.
- Archive panel: Change what it is / edit everything. A document read wrongly (an income invoice read as a project paper, a cost read as a supplier's document) can be turned into a cost invoice, an income invoice, a payment proof, a project document or a supplier, client or person document, with every Inbox field. The same file is filed again as the new kind, its links to payment plan lines, tasks and receipts follow it, and the old record goes to the removed folder. The same item is in the right-click menu of project documents.
- Cost lines of a project: Edit and a menu button on each line, and the right-click menu has every action of a document (edit details, change what it is, move, mark paid, task, take out, remove as duplicate, remove). The old two-choice window is gone.
- Fixed: restoring a removed supplier, client or person document from the removed list failed.
- The unclassified list has Edit and a menu button on every row, plus Remove selected and Move selected to another project for many documents at once.
- Money opens with Waiting on others: proposals without an answer, signed copies not back, deliverables waiting for approval (with who they were sent to and how many days ago) and late invoices. Each line opens its project.
- The automatic backup and the archive's backup are one: the archive screens show the same last backup time, tell you whether the automatic backup is on, and have a button to its settings.
- Dates in the archive backup line follow your date format.
- Check job on GitHub installs ffmpeg for the media tests.

## V3.11.0
Main: Leads with follow-up reminders, proposal acceptance, project templates, crew and gear, time and mileage, money (overdue invoices, reminders, retainers, bank statement, cash view), profit reports, automatic backup, update finder and a notification bell. Also fixes found in the audit.
- Leads (Projects > Leads): companies you write to, a contact log (email, call, meeting, reply), the next follow-up date, a follow-up email in four languages. A lead turns Won when its proposal is accepted. Alerts for follow-ups that are due.
- Proposal: validity in days (printed under the reference and saved on the project), a PDF to send, a new version keeps the old file as -R2, -R3. A proposal links the lead of the same company.
- Acceptance card: The client accepted confirms the project and writes the date. Agreement, release and payment plan buttons, a Signed copy received tick per document.
- Project templates and a template choice when you start a project: type, payment plan, deliverables, starting tasks, crew.
- Crew and gear (Settings): saved people with role, rate, contact and kit, gear in kits. A project's call sheet and shotlist fill from its shoot days, crew, kit, locations and deliverables.
- Time and mileage cards on the project. The margin shows the result after time and trips. Mileage log and CSV in Taxes.
- Delivery steps: Sent today, Approved today, who it was sent to and a download link. When every deliverable is approved, the program offers the Paid stage.
- Money (Projects > Money): unpaid invoices with reminders in three levels, retainers (monthly, quarterly, yearly) that tell you when to invoice, a bank statement CSV matched to invoices, and a six month cash view.
- Reports (Projects > Reports): profit by client, by type of project and by project, hours and result per hour.
- Foreign amounts are converted at the ECB rate of the document date in project figures.
- Taxes: Accountant bundle (the month's invoices in one zip with a list) and the mileage log.
- Automatic backup (Settings > Storage): daily or weekly, folder, how many to keep, back up now.
- A bell in the header shows what needs attention and finds a newer UPDATE zip in Downloads, Desktop or Documents to install.
- Audit fixes: invoices you issued are read as income, a payment proof is matched to its invoice, recibo verde is read, documents made in Documents no longer move the stage, empty documents are refused and take no number, numbering is EV-CODE-YEAR-NNNN, duplicates by content and 0 MB lists everything.
- The program checks itself before release: a start-up self-test runs from source and in the built Windows and Mac programs.

## V3.10.0
Main: Project costs can be removed or unlinked, existing files are linked instead of copied, a fully invoiced project no longer offers a new invoice, the project fee shows where it came from, and unclassified papers are found and alerted.
- Cost lines have a visible Remove button. It asks: unlink from this project (the invoice stays in the archive) or remove it from the archive.
- Files and links button in the project: search the archive, or the project's own folder first, and link what is already there. Recognition is by content (PDF) or by the picture inside (images), so a file already in the archive is linked, never copied. Adding from elsewhere stays as the last option and files each document once.
- The same Link an existing file choice is in the task form: the task keeps the link to that file.
- When the fee is fully invoiced there is no Make invoice button (a notice and Make another invoice anyway instead). When invoices exceed the fee, a red notice offers Correct the fee.
- Project fee shows its source (proposal reference, import, or typed), can be edited and cleared.
- Papers without a type or without amounts are listed in the project (banner with Classify) and raise an alert in the inbox. Classify them in one place from the Files and links window.

## V3.9.2
Main: Fixes the Library drive panel styling that the new Duplicates panels changed by mistake, and tests that a folder pair also leaves the Duplicates list once you choose a side.
- The Library side panel (drives) kept the dark Duplicates panel look from V3.9.0 and V3.9.1. It has its own look again.
- By folder: pressing Keep this folder removes that pair from the list, like the by file view. Show them brings it back.

## V3.9.1
Main: The Back button now goes one level up (detail page to its list, sub tab to the first sub tab) and Duplicates hides the groups you already decided.
- Back button in the header names where it goes (for example Back to Library). From a project, person, template, contract or agreement page it returns to its list; from a sub tab (Duplicates, Single copy, Calendar, Clients...) it returns to the first sub tab of that tab; it closes an open window first. On the first sub tab it is idle.
- Duplicates: a group disappears from the list as soon as you choose which copy to keep, by file, by folder pair or with the smart rule. The list keeps only what still needs a choice. A bar above the list shows how many decided groups are hidden, with Show them / Hide them. When every group is decided the list says so and the marked copies wait in the action bar.

## V3.9.0
Main: Media checks by eye (thumbnails, open file, show in folder, large preview), a clearer Duplicates by folder layout, and a Back button with close buttons and Escape across the program.
- Thumbnails of photos and videos in the Library, in Duplicates (by folder and by file). Click a picture for a large preview with Open file and Show in folder. Videos need ffmpeg on the computer or the built in decoder; files with no picture (audio, camera raw) show the plain icon.
- Open file and Show in folder on every copy, Open this folder on each side of a pair, Open folder in Single copy. Double click on a file in the Library now opens the file itself; Show in folder selects it in Explorer or Finder.
- Duplicates by folder: A and B are two separate panels, each with its own Keep this folder button and Open this folder button, plus a small preview strip. Show the files sits above both.
- Back button in the header goes one level up and names where it goes (for example Back to Projects). From a project, person, template, contract or agreement page it returns to its list; from a sub tab (Duplicates, Single copy, Calendar, Clients...) it returns to the first sub tab of that tab; it also closes an open window or the inbox work view. It is greyed out when you are already at the top.
- Every window has a close button (top right) and closes with Escape, in the program and in the Projects and Archive frame.

## V3.8.0
Main: the Media tab is rebuilt as a file manager with real duplicate tools, and every client and supplier box is now a search that fills in the tax number.

- Library (was Drives): drives on the left with space, scan state and Scan, a folder list on the right with path, filter, sort and a toolbar. New folder, Rename, Move to, Copy to, Delete (to the Recycle Bin), Send to project, Show in file manager, Refresh folder. Drag files onto a folder, a path segment or a drive to move them (hold Ctrl to copy). Right click menu, Delete, F2, Enter, Backspace and Ctrl+A work as in a file manager.
- Moves inside a drive are renames. Copies and moves between drives are copied with a checksum, the source is removed only after every file arrived, names never overwrite, and free space is checked first.
- Enter in the filter box searches all registered drives. Folders and files that have a copy elsewhere carry a DUP badge, project media folders show the project.
- Duplicates: summary tiles, filters (drive, name, kind, size), By folder view that shows which two folders hold the same files with Keep A or Keep B in one click, By file view with a chip per copy, a smart rule for which copy stays (best placed, a chosen drive, newest, oldest) and one action bar. Move to review folder or Delete to Recycle Bin. Before any copy is touched its content is compared with the copy that stays, a copy that differs is left alone and reported. One copy of every file always stays.
- Single copy: tiles, a list per folder, Copy to another drive and Show in Library.
- Project media: use an existing folder as the media folder, Show in Library, cleaner layout. Send to project from the Library links a folder or moves or copies the selection into the project media folder.
- Every client and supplier box is a search: click to see the saved names, type to narrow by name or tax number, choose to fill the tax number (and for clients the address and language). Done on Billing, the project page, the Invoice Archive form, the inbox, batch edit, rename and the document client field. The dropdowns are gone.
- Old project import: the client box searches the saved clients and suppliers, the tax number fills from the saved record (also from the Production Studio clients and suppliers, which the archive engine now knows), and a known tax number fills the name.
- New tests: media_fs_test.py, party_search_test.py, and a rewritten media_ui_test.py.

## V3.7.0
Main: the old project import hands the files it is not sure of to the inbox, and can delete the originals once they are safely filed.

- Files the import cannot classify (unknown type, invoice with no readable amount, a file that failed to file) are copied to the inbox, tied to the old project, with its folder name as a hint. The inbox marks them "old project" and files them into that project when you say what they are. The tie survives a restart.
- Files the import is sure of are filed straight into the project, as before. The result list says how many wait in the inbox.
- New option on the import: after filing, delete the originals from this computer. An original is deleted only when the archive or the inbox holds a file with exactly the same content. Footage, photos that were not copied and anything that could not be verified stay. Empty folders are removed. A folder dropped on the window is a copy, so nothing is deleted there.
- Your originals are never touched unless you tick that option.

## V3.6.2
Main: the History card is gone from the project page.

- Removed the History list from the bottom of the project page. Notes stay. The history of each document, inside the document preview, stays.

## V3.6.1
Main: projects you already closed or cancelled can be moved to "Proposal not accepted".

- The "Proposal not accepted" button also shows on closed and cancelled projects. The folder moves from Archive to Archive, year, Proposals not accepted. Nothing else changes.

## V3.6.0
Main: a proposal that was not accepted can be closed as such. It leaves the active list, keeps the client and every document, and can be reopened.

- New button "Proposal not accepted" in the header of a project that is still at the Proposal sent step, with an optional reason that is saved as a note.
- Projects has a third tab, "Not accepted", next to Active and Closed. Closed no longer mixes them with finished jobs.
- The folder goes to Archive, year, "Proposals not accepted". The proposal, quote and all other files stay inside it, and the client stays in the client list and on the client page.
- The project list in the other tabs has the status "Proposal not accepted" (filter and project pickers).
- Reopen puts the project back in Projects at the same step if the client comes back.
- New tools/declined_test.py runs in the build.

## V3.5.2
Main: amounts on Swiss invoices are read correctly, and the old-project import warns about amounts it is not sure of.

- Fixed: a total written with the curly apostrophe or a no-break space (1’250.00, 3’420.50) was read without its thousands (250.00, 420.50). Swiss "1'250.-" and "480.-" are read too. Affects the invoice reader everywhere.
- Old project import: an invoice with no amount, or an amount under 5, is filed as before but listed in the result as "amount to check", with the file name.
- New tools/amount_test.py runs in the build.

## V3.5.1
Main: every task link now reacts both ways. Shoot days, invoices and calendar events join payments, costs and deliverables.

- Shoot day: a tick box marks it as shot. Ticking a task linked to a shoot day marks the day shot, and the other way round.
- Invoices and receipts of the project: ticking a linked task marks the invoice paid, and paying it ticks the task. Other documents stay a pointer, and the task form says so.
- Calendar events: they can be chosen in the task link list, shown with a task mark in the project calendar, and ticking the task marks the event done. Right-click an event of the project for "Add a task about this".
- Right-click on any document row of a step or the contracts list: open it or add a task about it.
- tools/links_test.py covers all of these, with an invoice from the archive.

## V3.5.0
Main: the project page is reorganised. Calendar, shoot days, deliverables, media, budget, costs and contracts now sit inside the step they belong to, and tasks, payments, costs and deliverables talk to each other.

- No more loose tabs beside the steps. Proposal: budget. Confirmed: payment plan (the deposit) and contracts. Pre-production: calendar. Shoot: shoot days, photos and videos, costs. Post-production and Delivered: deliverables and the link to the Media manager. Paid: payment plan, fee and margin summary, costs. Old links and alerts still open the right step.
- Payment plan: click a line to edit it, right-click for the menu (edit, paid, make or open the invoice, add a task, duplicate, remove). A tick box marks a line paid, with the date. Saving the plan no longer loses the paid mark or the tasks.
- Costs: can be entered as not paid yet, with a due date, and ticked paid later (also invoices filed as costs). Right-click for edit, paid, add a task, open the document. The summary shows what is still to pay.
- Tasks: every task can point at a payment line, a cost, a shoot day, a deliverable or a document. Click the link chip to jump there. Ticking a task marks a payment or cost paid or a deliverable delivered, and the other way round (a paid invoice ticks its task). "Receive the deposit" and "Receive the payment" follow the plan by themselves.
- Right-click on shoot days and deliverables: edit, add a task, mark delivered or approved, +1 round, remove, open the calendar or the Media manager. A small mark on a row shows it has tasks.
- Texts in EN, PT, FR and ES. New tools/links_test.py runs in the build.

## V3.4.0
Main: Media manager. Know where every file lives, organise drives, keep project footage in order, edit fast on this computer, and link to DaVinci Resolve. Menu: Media.

- Drives: register each SSD, HDD or NAS folder once. A small marker file on the drive makes the program recognise it again even when the letter or name changes. Scan to see what is on it, browse folders with sizes. Removing a drive from the list never touches its files.
- Duplicates: finds files with the same name and size across all your drives, then checks the real content before anything is touched. Tick the copies to remove: they go to a review folder or the recycle bin. One copy always stays, and a file whose content differs is never removed.
- Single copy: shows the folders that exist on only one drive, so you know what has no backup.
- Project media: creates Projects/REF Title with 01_Footage to 08_Docs, a folder per shoot day from the project calendar and per camera. Link a project to its drive.
- Offload: copy a card or folder to the project and to extra places, every file checked byte by byte. The program tells you when two checked copies exist and the card can be wiped. Every copy is logged per shoot day.
- Edit on this computer: check out a project to the fast internal disk, edit, then check in. Only new and changed files go back, nothing is deleted on the drive, and the local copy is cleared only when everything is verified on the drive.
- DaVinci Resolve: send the project (bins that mirror the folders, clips, STRINGOUT and EDIT timelines, render folder set to 06_Exports), render with the name REF_Deliverable_Version into the right folder, and link the exported file to its deliverable in the archive. Needs Resolve open (Studio for scripting).
- Texts in PT, FR and ES. New tools/media_test.py and tools/media_ui_test.py run in the build.

## V3.3.0
Main: move everything to another computer, Windows to Mac or back. Settings > Storage.

- Export: one package with the clients, numbering, price list, documents made, settings and the archive with its database and files (or without the files, if you prefer to copy that folder yourself). Nothing on the old computer is changed.
- Import: on the new computer you pick the package, choose where the archive, inbox and exports go, and say where each footage drive is now (for example D: becomes /Volumes/MyDrive). Every stored path is rewritten, including the Windows and Mac separators. What was on that computer is kept in a folder called _before_move.
- Checked: sizes of what is copied, free disk space first, files that cannot be written are listed, and a package cannot write outside the folders you choose.
- Tests added to the build: a package made from Windows style paths is imported into a Mac style layout.

## V3.2.3
Main: the brand red #FF0000 everywhere, the real cause of the pink buttons fixed.

- The pink came from Settings: the accent colour was saved as a crimson (#C8102E) and the program painted every button, tab and badge with it, over the page styles. The default is now Alpine Red #FF0000, and a saved crimson from the old default is switched to #FF0000 automatically. Documents and invoices use the same accent.
- The V3.2.2 colour #DC0000 is gone. Buttons are #FF0000, hover is #CC0000.

## V3.2.2
Main: one red for every button, badge and active tab in the whole program.

- The program had several reds (#FF0000, a crimson in the shell, salmon tones in alerts) and the bright red looked pink on screen next to the dark hover. All action reds are now one deeper red (#DC0000) with a darker hover (#B00000), in Settings, Taxes, Archive, Documents and the Calendar. Alert text and dots use a matching red instead of salmon.

## V3.2.1
Main: the calendar is now dynamic. Click any day to add something, right-click for more, link it to a project or leave it alone.

- Click a day: a form opens with the kind (shoot, meeting, invoice due, payment, delivery, deadline, other), title, date, end date, times, note, and a project choice. Leave the project empty and it stands alone. Pick a project and it also shows in that project's new Calendar tab.
- A shoot linked to a project can also be created as a real shoot day of that project.
- Right-click a day: add any kind straight away, open the week, go to today. Right-click an item: edit, mark done, duplicate, move to another day, open the project, delete.
- Drag to move: your own events, shoot days, deliverables, the delivery date, tasks and payment dates that are set to a fixed day.
- New List view and a project filter (all, one project, or only stand-alone items). Invoices of a project appear on their dates, paid ones greyed.
- Buttons: the red hover was a brightness filter that turned #FF0000 pink. Every button now goes to a flat darker red, in the whole program.
- Tasks, tax deadlines, double-booking outline and the .ics export into the Exports folder from the earlier calendar are kept.

## V3.2.0
Main: a calendar of every date of every project.
Install: UPDATE zip (drop it on the window, then Restart now) over V3.0.0 or later.
- Projects > Calendar: month and week views with shoot days (day number, crew call, location), project deliveries, deliverables due, payments of the payment plans (amount, paid ones dimmed), open tasks with a due date and tax deadlines, each kind in its own colour and switchable.
- Click an item to open its project on the right tab. Drag a shoot day to another day to move it (crew and location stay). Click an empty day to add a shoot day to a project. Crew or gear booked on two projects the same day has a red outline.
- Export to my calendar saves an .ics file (two months back, a year ahead) in the Exports folder, for the phone, Google Calendar or Outlook.

## V3.1.0
Main: projects follow how a production really runs: payment plan, shoot days, deliverables, types of project, and old project folders imported by reading them.
Install: UPDATE zip (drop it on the window, then Restart now) over V3.0.0 or later.
- Payment plan (Budget and costs): 100% at delivery, 50/50, 30/40/30, monthly for a retainer, or an own plan. Each line is a percentage of the fee or an amount, due at signing, at the shoot, at delivery or on a date, and shows Planned, Late, Invoiced or Paid. Invoices of the project are matched to the lines in order. Make the invoice opens Billing with the line's amount, label and currency filled in. A line due within 7 days or late is a reminder on the list of projects. Moving a project to Delivered offers the invoice of the payment due at delivery.
- Shoot days: as many days as the project needs (a day now and one in February), each with its location, crew call, note, and crew and gear. The program warns when the same person or rental is booked on another project the same day. The first and last day set the project's shoot dates; each day within 7 days is a reminder. A project from before keeps its shoot period as its days.
- Deliverables: name, version, due, delivered, approved, and revision rounds used against the rounds included (+1 per round; past what the agreement includes it shows in red).
- Types of project: Simple shoot (no shotlist, call sheet, permits, reports...), Multi-day production, Monthly retainer, and own types in Settings > Archive. The type decides which documents a project asks for and drops the tasks that only wait for them; a document can still be switched off on one project.
- Old projects: Organize an old project now reads a project folder or a folder of project folders (also a folder dropped on the window). Proposals and agreements in PDF or Word, call sheets and invoices are read: client and tax number, fee and currency, shoot days, delivery, payment terms (50% at signing and 50% at delivery), invoices issued and expenses. A review lists every project to correct before anything is filed. References already used stay as they were (EV-PROP-2025-0031...), every counter moves past the numbers found, our own invoices keep their numbers and are matched to the payment plan, finished projects are closed in the archive of their year. Footage and RAW stay where they are, linked from the project; photos are copied only if asked. Files already in the archive are skipped.
- The project page shows its extra tabs (Shoot days, Deliverables, Photos and videos, Budget and costs, Contracts) on their own row, so no name is cut.

## V3.0.3
Main: old copies left by earlier versions are cleaned up, nothing is lost.
Install: UPDATE zip (drop it on the window, then Restart now) over V3.0.0 or later.
- On start the program checks where it works from (archive, Inbox and Exports, in Documents/Production Studio since V2.9.0; a folder chosen by hand stays where it is) and looks for folders older versions left behind: the archive, Inbox and Exports in the program's data folder from before the move to Documents, and "_Before V3.0.0" once the V3 move is done.
- Every file in them is compared by content with the archive in use. A window lists what was found. Move to the Recycle Bin first puts back the files that exist only in an old copy (documents the archive reads go to the Archive Inbox, other files to "Recovered from old versions" next to the archive, exports to Exports > From old versions), checks each copy, then sends the old folders to the Recycle Bin (Trash on Mac). If a file cannot be put back, nothing is removed. Later asks again on the next start.
- The data folder (settings, clients, price list, numbering) is never touched.

## V3.0.2
Main: Projects and Archive load on Windows.
Install: UPDATE zip (drop it on the window, then Restart now) over V3.0.0 or V3.0.1.
- Fixed: on Windows the archive asked for a part of Property Investor's own installer that is not in Production Studio, so every screen of Projects and Archive stayed empty with "Cannot read properties of null". The archive no longer runs that installer code inside Production Studio.
- A failing request now shows its real error in the red bar (with Try again), and the full details are written to archive.log in the program's data folder.
- A new check before every build: every part the archive uses must exist, and the archive's data must load the way it does on Windows.

## V3.0.1
Main: Projects and Archive start in the background and say what stopped them.
Install: UPDATE zip (drop it on the window, then Restart now) over V3.0.0.
- The window opens at once; the Projects and Archive tabs show "Starting Projects and Archive..." until the archive answers (up to 90 seconds on a slow first start, where V3.0.0 gave up after 20).
- If it cannot start, the tab shows the reason and a Try again button instead of a general message. The reason is also written to studio.log.

## V3.0.0
Main: Projects and Archive are now the Property Investor archive, made for production projects (projects with stages, Inbox, Documents, Invoices, Clients and suppliers, Contracts).
Install: V3.0.0 needs the full download (Windows or Mac zip), because the new archive brings program parts the update installer of V2 does not know. Later V3 versions install from the UPDATE zip again. On the first start the old archive moves into the new one by itself.
- Projects: one folder per project (EV-PROJ-2026-001 - title), seven stages (Proposal sent, Confirmed, Pre-production, Shoot, Post-production, Delivered, Paid), each with the documents it asks for and starting tasks that tick themselves when the document is filed. Reminders on the list: shoot or delivery within 7 days, an invoice of the project unpaid after 30 days, tax deadlines.
- A project page: client, location, shoot dates, delivery, fee; Budget and costs (budget per category: crew, talent, gear, locations, travel, food, post-production, music, insurance, production), invoiced, received, margin; Photos and videos; Contracts; client and suppliers of the project (a click shows all of one); fee and payments with Make the invoice (opens Billing with the project).
- A proposal made in Documents creates its project and is filed in it. Call sheets, shotlists, reports, releases, agreements and audio notes made in Documents are filed in their project (made again: the new version replaces the old). An invoice or payment notice made in Billing is filed as income, in its project and in the client's folder.
- Archive, as in Property Investor: Inbox with list, big preview and form, drafts kept, groups by supplier, several documents in one table, already-filed detection, the program's own suggestion lists, transfer receipts read and linked to the invoice they pay; Documents; Invoices with totals, filters, paid, bulk edit, Excel, the accountant's list (found and missing) and the zip; Clients and suppliers with Tudo de...; Contracts (agreements, releases, purchase orders, location agreements, music licences).
- Production documents are recognised by their words (call sheet, shotlist, release, NDA, agreement, purchase order, permit, insurance, music licence, delivery...).
- Settings > Archive: project references (EV-PROJ), document names, stages (documents asked for and tasks), own kinds of document, backup and check of the archive.
- Settings > Clients keeps the client details for Billing and the documents; suppliers, renaming and merging are in Archive > Clients and suppliers.
- Taxes read the invoices of the new archive. The search on top searches the archive.
- The first start moves everything: the old archive folders go to "_Before V3.0.0" inside the archive folder (nothing is deleted), and every invoice, payment receipt, project, project file and generated document is filed again in the new archive, with a report of what moved.
- The build now checks the archive screens too (layout at six sizes, no property words left, page script) and real flows: a proposal typed in Documents, filing from the Inbox, a transfer receipt, Billing for a project, a release in Contracts, the search, and the move of an old archive.

## V2.16.7
Main: The whole program now has the Property Investor look: brand fonts, bars, buttons, cards, tables and totals.
- Same fonts as Property Investor (Prosto One titles, Catamaran sub titles, Calibri text), pure Alpine Red, capital letter menus, sub tab bar, buttons, labels, chips and tables.
- The four total cards, the title with count and the accountant strip on Invoices are styled like Property Investor.
- Refresh and Open folder are small underlined links on the right.
- The update zip now carries the font files.
- Fixed: typing a supplier in a row of the several-documents table could lose the cursor when the Inbox redrew itself (the reason V2.16.5 and V2.16.6 stopped at the check). The cursor now stays where it was.

## V2.16.6
Main: The Archive now follows Property Investor: new Inbox layout, Invoices with totals and accountant tools, Documents and Contracts tabs, one Excel look.
- Inbox: title "To identify N" with a filter list, Add files, "Same supplier or client" chips and a red "File all ready ones" button. The bottom bar is gone, so nothing is repeated. With 2 or more ticked, a table in the middle and the bulk panel on the right replace the single form.
- Invoices tab: header with Add, Excel, Zip for the accountant and Accountant's list, filters by year and month, four total cards (Income, Expenses, Left, VAT estimate), sent to the accountant marks (Mark as sent, Only the ticked). Zip with nothing ticked offers all listed invoices.
- Documents tab: its own title and text, no invoice totals or buttons, Make a document button.
- Contracts tab (new): the agreements made or filed, Write a contract (clauses come pre-written, only client, project, fee and dates are filled), Register of contracts (Excel).
- Clients and suppliers: the lists come first, the forms to the right.
- Excel lists: company name, title and date on top, black header, real dates in your date format.
- Refresh and Open the folder are small links on the right of the sub tab bar.
- Inbox: bank transfer receipts read as payments, everyday cost box, undo after discard, drag a box to select.

## V2.16.5
Main: Archive sub tabs follow Property Investor (Inbox, Invoices, Documents), a cleaner Inbox top, drag-a-box selection, undo after discard, bank receipts read, own suggestion lists.
- Archive: sub tabs are now Inbox, Invoices, Documents, New invoice, Clients and suppliers, Categories and check. Invoices and Documents are the same list with the right filter already set.
- Inbox top: only Add files and one short hint. Select the complete ones is gone (Select all and the Ready step do it), Check reading moved to Settings > Help, the red reading message is grey and short.
- Inbox: drag a box over the list to tick the files under it. Several ticked files open the table (only when you tick them yourself).
- Discard in the Inbox (one, several, already filed) now shows an Undo button for 30 seconds.
- Bank transfer receipts: the name and amount are read, the name is matched to a saved supplier, client or person (bank names in capitals are fine), and the unpaid invoice with the same amount is chosen first. Marked as received when your company is the beneficiary.
- Every box with a list of names (suppliers, clients, categories) uses the program's own list, drawn in the right place at any screen size. Click shows all, typing filters, arrows and Enter work.
- The list of one supplier or client shows which invoices have a receipt.
- New tests in every build: drag selection, discard and undo, transfer receipt matching, the own lists, the Archive sub tabs.

## V2.16.4
Main: Inbox repeats nothing, reads the ATCUD from scans, and several documents are edited together in one table.
- Inbox: the bottom bar no longer repeats supplier, category and project for a single file. It appears only when two or more files are ticked. Everyday cost is now in the form.
- Inbox: tick two or more files and the middle shows one table (small preview, supplier, number, date, amount, paid, what is missing). Each row is edited in place, the bar applies shared fields to all.
- ATCUD: read from the AT QR code in scanned and photographed invoices even when the installed build has no PDF renderer, and from the words "ATCUD: ..." on the page.
- Settings: the program language was asked twice (Setup and Settings). It is only in Setup now.
- The layout audit now checks for the same field shown twice, the single-file bar, typing into every date box, and the multi-document table. The flow test also runs in every build.

## V2.16.3
Main: Date boxes now format themselves while you type, in every screen, and the invoice forms follow the Property Investor order.
- Type only the digits (for example 19122026) and the separators and leading zeros appear by themselves, in the format chosen in Settings.
- Clicking a date box selects its text, so typing replaces the old date instead of adding to it.
- Inbox, Add invoice and edit forms now start with the supplier, then number, date, amount, VAT, category.
- New checks: a typing test on the date boxes in the layout audit and a full flow test (add, edit, file from Inbox, Excel export).

## V2.16.2
Main: the date format in Settings now applies to every date box
- The date boxes in forms (Inbox, All invoices, edit, New invoice, taxes, exports, documents) used the browser's own date field, which ignores the setting. They are now normal fields that show and accept the format chosen in Settings (DD/MM/YYYY, DD.MM.YYYY, MM/DD/YYYY or YYYY-MM-DD). Changing the setting updates every box at once. A date that does not exist (31/02) is marked red.
- Tax deadlines in Projects show in the chosen format. Excel lists for the accountant hold real dates shown in the chosen format.
- Word documents and invoice PDFs keep the written date in the document language (for example 18 December 2026).
- The layout checker now also fails when any date shows as yyyy-mm-dd, tests the date parser in all four formats, and runs for Portuguese, Swiss and international set ups.

## V2.16.1
Main: pages draw even in a version built without the page drawing part
- If the installed version has no page drawing part (the error "No module named pypdfium2"), scans and phone photos saved as PDF are now shown from the picture inside the PDF. Other PDFs show the browser's own PDF viewer under the message. Same in Archive > All invoices.
- The full version (Releases page) has the page drawing part and OCR; an update zip cannot add them.

## V2.16.0
Main: Archive works like Property Investor's Arquivo
- All invoices: list on the left, on the right the large page preview with the details of the invoice under it. Edit changes the invoice right there (no jump to the top form). Full screen opens the page over the whole window; Previous, Next and the left and right arrow keys move through the list.
- Escape closes the full screen first, then the preview.

## V2.15.0
Main: Archive All invoices with a large page preview
Archive > All invoices with a large page preview
- Click a line and the document opens as a large page next to the list (zoom, drag, double click, Whole page), the same way as in the Inbox. Up and down arrow keys move to the next line, Escape closes it.
- Open, Folder, Edit, Delete and Close sit above the preview. Lines without a file say so. Files that cannot be drawn (for example Word documents) show the reason and an Open button.
- The layout checker also tests this view.

## V2.14.0
Main: Layout checked on every tab, clear message when a page picture fails
Layout checked on every tab, and a clear message when a page picture fails
- A layout checker now opens every tab and sub tab at six screen sizes (1024x640 up to 2560x1440) and fails when anything wraps, is cut, overlaps, sticks out of the window or leaves a wide empty band. It also checks the page script. It runs before every release and in the build, so a problem stops the build.
- Document forms use several columns on wide screens instead of one long column; the right panel and the form share the width better.
- Settings numbering table fits the window; field labels no longer wrap above their inputs.
- Inbox: if a page picture cannot be drawn, the screen now says why (and offers Open) instead of a broken picture icon; thumbnails that fail are hidden. Check reading also tests drawing the first page of every file in the Inbox.

## V2.13.0
Main: Inbox with thumbnail cards and a large page preview
Inbox rebuilt the way Property Investor works
- Three columns: the files as small cards with a thumbnail on the left, the document as a large page picture in the middle, the fields on the right.
- Pages are drawn by the program as pictures, so the preview is the same in every window and as large as the space allows. Plus and minus, Whole page, double click or Ctrl and wheel to zoom, drag to move when zoomed.
- Enlarge (or double click a card) hides the list and gives the page and the fields the whole screen. Escape goes back.
- Enter files the current document. Complete cards are ticked by themselves.
- The status strip is more compact.

## V2.12.0
Layout of the whole program, Inbox rebuilt
- The Invoices group is now called Archive. Inside it: Inbox, All invoices, New invoice, Clients and suppliers, Categories and check, Import.
- The Inbox is a full screen work area like in Property Investor: the file list fills the width, each line can be corrected directly (type, supplier, date, amount, project), the file and its fields sit on the right, and a bar at the bottom files, discards or applies changes to everything ticked.
- Complete lines are ticked by themselves. Payment proofs find their invoice by themselves.
- Enlarge (or double click) shows the file big with the fields beside it. Escape goes back.
- Document forms use two or three columns on wide screens instead of one long column.
- The pages use the full width of the screen. Fewer empty areas.

## V2.11.1
Inbox layout
- The Inbox is now one working screen: the file list on the left, and on the right the document type, the fields and the preview side by side. No more scrolling down to reach the fields.
- The File this one button stays in view at the bottom of the fields.
- Escape or Back to the list closes the file. Previous and Next move through the list.
- The explanation text hides while you work on a file.

## V2.11.0
Main: the Inbox sorts documents by type
- Each file in the Inbox gets a type, guessed from its content and changed with one click: Expense invoice, Income invoice, Payment proof, Project document.
- Expense and income invoices work as before.
- Payment proof (bank transfer, payment confirmation): the program suggests the invoice it settles by amount, name and date. One click keeps the proof with that invoice and marks the invoice as paid. The Archive row shows a Payment proof button.
- Project document (quote, contract, release, anything else): choose the project and a title, and the file is stored in that project.
- A step strip above the list shows how many files are waiting to be read, to check, ready or already filed. Click a step to see only those files.
- File all ready and Select the complete ones only touch invoices.

## V2.10.0
Main: new navigation and a tidier Archive
- Five groups at the top: Projects, Documents (the seven document tabs), Invoices, Taxes, Settings. The tabs of the group you are in sit in a second row. Invoices holds Inbox, Archive, New invoice, Clients and suppliers, Categories and check, and the import. Settings holds Settings, Price list, Storage and Help.
- A search box in the top bar opens the Archive on what you type.
- Archive: one compact filter row (more filters on request), the list comes first with its check buttons, Excel, Zip and Accountant's list, and the accountant export sits in a collapsible block below. Add an invoice is on the filter row.
- Inbox: new Check reading button. It tests each reading part on this computer (QR code, PDF pages, text recognition for scans, HEIC photos) and shows what happened to each file, so a reading problem shows its real cause. Copy the report and send it to me.

## V2.9.1
Main: the Inbox reads scans and photos, fills more by itself, and a round of bug fixes
- Scans and photos (JPG, PNG, iPhone HEIC, scanned PDFs) are now read with built-in text recognition, like in Property Investor. This needs the full download of this version (Windows or Mac): the update zip cannot add it. Until then the Inbox says which files are scans it cannot read.
- Invoices that are plain text without a QR code now fill the tax number (the first number that is not yours) and the company name (from the saved suppliers and clients, from the name printed at the top, or from the EU VAT service for a tax number nobody has seen before). Everything stays editable.
- Fixed: an enormous amount, or an empty or odd request, no longer causes an internal error; the program answers with a clear message.
- Files that are not documents (for example .exe) cannot be filed as an invoice, a file named .pdf that is not a PDF is refused, and the Open button never starts a program file.
- Fixed: a very long supplier name is shortened to 150 characters.

## V2.9.0
Main: the archive, the inbox and the exports live in Documents
- Windows: on the first start after this update, the archive, the Inbox and the Exports are copied to Documents\Production Studio (Archive, Inbox, Exports). The sizes are checked, then the program switches. The old folders in AppData are not deleted, so you can check first. You never need to open AppData again.
- Settings > Storage shows the three folders and has a Move everything to Documents button. Folders you chose yourself are left alone.
- A fresh install starts in Documents directly.

## V2.8.0
Main: the Archive works like the one in Property Investor, adapted to projects and everyday expenses
- Archive list: click a column title to sort. Check buttons with counts (No amount, No tax number, No number, No file, Not paid, Repeated, No project) show what still needs work. A Paid tick on every invoice. Show more loads the rest of long lists.
- Excel: one clean spreadsheet of the list on screen (or only the ticked ones).
- Zip for the accountant: tick invoices, one zip with the files by Income or Expenses and month, plus a list.
- The accountant's list: read the Excel, CSV or pasted lines your accountant sent. The program finds each invoice (by ATCUD, number, tax number, amount, date and name), ticks it, and the zip returns the list with every line marked sent or missing.
- Click a client or supplier name for everything of that one: invoices, documents made, totals, Zip of the files. Also in Inbox and Settings.
- Inbox: chips group files by supplier (click to select the group), File all ready, files already in the archive are marked and can be discarded together, drafts are kept when you leave, Refresh.
- New fields: ATCUD and Paid, also in the ticked batch edit.

## V2.7.0
Main: full-window review in the Inbox, date format
- Inbox: one click still shows the file. Double click a row (or Next and Previous inside it) opens the review in a full window: the form on the left, a large document on the right. Back to the list or Esc returns. After filing, the next file is shown.
- Choosing a saved supplier or client in the Inbox or Archive form now fills the tax number (NIF, NIPC, VAT) by itself, also for the ticked files filed together. The Archive form has a Tax number field now.
- Settings has a new Date format (DD/MM/YYYY, DD.MM.YYYY, MM/DD/YYYY, YYYY-MM-DD). It applies to the dates shown in the Inbox, Archive and invoice history lists. The date boxes in forms follow the language of your system.

## V2.6.0
Main: storage location, multi select in the Inbox, neater layout
- Settings has a new Storage page. Choose any folder for the invoice archive: another disk, an external drive, a mapped drive or a network share. Either copy everything there and switch (checked file by file, with a free space check) or only switch to a folder that already holds the files. The old folder is never deleted. If the drive is not connected at start, the program still opens and the page says the folder cannot be reached.
- Inbox: the "File several at once" block is gone. Tick files (or the box in the header) and a bar appears with client or supplier search, category, project, then File the selected or Apply without filing.
- Archive sub tab: search and export side by side, the add form opens with one button, tables never wrap or overlap, long values are cut with an ellipsis.
- New check before every release (tools/layout_audit.py): every tab and sub tab is opened at six screen sizes and any wrapped button, overlap or sideways scroll is reported.

## V2.5.0
Main: import your whole Invoice Archive library
- Invoice Archive has a new sub tab, Import from Invoice Archive. Choose the library folder (the one with _archive), read it, pick the company, check size and free disk space, and import.
- Every invoice is copied with its file, date, number, amount, VAT and category and filed with this program's naming. Missing clients, suppliers and categories are created. Invoices whose file is missing are still imported (no receipt). The same file is never filed twice, and running it again adds only what is new.
- Your old folders and database are only read, never changed or deleted. Limits: invoices marked removed in the old program are skipped, and the old change history and accountant zips are not imported.

## V2.4.6
Main: saved and imported clients in the start-from field
- Typing in the start-from field on every document tab now also finds saved and imported clients (by name or tax number). Picking one fills client, tax number, address and language.
- Choosing a project also fills the client details when the client is saved.
- Imported clients keep their tax number (the Saved clients list showed it empty). Importing the same file again fills in the empty tax number of clients imported earlier.

## V2.4.5
Main: shorter "start from" list on every document tab
- The long drop-down is now a type-to-search field. Empty, it suggests only your active (Open) projects. Typing a name, client or number also finds saved documents. Choosing a project fills client and project info from its latest document. Leaving it empty starts a brand new document.

## V2.4.4
Main: the database import no longer needs Python's sqlite3 module
- The installed program does not contain that module, so reading archive.db failed with "No module named sqlite3". The database is now read by the program itself (read only, including archive.db-wal). Tested on a database with 3000 invoices.

## V2.4.3
Main: the database import now works with drag and drop and with live databases
- Dropping a file on the import box no longer sends it to the Inbox.
- Invoice Archive databases that still have their newest data in archive.db-wal and archive.db-shm are read when you select the files together, and a clear message explains it when only archive.db is given.
- Every failure now shows a message instead of nothing.

## V2.4.2
Main: one place for clients and suppliers
- Settings, Clients and suppliers now holds both: client form, supplier form, lists, rename or merge, and the drop zone for old databases. The extra Suppliers and clients sub tab in Invoice Archive is gone.
- Layout fixes: Archive results table header, one wrapping label, the line remove buttons on Billing.

## V2.4.1
Main: tidy Saved clients list
- Fixed column widths, one-line rows with ellipsis for long names, Edit and Delete buttons of equal size and aligned.

## V2.4.0
Main: the Invoice Archive tab now behaves like your Invoice Archive program, and it can read your old archive.db
- Categories can be typed freely and are saved. More built in categories (restaurants, accommodation, telecoms, office, marketing, bank fees, taxes). A supplier remembers its usual category and fills it in.
- New sub tab Suppliers and clients: everyone you have worked with, with tax number, country, usual category and number of invoices. Add or edit suppliers. The rename or merge card moved here. Tax numbers fill in names on the Inbox.
- Batch edit: tick invoices in the Archive and change supplier or client, category, project, everyday cost or date in one step. In the Inbox, set the name and category on all ticked files.
- New sub tab Categories and check: add, rename (on every invoice) and remove unused categories, and check the archive for missing, changed or duplicate files and orphan files.
- Drop zone for clients and suppliers from another program: the archive.db of Invoice Archive, Excel, CSV, JSON, Word or vCard. It is read in memory, you tick what to keep, the dropped file is not stored and your original is never touched.
- Manuals (four languages) have a new section.

## V2.3.0
Main: import old finished projects from a folder
- Projects tab, button Import old projects. Choose a folder that holds one folder per finished job and press Scan. Each folder becomes a project marked Done (the status can be changed).
- Every PDF and photo is read with the same reader as the Inbox. Recognised invoices are filed in the Invoice Archive as income or expense and linked to the project. Income invoices create the client when it does not exist. Every other file (contracts, proposals, lists, anything) is attached to the project.
- A preview comes first. Per project you can change the title, client and status, and untick it. Per file you can change the action (Income, Expense, Attach, Skip) and every detail. Invoices that still lack a client or supplier name are flagged and not imported.
- Your original files are not touched. Running the import again skips what is already filed or attached, and adds new files to the existing project.
- Loose files directly in the chosen folder are ignored and counted. Limit: 5000 files per scan, 40 MB per file.
- Manuals (four languages) have a new section. The Projects empty-state text no longer mentions History.

## V2.2.6
Main: price column names moved from Settings to the Price list tab
- The three price column names (Low, Standard, High by default) are now edited at the top of Settings > Price list, next to the prices. They were duplicated in the main Settings screen.

## V2.2.5
Main: Clients and Price list inside Settings, History removed, manuals stored in Help, one Generate button
- Settings has four sub tabs: Settings, Clients, Price list, Help. The top bar is shorter again.
- History is gone. Issued invoices, with Open and Reuse, are listed at the bottom of Billing. To bring back an earlier proposal, call sheet or other document, use Start from a saved document at the top of its tab. Generated files are in the documents folder (button Show documents folder).
- Document tabs had two Generate Word file buttons. Now there is one panel on the right with Generate, Open in Word, Undo, Redo, Reset, documents folder and price list.
- Help holds the user manual in English, French, Portuguese and Spanish, stored inside the program (no internet needed). Read opens it, Download saves it. Your own language is first. The manuals were updated for the new tab names.
- Settings: the Save button sits at the top, and the cards flow into two columns without gaps. Link buttons look like buttons. Shot tables show full dropdown text and scroll sideways on narrow windows.
- UPDATE zips now carry the manuals too.

## V2.2.4
Main: full-width layout on every tab, Invoice tab renamed Billing
- The fixed maximum widths that left an empty third of the screen on Proposal, Call sheet, Shotlist, Report, Release, Agreement, Audio, Taxes, Settings, Setup, Price list and Help are gone. The content now uses the whole window.
- Document tabs: the form takes the wide left side. Project, reference number, Generate and Undo sit in a panel on the right that stays in view while you scroll.
- Settings, Taxes and Setup flow into two columns on wide screens and one column on narrow windows.
- The Invoice tab is now called Billing (it makes the payment notice with the original invoice). Invoice Archive keeps its name.

## V2.2.3
Main: History and Help moved inside Settings as sub tabs
- Settings opens with three sub tabs: Settings, History, Help. The top bar is shorter: Projects, Proposal, Call sheet, Shotlist, Report, Release, Agreement, Audio, Invoice, Invoice Archive, Taxes, Clients, Price list, Settings.
- During the first setup only the Setup tab is open. Help is reachable from Settings once setup is saved.

## V2.2.2
Main: Invoice Archive split into Inbox and Archive sub tabs, preview no longer reloads
- Invoice Archive opens on two sub tabs: Inbox (drop, read, file) and Archive (add by hand, search, accountant export, rename or merge). Less on screen at once.
- The PDF preview no longer reloads every few seconds. The form is only rebuilt when you pick another file or when the reading of the selected file has just finished, so what you type is kept.

## V2.2.1
Main: Inbox and Archive merged into one tab, Invoice Archive
- One tab called Invoice Archive: the Inbox (drop, read, file) on top, the archive (add by hand, search, edit, folder) below. The separate Archive tab is gone. Nothing was removed from it.

## V2.2.0
Main: Inbox tab that reads invoices by itself, with project filing
- New Inbox tab (with a count of waiting files) between Invoice and Archive. Drop PDFs or photos anywhere on the window. The program reads each file: the Portuguese tax QR code, the Spanish tax QR codes, electronic invoice data inside the PDF, the Swiss QR-bill and the SEPA QR code, then the text of the PDF as a last resort. Whatever it finds fills the form: income or expense (income when your own tax number is the issuer), supplier or client, date, number, amount, currency, VAT.
- The list shows each file with a Complete or Check mark. Click a file to see it next to its form. Tick the complete ones and file them all at once into a project, or file them one by one. Duplicates are refused and reported per file.
- A tax number with no name can be looked up in the EU VAT database (VIES), only when you press the button. Names from earlier records with the same tax number are filled in by themselves.
- Every expense and income can be linked to a project. Project lists are grouped Ongoing, Done, Archived, and filing into a finished or archived project asks first.
- Folders stay as in Production Studio: Clients/<name>/<year> and Suppliers/<name>/<year>.
- Install: full download needed once (new reading libraries). Later updates work through the UPDATE zip, which now also carries readers.py.
- Not yet (next stages): Suppliers and clients list, Check archive, undo history.

## V2.1.3
Main: Inbox with drag and drop, draggable tabs, version in the header and on the icons
- Inbox in the Archive tab: drop invoices and receipts (PDF or photos) anywhere on the window, or use Add files. They wait in an inbox folder next to your data. Click Use to see the file next to the form, fill in the details and Save: the file is filed in the archive and leaves the inbox. Discard moves a file to _Removed. The program does not read the invoices by itself yet (planned for a later version).
- Tabs can be dragged into any order. The order is saved. Settings has a button to reset it.
- The version shows in the header, in the window title, in the Windows file description (hover the program or a pinned icon) and in the tooltip of the desktop and Start menu shortcuts.
- Install: full Windows download needed once for the version on the icons. The rest works through the UPDATE zip.

## V2.1.2
Main: Projects first, Setup inside Settings, maximized window
- The program opens on Projects. Tab order: Projects, Proposal, Call sheet, Shotlist, Report, Release, Agreement, Audio, Invoice, Archive, Taxes, Clients, Price list, History, Settings, Help. Invoice is the last step of the production flow.
- Setup is a tab only on the very first start. After the first save it disappears and its content sits at the top of Settings.
- The window opens maximized and the interface scales with the window width (smaller on laptop screens, larger on big screens).
- Choosing a project on a document tab fills the client (name, tax number, address, language) from your saved clients, and the project title when empty. The same on the Invoice tab.
- A project needs a client from your saved clients. Add new clients in the Clients tab first.
- Install: UPDATE zip from V2.1.1 or earlier from V2.0.0 (Help > Install an update). The maximized window needs the full download once, because it is set when the program starts.

## V2.1.1
Main: Original tab order and start screen restored
- The program opens on Invoice again, and Setup, Invoice, Proposal, Call sheet, Shotlist, Report, Release, Agreement, Audio, Clients, Price list and History are back in their original order. Projects, Archive and Taxes now sit after History.
- The Projects screen says that documents made before V2.0.0 are still in History.
- Install: UPDATE zip from V2.0.0 or V2.1.0 (Help > Install an update).

## V2.1.0
Main: Country and VAT setup, tax deadlines tracker, suggested VAT treatment
- Setup now asks for the country where you are registered and whether you are an independent or a company. The program derives the region (European Union, European Economic Area, Switzerland, International) and shows the matching options. Existing Swiss setups keep working.
- VAT profile: registered for VAT or not, the rates you use, a Use this rate button with the standard rate of your country from a built-in table (dated January 2026), and an optional refresh from the EU database (TEDB). If the refresh fails, the table stays in use.
- Invoice tab: type the client country and a box suggests the VAT treatment (same country, EU business client with reverse charge, outside the EU, private client). Nothing is applied by itself. One click copies the wording, in the invoice language, into the tax note. For a Portuguese issuer and a business client outside the EU, the code M40 is shown. VIES check of an EU VAT number, stored with the date of the check.
- New Taxes tab: yearly list of deadlines with status (To do, Filed, Paid), amount, editable due date and proof of filing. Portugal: IVA return (quarterly or monthly), Segurança Social quarterly declaration for independents, optional monthly reminder for invoices communicated to the AT. Your own recurring obligations can be added for any country. Next deadlines show on the Projects screen.
- VAT worksheet: Excel file with sales, purchases and a summary for a period, from the optional VAT field now on the Archive form.
- The program only tracks deadlines. Returns are still filed on the government websites with your own login.
- Not verified in this version: the EU rate refresh and the VIES check were written against the documented services but not tested live. Standard dates are nominal: the portals move dates that fall on weekends and holidays, so confirm them. Rules for a company manager (Unipessoal) and Azores and Madeira rates are not built in.
- Translations in FR, PT and ES, and a Taxes and VAT section in the four manuals.
- Install: the UPDATE zip works from V2.0.0 (Help > Install an update). No full download is needed.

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
