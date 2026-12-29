#!/usr/bin/env python3
"""
label4x6.py - convert shipping-label PDFs to exact 4x6" (288x432 pt) PDFs
for a thermal printer (e.g. Zebra/ZDesigner LP 2844).

Handles (the type is detected automatically):
  * Vinted / EasyPost USPS labels (label is a 4x6 image on a landscape page)
  * Vinted / SpeedX labels (4x6 bordered box in the corner of a letter page)
  * FedEx labels (vector/text label on a letter page, banner text removed)

Usage:
  python label4x6.py label1.pdf label2.pdf ...
  python label4x6.py "C:\\path\\to\\folder"          (converts every PDF in it)
  python label4x6.py *.pdf -o out_folder

Right-click menu (Windows, one time):
  python label4x6.py --install       (add "Convert to 4x6 label" to PDF right-click)
  python label4x6.py --uninstall     (remove it)

Requires Python 3 (PyMuPDF is installed automatically on first run).
Print the result at 100% / actual size (not "fit to page").
"""
import argparse
import os
import subprocess
import sys
from pathlib import Path


def _import_fitz():
    try:
        import pymupdf as m         # newer PyMuPDF
    except ImportError:
        try:
            import fitz as m        # older PyMuPDF
        except ImportError:
            return None
    return m


fitz = _import_fitz()
if fitz is None:                    # first run: fetch the one dependency
    print("Installing PyMuPDF (one time)...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "--user", "pymupdf"])
    fitz = _import_fitz()
    if fitz is None:
        sys.exit("Could not import PyMuPDF. Try:  pip install pymupdf")

W, H = 288, 432                     # 4 x 6 inches in points
BANNER_WORDS = ("ship with fedex only", "parcel will be lost")


def find_embedded_label(page):
    """Vinted/EasyPost: a single image that is ~4x6in. Returns its Rect or None."""
    for info in page.get_image_info():
        r = fitz.Rect(info["bbox"])
        if abs(r.width - W) < 3 and abs(r.height - H) < 3:
            return r
    return None


def find_bordered_label(page):
    """SpeedX etc.: a drawn box that is exactly ~4x6in (the label's border).
    Returns its Rect or None."""
    for d in page.get_drawings():
        r = fitz.Rect(d["rect"])
        if abs(r.width - W) < 3 and abs(r.height - H) < 3:
            return r
    return None


def find_vector_label(page):
    """FedEx: bounding box of label text/drawings, ignoring page-size
    backgrounds and any banner text. Returns (Rect, banner_found)."""
    page_area = page.rect.width * page.rect.height
    box, banner = None, False

    def add(r):
        nonlocal box
        r = fitz.Rect(r)
        box = r if box is None else box | r

    for b in page.get_text("dict")["blocks"]:
        if b["type"] != 0:
            continue
        text = " ".join(s["text"] for l in b["lines"] for s in l["spans"]).lower()
        if any(w in text for w in BANNER_WORDS):
            banner = True
            continue
        add(b["bbox"])
    for d in page.get_drawings():
        r = fitz.Rect(d["rect"])
        if r.width * r.height > 0.8 * page_area:      # full-page background
            continue
        if r.is_empty and r.width == 0 and r.height == 0:
            continue
        add(r)
    for info in page.get_image_info():
        add(info["bbox"])
    return box, banner


def convert(src_path, out_path):
    src = fitz.open(src_path)
    page = src[0]

    clip = find_embedded_label(page)
    if clip is not None:
        kind, dest = "Vinted/EasyPost (embedded 4x6 image)", fitz.Rect(0, 0, W, H)
    else:
        clip = find_bordered_label(page)
        if clip is not None:
            kind, dest = "Vinted/SpeedX (4x6 bordered label)", fitz.Rect(0, 0, W, H)
        else:
            box, banner = find_vector_label(page)
            if box is None:
                raise RuntimeError("couldn't find any label content")
            m = 4                                          # small margin
            clip = fitz.Rect(box.x0 - m, box.y0 - m, box.x1 + m, box.y1 + m) & page.rect
            scale = min(W / clip.width, H / clip.height)
            w, h = clip.width * scale, clip.height * scale
            x, y = (W - w) / 2, (H - h) / 2
            dest = fitz.Rect(x, y, x + w, y + h)
            kind = "FedEx/vector" + (" (banner text removed)" if banner else "")

    out = fitz.open()
    out.new_page(width=W, height=H).show_pdf_page(dest, src, 0, clip=clip)
    out.save(out_path)
    return kind


def popup(msg):
    """Error box for when running without a console (right-click menu)."""
    try:
        import ctypes
        ctypes.windll.user32.MessageBoxW(0, msg, "label4x6", 0x10)
    except Exception:
        pass


MENU_KEY = r"Software\Classes\SystemFileAssociations\.pdf\shell\Convert4x6Label"


def install_menu():
    """Add 'Convert to 4x6 label' to the right-click menu of .pdf files (current user)."""
    import winreg
    pyw = Path(sys.executable).with_name("pythonw.exe")
    if not pyw.exists():
        pyw = Path(sys.executable)
    script = Path(__file__).resolve()
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, MENU_KEY) as k:
        winreg.SetValue(k, "", winreg.REG_SZ, "Convert to 4x6 label")
        winreg.SetValueEx(k, "Icon", 0, winreg.REG_SZ, str(pyw))
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, MENU_KEY + r"\command") as k:
        winreg.SetValue(k, "", winreg.REG_SZ, f'"{pyw}" "{script}" --open "%1"')
    print("Installed. Right-click a PDF > 'Convert to 4x6 label'.")
    print("(Windows 11: under 'Show more options', or hold Shift while right-clicking.)")
    print(f"Keep this file where it is: {script}")


