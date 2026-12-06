"""Build browsable pages from the same public content as the single-file reference."""

import json
from pathlib import Path
import posixpath
import re
from urllib.parse import quote, unquote, urlsplit

from export_reference import BASE, LINK, PUBLIC_TOPICS, text_section, verify_public_text
from publication_assets import IMAGE_GUIDE, RAW, gallery_readme

TOPIC_LABELS = {
    "options.md": "Devices and qEEG assessment",
    "screening.md": "Screening and intake questions",
    "screening.json": "Structured screening rules",
    "photic-stimulation.md": "Evidence on photic stimulation",
    "public-questions.md": "Questions before reaching out",
    "image-guide.md": "Standard images for posts and explainers",
}


def addition_path(source):
    # Retain a non-Markdown suffix to distinguish a Google Doc or PDF from a
    # Markdown source of the same name. Publish text, never the .gdoc pointer.
    name = source.name if source.suffix.lower() == ".md" else source.name + ".md"
    return (Path("docs/additions") / source.with_name(name)).as_posix()


def addition_links(path, content, public_paths):
    def replace(match):
        target = match[2].strip("<>")
        parts = urlsplit(target)
        if parts.scheme or parts.netloc or not parts.path:
            return match[0]
        resolved = posixpath.normpath(posixpath.join(posixpath.dirname(path), unquote(parts.path)))
        return match[0] if resolved in public_paths else match[1]
    return LINK.sub(replace, content)


def build_pages(images, additions, bank):
    routes = {name: name for name in TOPIC_LABELS}
    supplement_paths = {source: addition_path(source) for source in additions}
    if len(set(supplement_paths.values())) != len(supplement_paths):
        raise ValueError("Two public additions would publish to the same page")
    routes.update({f"public-additions/{source.as_posix()}": path.removeprefix("docs/")
                   for source, path in supplement_paths.items()})
    pages = {f"docs/{name}": text_section(name, routes) for name in PUBLIC_TOPICS}
    pages["docs/screening.json"] = json.dumps(bank, ensure_ascii=False, indent=2)
    pages["docs/image-guide.md"] = IMAGE_GUIDE.read_text().strip()

    overview, *cards = re.split(r"(?m)^## ", pages["docs/options.md"])
    index = [overview.strip(), "", "## Find a device or assessment", ""]
    for card in cards:
        title, _, body = card.partition("\n")
        option = re.search(r"Option ID `(\w+)`", body)
        if option is None:
            raise ValueError(f"Device page missing its option ID: {title}")
        dest = f"devices/{option[1]}.md"
        index.append(f"- [{title}]({dest})")
        pages[f"docs/{dest}"] = f"# {title}\n\n" + LINK.sub(
            lambda match: (f"[{match[1]}](../{match[2]})"
                           if not urlsplit(match[2]).scheme else match[0]), body.strip(),
        ) + "\n\n[Back to the device index](../options.md)"
    pages["docs/options.md"] = "\n".join(index)

    public_paths = pages.keys() | set(supplement_paths.values())
    for source, content in additions.items():
        dest = supplement_paths[source]
        pages[dest] = addition_links(dest, content, public_paths)

    links = ["# Neurotherapy reference", "",
             "Public device guides, evidence, screening questions, and images from Encouraging Results Counseling.",
             "", f"[Open the complete reference as one text file]({RAW}/neurotherapy-reference.txt). "
             "Use that link when sharing the knowledge base with an AI.",
             "", "## Browse by topic", ""]
    links.extend(f"- [{label}](docs/{name})" for name, label in TOPIC_LABELS.items())
    links.extend(["- [Instructions for AI tools working in this repository](AGENTS.md)",
                  "", "## More guides", ""])
    for source, content in additions.items():
        title = next((line.lstrip("# ").strip() for line in content.splitlines()
                      if line.startswith("# ") or line.startswith("## ")), source.stem)
        if not re.fullmatch(r"[^\[\]<>]+", title):
            title = source.stem.replace("[", "(").replace("]", ")")
        links.append(f"- [{title}]({quote(supplement_paths[source], safe='/')})")
    pages["AGENTS.md"] = (BASE / "publication/AGENTS.md.in").read_text().strip()
    pages["README.md"] = gallery_readme(images, "\n".join(links))
    return {path: content.rstrip() + "\n" for path, content in pages.items()}


def verify_pages(pages):
    for path, content in pages.items():
        verify_public_text(content)
        if not path.endswith(".md"):
            continue
        for _, target in LINK.findall(content):
            url = urlsplit(target.strip("<>"))
            if url.scheme or url.netloc or not url.path:
                continue
            resolved = posixpath.normpath(posixpath.join(posixpath.dirname(path), unquote(url.path)))
            if resolved not in pages and resolved != "neurotherapy-reference.txt":
                raise ValueError(f"Missing public page linked from {path}: {target}")
