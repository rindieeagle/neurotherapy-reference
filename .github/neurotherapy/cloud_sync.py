"""Read selected Drive files and publish the neurotherapy reference on GitHub."""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import importlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

DRIVE = "https://www.googleapis.com/drive/v3/files"
UPLOAD = "https://www.googleapis.com/upload/drive/v3/files"
FOLDER = "application/vnd.google-apps.folder"
DOC = "application/vnd.google-apps.document"
REPO = Path.cwd()
STATE = REPO / ".github/neurotherapy/state.json"
MIRROR_NAME = "neurotherapy-reference.txt"
CORE_FILES = {
    "options.md", "photic-stimulation.md", "public-questions.md", "screening.md",
    "screening.json", "image-guide.md", "image-catalog.json", "publication/AGENTS.md.in",
}
SUPPORTED = {".md", ".txt", ".json", ".csv", ".jpg", ".jpeg", ".png", ".webp", ".gif", ".pdf", ".docx"}


def file_id(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_-]+", value):
        raise ValueError("Invalid Drive file identifier")
    return value


def request(url, params=None, content=None):
    headers = {"Authorization": "Bearer " + os.environ["NEUROTHERAPY_DRIVE_TOKEN"]}
    if params:
        url += "?" + urlencode(params)
    if content is not None:
        headers["Content-Type"] = "text/plain; charset=utf-8"
    req = Request(url, data=content, headers=headers, method="PATCH" if content is not None else "GET")
    for attempt in range(3):
        try:
            with urlopen(req, timeout=45) as response:
                return response.read()
        except HTTPError as error:
            if error.code not in {429, 500, 502, 503, 504} or attempt == 2:
                raise RuntimeError(f"Drive returned HTTP {error.code} for {req.method}") from None
        except URLError:
            if attempt == 2:
                raise
        time.sleep(2 ** attempt)


def list_additions(folder, parent=Path()):
    """Enumerate actual children of the shared folder. Shortcuts are not followed."""
    params = {"q": f"'{file_id(folder)}' in parents and trashed=false", "pageSize": 100,
              "fields": "nextPageToken,files(id,name,mimeType,modifiedTime,md5Checksum)"}
    seen = set()
    while True:
        result = json.loads(request(DRIVE, params))
        for item in result["files"]:
            name = item["name"]
            if name.startswith((".", "~$")):
                continue
            if not name or any(c in name for c in "/\\\r\n") or name in seen:
                raise ValueError("A public-additions folder contains an invalid or duplicate filename")
            seen.add(name)
            path = parent / name
            if item["mimeType"] == FOLDER:
                yield from list_additions(item["id"], path)
            elif item["mimeType"] == DOC:
                yield path.with_name(name + ".gdoc"), item
            elif item["mimeType"].startswith("application/vnd.google-apps."):
                raise ValueError("Public additions support Google Docs and uploaded reference files")
            elif path.suffix.lower() in SUPPORTED:
                yield path, item
            else:
                raise ValueError(f"Unsupported file type in Public additions: {path.suffix or 'no extension'}")
        if not result.get("nextPageToken"):
            return
        params["pageToken"] = result["nextPageToken"]


def snapshot(config):
    def metadata(entry):
        name, ident = entry
        data = json.loads(request(f"{DRIVE}/{file_id(ident)}",
                                  {"fields": "id,modifiedTime,md5Checksum,trashed,mimeType"}))
        if data.get("trashed") or data["mimeType"].startswith("application/vnd.google-apps."):
            raise ValueError(f"An expected publishing source changed type or was trashed: {name}")
        return Path(name), data

    with ThreadPoolExecutor(max_workers=6) as pool:
        files = list(pool.map(metadata, sorted(config["source_files"].items())))
    files.extend((Path("public-additions") / name, data)
                 for name, data in list_additions(config["additions"]))
    paths = [path for path, _ in files]
    if len(paths) != len(set(paths)):
        raise ValueError("Two Drive files would produce the same source path")
    return sorted(files)


def fingerprint(files):
    digest = hashlib.sha256()
    for path, data in files:
        digest.update(json.dumps([path.as_posix(), data["id"], data["modifiedTime"], data.get("md5Checksum")]).encode())
    for code in sorted(STATE.parent.glob("*.py")):
        digest.update(code.read_bytes())
    return digest.hexdigest()