def uninstall_menu():
    import winreg
    for sub in (MENU_KEY + r"\command", MENU_KEY):
        try:
            winreg.DeleteKey(winreg.HKEY_CURRENT_USER, sub)
        except FileNotFoundError:
            pass
    print("Removed the right-click menu item.")


def menu_installed():
    try:
        import winreg
        winreg.CloseKey(winreg.OpenKey(winreg.HKEY_CURRENT_USER, MENU_KEY))
        return True
    except Exception:
        return False


def interactive():
    """Shown when the file is double-clicked (no arguments)."""
    print("label4x6 - convert shipping labels to 4x6 inch PDFs\n")
    if os.name != "nt":
        print("Usage: python label4x6.py label.pdf   (see --help)")
        return 0
    state = "installed" if menu_installed() else "not installed"
    print(f"Right-click menu 'Convert to 4x6 label' is {state}.\n")
    print("  1) Install the right-click menu")
    print("  2) Remove the right-click menu")
    print("  3) Quit\n")
    print("Tip: you can also drag PDF files onto this file to convert them.\n")
    choice = input("Choose 1-3: ").strip()
    if choice == "1":
        install_menu()
    elif choice == "2":
        uninstall_menu()
    input("\nPress Enter to close...")
    return 0


def main():
    if len(sys.argv) == 1:
        return interactive()
    if len(sys.argv) == 2 and sys.argv[1] in ("--install", "--uninstall"):
        install_menu() if sys.argv[1] == "--install" else uninstall_menu()
        return 0
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("inputs", nargs="+", help="PDF files and/or folders")
    ap.add_argument("-o", "--out", help="output folder (default: next to each input)")
    ap.add_argument("--open", action="store_true",
                    help="open each converted PDF in the default PDF viewer "
                         "(used by the right-click menu; errors show in a popup)")
    args = ap.parse_args()

    files = []
    for p in map(Path, args.inputs):
        if p.is_dir():
            files += sorted(x for x in p.glob("*.pdf") if not x.stem.endswith("_4x6"))
        else:
            files.append(p)

    outdir = Path(args.out) if args.out else None
    if outdir:
        outdir.mkdir(parents=True, exist_ok=True)

    ok, opened = 0, []
    for f in files:
        dest = (outdir or f.parent) / f"{f.stem}_4x6.pdf"
        try:
            kind = convert(f, dest)
            print(f"OK   {f.name} -> {dest.name}   [{kind}]")
            ok += 1
            opened.append(dest)
        except Exception as e:
            print(f"FAIL {f.name}: {e}")
            if args.open:
                popup(f"Could not convert {f.name}:\n\n{e}")
    print(f"\n{ok}/{len(files)} converted. Print at 100% / actual size.")
    if args.open:
        for d in opened:
            os.startfile(d)                 # Windows: default PDF viewer
    return 0 if ok == len(files) else 1


if __name__ == "__main__":
    sys.exit(main())
