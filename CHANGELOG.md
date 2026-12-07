# Production Studio versions

Install: V1.6.0 needs the full download (the starter changed). From V1.6.0 on, new versions can be installed with the UPDATE zip: Help > Install an update (or drop the zip on the window), then Restart now.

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