def download(root, files):
    def copy(entry):
        path, data = entry
        dest = root / path
        dest.parent.mkdir(parents=True, exist_ok=True)
        ident = file_id(data["id"])
        if data["mimeType"] == DOC:
            dest.write_text(json.dumps({"doc_id": ident}))
        else:
            dest.write_bytes(request(f"{DRIVE}/{ident}", {"alt": "media"}))
    with ThreadPoolExecutor(max_workers=6) as pool:
        list(pool.map(copy, files))


def build(root, files):
    download(root, files)
    os.environ["NEUROTHERAPY_SOURCE_DIR"] = str(root)
    import check_reference
    from export_reference import public_bank, render
    from publication_assets import ADDITIONS, inventory
    from public_pages import build_pages, verify_pages

    # Re-read the screening bank when a source is edited during an earlier pass.
    importlib.reload(check_reference)
    check_reference.verify_coverage()
    check_reference.verify_examples()
    bundle = inventory()
    images, additions, media = bundle
    bank = public_bank()
    rendered = render(bundle, bank)
    pages = build_pages(images, additions, bank)
    verify_pages(pages)
    pages[MIRROR_NAME] = rendered
    return pages, {Path("media") / path.relative_to(ADDITIONS): path for path in media}


def write_generated(pages, media):
    for path, content in pages.items():
        dest = REPO / path
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(content, encoding="utf-8")
    for path, source in media.items():
        dest = REPO / path
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, dest)
    for folder in ("docs", "media"):
        for old in (REPO / folder).rglob("*"):
            relative = old.relative_to(REPO)
            if old.is_file() and relative.as_posix() not in pages and relative not in media:
                old.unlink()


def git(*args):
    return subprocess.run(["git", *args], check=True, text=True, capture_output=True).stdout


def update_mirror(ident, contents):
    ident = file_id(ident)
    metadata = json.loads(request(f"{DRIVE}/{ident}", {"fields": "name,md5Checksum,trashed"}))
    if metadata["name"] != MIRROR_NAME or metadata.get("trashed"):
        raise ValueError("The configured Drive mirror is not the expected file")
    checksum = hashlib.md5(contents).hexdigest()
    if metadata.get("md5Checksum") != checksum:
        result = json.loads(request(f"{UPLOAD}/{ident}",
                                    {"uploadType": "media", "fields": "md5Checksum"}, contents))
        if result.get("md5Checksum") != checksum:
            raise RuntimeError("The Drive mirror did not save the expected bytes")


def main():
    config = json.loads(os.environ["NEUROTHERAPY_DRIVE_FILES"])
    if set(config["source_files"]) != CORE_FILES:
        raise ValueError("Expected the exact allowlist of maintained Drive source files")
    state = json.loads(STATE.read_text()) if STATE.exists() else {}
    state_month = datetime.now(timezone.utc).strftime("%Y-%m")
    with tempfile.TemporaryDirectory(prefix="neurotherapy-drive-") as work:
        root = Path(work) / "sources"
        for _ in range(3):
            files = snapshot(config)
            source_revision = fingerprint(files)
            if state.get("source_revision") == source_revision:
                break
            if root.exists():
                shutil.rmtree(root)
            pages, media = build(root, files)
            if snapshot(config) == files:
                write_generated(pages, media)
                break
            print("Drive changed during the build. Retrying with fresh source files.", flush=True)
            time.sleep(3)
        else:
            raise RuntimeError("Drive did not settle after three reads. The next check will retry.")
    # One commit per month even without a content change keeps the public
    # repository active so GitHub does not suspend its scheduled workflow.
    if state.get("source_revision") != source_revision or state.get("checked_month") != state_month:
        STATE.write_text(json.dumps({"source_revision": source_revision, "checked_month": state_month}, indent=2) + "\n")
    outputs = [name for name in ("README.md", "AGENTS.md", MIRROR_NAME, "docs", "media")
               if (REPO / name).exists() or git("ls-files", name).strip()]
    git("add", "-A", "--", *outputs, STATE.relative_to(REPO).as_posix())
    content = (REPO / MIRROR_NAME).read_bytes()
    revision = content.splitlines()[2].decode()
    if git("diff", "--cached", "--name-only").strip():
        git("-c", "user.name=github-actions[bot]", "-c", "user.email=41898282+github-actions[bot]@users.noreply.github.com",
            "commit", "-m", f"Drive sync · {revision}")
        subprocess.run(["git", "push", "origin", "HEAD:refs/heads/main"], check=True)
    update_mirror(config["mirror"], content)
    print(f"Verified GitHub publication and Drive mirror. {revision}")


if __name__ == "__main__":
    main()
