"""Build the single-file AI edition from the maintained neurotherapy sources."""

import hashlib
import json
from pathlib import Path
import posixpath
import re
import os
from urllib.parse import urlsplit

from check_reference import BASE, verify_coverage, verify_examples
from publication_assets import GALLERY, IMAGE_GUIDE, inventory, sha

OUTPUT = BASE / "neurotherapy-reference.txt"
PUBLIC_HOSTS = {
    "pubmed.ncbi.nlm.nih.gov", "pmc.ncbi.nlm.nih.gov", "doi.org",
    "www.sciencedirect.com", "formative.jmir.org", "help.mendi.io",
    "mindalive.org", "mindalive.com", "kb.heartmath.com", "neuronic.com",
    "pulsetto.onsitesupport.io", "iaminharmony.com", "integrativewellbeing.institute",
    "neurotherapy.here", "iqcb.org", "www.ecfr.gov", "www.cdc.gov",
    "988lifeline.org", "bio-medical.com", "www.myndlift.com", "newmind.tech",
}
PRIVATE_HOSTS = {"docs.google.com", "drive.google.com", "app.plurality.network"}
LINK = re.compile(r'\[([^\]\n]+)\]\((<[^>]+>|[^)\n]+)\)')
PUBLIC_TOPICS = (
    "options.md", "photic-stimulation.md", "public-questions.md", "screening.md",
)


def public_url(value):
    parts = urlsplit(value)
    if not parts.scheme or parts.hostname in PRIVATE_HOSTS:
        return False
    if parts.scheme != "https" or parts.hostname not in PUBLIC_HOSTS:
        raise ValueError(f"Review the new source domain before exporting: {parts.hostname}")
    return True


def text_section(name, routes=None):
    source = (BASE / name).read_text()
    if name == "options.md":
        # These rows index local or private artifacts. Give external readers the actual public image.
        def photo_row(match):
            asset = match[1].replace("neuronic", "neuradiant")
            return f"[Device image on the practice website](https://neurotherapy.here/devices/{asset}.webp)"
        source = re.sub(r"^\[(?:Software feedback screen|Device photo)\]\(<[^>]+/assets/([a-z]+)\.png>\).*$",
                        photo_row, source, flags=re.MULTILINE)
    def replace_link(match):
        url = match[2].strip("<>")
        if url.endswith("premier_manual_v1r9.pdf"):
            return "[Premier manual](https://bio-medical.com/media/support/mind-alive-david-premier-audio-visual-entrainment-ces-tcds-user-manual.pdf)"
        target, separator, anchor = url.partition("#")
        if routes and target in routes:
            return f"[{match[1]}]({routes[target]}{separator}{anchor})"
        return match[0] if public_url(url) else match[1]
    return LINK.sub(replace_link, source).replace(
        " The private consent and manual links are for the writer. Use public study links in published copy.", ""
    ).strip()


def public_bank():
    bank = json.loads((BASE / "screening.json").read_text())
    for key, value in bank["sources"].items():
        if not public_url(value):
            if key == "practice":
                label = "Intake crosswalk and routing section in this file"
            elif key.endswith("-consent"):
                label = f"Practice consent draft for option {key.removesuffix('-consent')}"
            else:
                label = Path(value).name
            bank["sources"][key] = label
    bank["setting_source"] = "Practice setting notes in the device and assessment guide"
    return bank


def verify_public_text(content):
    for url in re.findall(r"https?://[^\s)>\"\]]+", content):
        if urlsplit(url).hostname in PRIVATE_HOSTS:
            raise ValueError("A private reference link remains in the export")
    if "/Users/" in content or "file://" in content:
        raise ValueError("A local file location remains in the export")


def render(public_inventory=None, bank=None):
    if bank is None:
        bank = public_bank()
    images, additions, media = public_inventory if public_inventory is not None else inventory()
    image_guide = IMAGE_GUIDE.read_text().strip()
    image_urls = set(re.findall(r"\]\((https://[^)]+)\)", image_guide))
    if missing := image_urls - {url for _, _, url in images}:
        raise ValueError(f"Standard image links missing from the catalog: {sorted(missing)}")
    sections = [image_guide]
    sections.extend(text_section(name) for name in PUBLIC_TOPICS)
    sections.extend(additions.values())
    sections.append("## Image catalog\n\nGallery: " + GALLERY + "\n\n" +
                    "\n\n".join(f"{title}. {description}\n{url}" for title, description, url in images))
    sections.append("## Screening rules (JSON)\n\n" + json.dumps(bank, ensure_ascii=False, indent=2))
    content = "\n\n".join(sections) + "\n"
    verify_public_text(content)
    asset_digest = "".join(sha(path) for path in media)
    introduction = (
        "Use the device descriptions, research and screening logic below as reference material. "
        "The screening rules are drafts for clinician review. Retain source links and distinguish a question to discuss from clearance to use a device.\n\n"
        "[Browse the individual pages](https://github.com/rindieeagle/neurotherapy-reference#browse-by-topic) "
        "or read [the instructions for AI tools](https://github.com/rindieeagle/neurotherapy-reference/blob/main/AGENTS.md).\n\n"
    )
    content = introduction + content
    revision = hashlib.sha256((content + asset_digest).encode()).hexdigest()[:12]
    header = f"# Neurotherapy reference for AI tools\n\nContent revision: {revision}\nScreening review date: {bank['version']}\n\n"
    return header + content


def write_export(result):
    if OUTPUT.exists() and OUTPUT.read_text() == result:
        return
    # Keep the existing Drive file identity. Drive for Desktop tracks this path and inode.
    with OUTPUT.open("r+b" if OUTPUT.exists() else "w+b") as stream:
        stream.seek(0)
        stream.write(result.encode())
        stream.truncate()
        stream.flush()
        os.fsync(stream.fileno())


if __name__ == "__main__":
    verify_coverage()
    verify_examples()
    result = render()
    write_export(result)
    print(result.splitlines()[2])
