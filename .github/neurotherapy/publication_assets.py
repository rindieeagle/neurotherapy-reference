"""Inventory the files explicitly placed in the public additions folder."""

from pathlib import Path
from urllib.parse import quote
from xml.etree import ElementTree
from zipfile import ZipFile
import hashlib
import json
import os
import re
import subprocess

from check_reference import BASE

ADDITIONS = BASE / "public-additions"
RAW = "https://raw.githubusercontent.com/rindieeagle/neurotherapy-reference/main"
GALLERY = "https://github.com/rindieeagle/neurotherapy-reference#image-gallery"
IMAGE_GUIDE = BASE / "image-guide.md"
TEXT = {".md", ".txt", ".json", ".csv"}
IMAGES = {".jpg", ".jpeg", ".png", ".webp", ".gif"}


def public_files():
    for path in sorted(ADDITIONS.rglob("*")):
        relative = path.relative_to(ADDITIONS)
        if any(part.startswith((".", "~$")) for part in relative.parts):
            continue
        if path.is_symlink():
            raise ValueError(f"Use a regular public file instead of a symlink: {relative}")
        if path.is_file():
            yield path


def media_url(path):
    return RAW + "/media/" + quote(path.relative_to(ADDITIONS).as_posix(), safe="/")


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read_google_document(path):
    # A Drive for Desktop .gdoc is a pointer. Its mtime need not change on a cloud edit.
    document_id = json.loads(path.read_text())["doc_id"]
    if not re.fullmatch(r"[A-Za-z0-9_-]+", document_id):
        raise ValueError(f"Invalid Google Doc identifier in {path.name}")
    token = os.environ.get("NEUROTHERAPY_DRIVE_TOKEN") or subprocess.run(
        ["/opt/homebrew/bin/gcloud", "auth", "application-default", "print-access-token"],
        capture_output=True, text=True, check=True, timeout=35
    ).stdout.strip()
    url = f"https://www.googleapis.com/drive/v3/files/{document_id}/export?mimeType=text%2Fplain"
    response = subprocess.run(
        ["/usr/bin/curl", "-q", "--fail", "--silent", "--show-error", "--max-time", "25", "-K", "-", url],
        input=f'header = "Authorization: Bearer {token}"\n', capture_output=True, text=True, timeout=30,
    )
    if response.returncode:
        raise RuntimeError(f"Could not export the Google Doc {path.name}")
    return response.stdout.lstrip("\ufeff").strip()


def inventory():
    catalog = json.loads((BASE / "image-catalog.json").read_text())
    images = [(title, description, "https://neurotherapy.here/" + name)
              for name, (title, description) in catalog["website"].items()]
    sections, media = {}, []
    for path in public_files():
        ext = path.suffix.lower()
        if ext in TEXT:
            sections[path.relative_to(ADDITIONS)] = path.read_text().strip()
        elif ext == ".gdoc":
            sections[path.relative_to(ADDITIONS)] = read_google_document(path)
        elif ext in IMAGES:
            label, description = catalog["artwork"].get(
                path.stem, [path.stem.replace("-", " "), "Image added to the public reference."])
            images.append((label, description, media_url(path)))
            media.append(path)
        elif ext in {".pdf", ".docx"}:
            if ext == ".pdf":
                text = subprocess.check_output(["pdftotext", "-layout", str(path), "-"]).decode()
            else:
                with ZipFile(path) as document:
                    xml = ElementTree.fromstring(document.read("word/document.xml"))
                    text = "\n".join("".join(p.itertext()) for p in xml.findall(".//{*}p"))
            media.append(path)
            sections[path.relative_to(ADDITIONS)] = (
                f"## {path.stem}\n\nOriginal document: {media_url(path)}\n\n" +
                (text.strip() or "Image-only document. Open the original to view its pages.")
            )
        else:
            raise ValueError(f"Unsupported public addition: {path.name}")
    return images, sections, media


def gallery_readme(images, navigation):
    rows = [navigation.strip(), "", IMAGE_GUIDE.read_text().strip(), "", "## Image gallery", "",
            "The device images identify equipment. Illustrations and brand art can accompany explanations. "
            "The descriptions identify each image's purpose. Public access does not grant a license to reuse supplier artwork.", ""]
    for title, description, url in images:
        rows.extend([f"### {title}", "", description, "", f"![{title}](<{url}>)", ""])
    return "\n".join(rows)
