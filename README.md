# vinted-4x6-convertor

Turn shipping-label PDFs into clean, exact **4x6 inch** PDFs for thermal label printers
(Zebra / ZDesigner LP 2844 and similar), with an optional **right-click menu on Windows**:
right-click a label PDF, choose **Convert to 4x6 label**, and the converted label opens
in your PDF viewer. One click.

Supported labels (detected automatically):

| Label | What the PDF looks like |
|---|---|
| **Vinted / EasyPost USPS Ground Advantage** | 4x6 label image on a landscape letter page |
| **Vinted / SpeedX** | 4x6 bordered label in the corner of a letter page |
| **FedEx** (including FedEx-to-USPS hand-off) | label content on a letter page; marketplace banner text is removed |

## Quick start (Windows)

1. Install [Python 3](https://www.python.org/downloads/) and tick **Add python.exe to PATH** in the installer.
2. Download `label4x6.py` (or clone this repo) into a folder you'll keep, for example `C:\Tools\vinted-4x6-convertor`.
3. **Double-click `label4x6.py`** and choose **1) Install the right-click menu**.
   The only dependency, [PyMuPDF](https://pymupdf.readthedocs.io/), installs itself the first time.

Done. Right-click any label PDF > **Convert to 4x6 label**.

- The result is saved next to the original as `<name>_4x6.pdf` and opens automatically.
- **Windows 11:** the item is under **Show more options**, or hold **Shift** while right-clicking.
- **Don't move or rename `label4x6.py` afterwards.** The menu points at that exact location.
  If you move it, double-click it again and choose **1) Install** to re-point the menu.
- **To remove the menu:** double-click `label4x6.py` and choose **2) Remove**.
- If a conversion fails, a popup tells you why.

### How the right-click menu works

The installer adds one per-user registry entry (no admin rights needed, nothing system-wide):

```
HKEY_CURRENT_USER\Software\Classes\SystemFileAssociations\.pdf\shell\Convert4x6Label
    (default) = Convert to 4x6 label
    \command
        (default) = "<python folder>\pythonw.exe" "<this folder>\label4x6.py" --open "%1"
```

`pythonw.exe` runs Python without a console window, `--open` opens the result in your default
PDF viewer afterwards, and `%1` is the PDF you right-clicked. Because it lives under
`SystemFileAssociations\.pdf`, it shows up for PDFs no matter which program opens them.

You can also manage it from the command line:

```
python label4x6.py --install
python label4x6.py --uninstall
```

or delete it by hand: `reg delete "HKCU\Software\Classes\SystemFileAssociations\.pdf\shell\Convert4x6Label" /f`

## Command line (Windows, macOS, Linux)

```
python label4x6.py label.pdf                 # writes label_4x6.pdf next to it
python label4x6.py a.pdf b.pdf               # several files
python label4x6.py path/to/folder            # every PDF in a folder
python label4x6.py *.pdf -o converted        # put results in a folder
python label4x6.py label.pdf --open          # also open the result (Windows)
```

On Windows you can also drag PDFs onto `label4x6.py`. The right-click installer is Windows-only;
the converter itself works anywhere Python and PyMuPDF do.

## Printing

Set the paper size to **4x6 in** and print at **100% / Actual size** (not "Fit to page"),
or barcodes can shrink and stop scanning.

## How it detects each label

1. A single ~4x6 in embedded image on the page: Vinted/EasyPost. Cropped exactly, no scaling.
2. A drawn box that is ~4x6 in: SpeedX. Cropped exactly, no scaling.
3. Otherwise: the bounding box of the page's text and drawings (ignoring full-page backgrounds
   and known banner text such as "Ship with FedEx ONLY...") is cropped, scaled to fit, and centered.

Only page 1 of each PDF is converted. A carrier layout that isn't recognised may come out
wrong: please open an issue and attach a sample **with the name and address removed**.

## Privacy

Shipping labels contain names and addresses. Everything runs locally, nothing is uploaded, and
`.gitignore` blocks `*.pdf` so real labels never get committed by accident.

## License

MIT. See [LICENSE](LICENSE).
