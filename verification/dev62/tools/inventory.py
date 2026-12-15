"""Reproduce the DEV61 path inventory and check the DEV62 publication tree offline."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from functools import lru_cache
import hashlib
from html import unescape
from io import BytesIO
from pathlib import Path, PurePosixPath
import posixpath
import re
import stat
import subprocess
import sys
import unicodedata
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[3]
BASE = "b0f2ea6ef1a1fb8aa620b7c1acfbac518e42a433"
REGISTER = "verification/dev62/inventory.tsv"
PAPER = "paper/FFBBP_2_0_MASTER_PAPER.pdf"
CURRENT_PAPER = "paper/current/FFBBP.pdf"
CURRENT_SHA256 = "ce20c88f9b32602e9258fb2c3a88454d23c2c9e41f115093fc6176bb7b2cd387"
TEX = {"paper/current/FFBBP.tex", "paper/current/coordinates.tex"}
PAPER_SHA256 = "208074106b47ee1c05921b82d656087c52223195b5529eb1145e96632279d681"
REWRITE = {"README.md", "RESEARCH_STATUS.md"}
ADDITIONS = {"USER_MANUAL.md", "CHANGELOG.md", "CITATION.cff", "THIRD_PARTY_NOTICES.md",
             ".github/workflows/publication.yml"}
AREAS = ("docs/", "paper/", "verification/dev62/", "release/")
OID = re.compile(r"[0-9a-f]{40}")
DIGEST = re.compile(rb"(?<![a-f0-9])(?:[a-f0-9]{64}|[a-f0-9]{40})(?![a-f0-9])")
PROJECT = "/HMarcusWH/FFBBP/"
TEXT = {".md", ".py", ".txt", ".json", ".csv", ".tsv", ".toml", ".cff", ".yml", ".yaml"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def git(*args, data=None):
    return subprocess.run(["git", *args], cwd=ROOT, input=data, stdout=subprocess.PIPE,
                          check=True).stdout


@lru_cache(maxsize=None)
def commit(sha):
    require(OID.fullmatch(sha), "Supply a full commit ID")
    require(git("cat-file", "-t", sha) == b"commit\n", f"Missing commit {sha}")
    return sha


def tree(revision):
    files = {}
    for entry in git("ls-tree", "-rz", commit(revision)).split(b"\0")[:-1]:
        meta, name = entry.decode().split("\t", 1)
        mode, _, oid = meta.split()
        files[name] = (mode, oid)
    return files


def blobs(files):
    """Bound memory by reading batches of Git objects without checking out another tree."""
    names = sorted(files)
    for i in range(0, len(names), 64):
        group = names[i:i + 64]
        query = "".join(files[name][1] + "\n" for name in group).encode()
        stream = BytesIO(git("cat-file", "--batch", data=query))
        for name in group:
            oid, kind, size = stream.readline().decode().split()
            require(kind == "blob" and oid == files[name][1], f"Unexpected Git object for {name}")
            yield name, stream.read(int(size))
            require(stream.read(1) == b"\n", "Truncated Git batch")


def working_files():
    files = {}
    listing = git("ls-files", "-z", "--cached", "--others", "--exclude-standard")
    for raw in listing.split(b"\0")[:-1]:
        name = raw.decode()
        path = ROOT / name
        require(path.resolve() == path and path.is_file(), f"Missing or redirected file {name}")
        mode = "100755" if path.stat().st_mode & stat.S_IXUSR else "100644"
        data = path.read_bytes()
        files[name] = mode, hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()
    return files


def role(path):
    if path in REWRITE:
        return "entry"
    if path in {"pyproject.toml", ".gitattributes", ".gitignore"}:
        return "checkout"
    if path in {"lean-toolchain", "lakefile.toml", "lake-manifest.json", "FFBBP.lean"}:
        return "Lean"
    parts = path.split("/")
    if parts[0] == "FFBBP":
        return "Lean"
    if parts[0] == ".github":
        return "workflow"
    if parts[0] == "runtime" and len(parts) > 3 and parts[1] == "source":
        return "source/" + parts[2]
    if parts[0] in {"runtime", "verification"} and len(parts) > 2:
        return "/".join(parts[:2])
    return parts[0]


def prose(text):
    """Skip fenced examples and HTML comments when reading Markdown references."""
    fence = None
    for line in re.sub(r"<!--.*?-->", "", text, flags=re.S).splitlines():
        if fence:
            if re.fullmatch(r" {0,3}" + fence[0] + "{%d,}\\s*" % len(fence), line):
                fence = None
        elif start := re.match(r" {0,3}(`{3,}|~{3,})", line):
            fence = start[1]
        else:
            yield line


def links(text):
    for line in prose(text):
        line = re.sub(r"(`+).+?\1", "", line)
        # Inline links and images, reference definitions and explicit autolinks.
        for m in re.finditer(r'''(?:\]\(\s*|^ {0,3}\[[^\]]+\]:\s*)<?((?:[^\s<>()]|\([^()]*\))+)''', line):
            yield unescape(m[1])
        for m in re.finditer(r'''<(https?://[^>]+)>|<(?:a|img)\b[^>]*?\b(?:href|src)=["']([^"']+)''', line, re.I):
            yield unescape(m[1] or m[2])


def local(origin, path):
    return posixpath.normpath(posixpath.join(posixpath.dirname(origin), path)) if path else origin


def inventory(files):
    """References are observations about the frozen tree, independent of DEV62 pages."""
    require(len(files) == 2556, "Unexpected DEV61 baseline")
    inbound = defaultdict(set)
    refs = defaultdict(set)
    hashes = {}
    for name, data in blobs(files):
        hashes[name] = hashlib.sha256(data).hexdigest()
        if b"\0" not in data:
            for match in DIGEST.finditer(data):
                refs[match[0].decode()].add(name)
        if name.endswith(".md"):
            for target in links(data.decode()):
                link = urlsplit(target)
                if not link.scheme and not link.netloc:
                    dest = local(name, unquote(link.path))
                    if dest in files and dest != name:
                        inbound[dest].add(name)
    yield "path\tmode\tgit_blob\trole\ttarget\tdecision\trights\tgit_refs\tsha256_refs\tinbound_docs"
    lines = {name: str(n) for n, name in enumerate(sorted(files), 2)}
    for name, (mode, oid) in sorted(files.items()):
        decision = "rewrite" if name in REWRITE else "retain"
        groups = [refs[oid], refs[hashes[name]]]
        yield "\t".join([name, mode, oid, role(name), "=", decision, "review",
                         *[",".join(lines[ref] for ref in sorted(group - {name})) or "-" for group in groups],
                         ",".join(sorted(inbound[name])) or "-"])


def register(files):
    return ("\n".join(inventory(files)) + "\n").encode()


def headings(text):
    """GitHub-style slugs for the ATX headings used in this project, including duplicates."""
    result = set()
    for line in prose(text):
        result.update(re.findall(r'''<a\b[^>]*?\b(?:id|name)=["']([^"']+)''', line))
        heading = re.match(r" {0,3}#{1,6}\s+(.+)", line)
        if not heading:
            continue
        label = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", heading[1])
        label = unescape(re.sub(r"<[^>]*>", "", label)).strip().lower()
        label = re.sub(r"\s+#+$", "", label)
        stem = "".join(c for c in label if unicodedata.category(c)[0] in "LMN" or c in " _-")
        stem = stem.replace(" ", "-")
        slug = stem
        serial = 0
        while slug in result:
            serial += 1
            slug = f"{stem}-{serial}"
        result.add(slug)
    return result


# These analytical and diagnostic objects are outside the DEV61 main history.
# They are optional only for unchanged historical pages, never for a new citation.
DETACHED = {"266e63fba4c32ea33d66b65f38299153a802cd54",
            "4bdf8649314605277ae4537bba89d7a2bfe88cb1",
            "dc87542765570d12b06f14fc14021c05eab4ce1c"}


@lru_cache(maxsize=None)
def object_kind(name):
    result = subprocess.run(["git", "cat-file", "-t", name], cwd=ROOT, capture_output=True)
    return result.stdout.strip() if result.returncode == 0 else None


def check_fragment(path, fragment, read):
    if not fragment:
        return
    if path.endswith(".md") and fragment in headings(read()):
        return
    if m := re.fullmatch(r"L([1-9]\d*)(?:-L([1-9]\d*))?", fragment):
        start = int(m[1])
        if start <= int(m[2] or start) <= len(read().splitlines()):
            return
    raise ValueError(f"Unknown fragment {path}#{fragment}")


def check_link(origin, target, files, read, archived=False):
    link = urlsplit(target)
    path, fragment = unquote(link.path), unquote(link.fragment)
    require("\\" not in path and "\0" not in path, "Invalid link path")
    if link.scheme or link.netloc:
        require(link.scheme in {"http", "https"} and link.hostname, "Unsupported URL")
        if link.hostname != "github.com" or not path.lower().startswith(PROJECT.lower()):
            return "external"
        require(path.startswith(PROJECT), "Repository casing differs")
        action, _, rest = path[len(PROJECT):].partition("/")
        if action not in {"tree", "blob", "commit"}:
            return "external"
        rev, _, file = rest.partition("/")
        require(OID.fullmatch(rev), "Use a full Git commit pin")
        kind = object_kind(rev)
        if archived and rev in DETACHED and kind is None:
            return "historical_object_unavailable"
        require(kind == b"commit", f"Missing pinned commit {rev}")
        if action == "commit":
            require(not file, "Invalid commit URL")
        else:
            file = file.rstrip("/") if action == "tree" else file
            oid = rev + ":" + file
            require(object_kind(oid) == action.encode(), "Missing or mis-cased pinned target")
            if action == "blob":
                check_fragment(file, fragment, lambda: git("cat-file", "blob", oid).decode())
        return "pinned"
    dest = local(origin, path)
    require(not path.startswith("/") and dest != ".." and not dest.startswith("../"),
            "Link escapes the checkout")
    if dest not in files:
        require(dest == "." or any(p.startswith(dest + "/") for p in files), "Missing or mis-cased link")
        dest = posixpath.normpath(dest + "/README.md")
    if fragment:
        require(dest in files, "Missing document for fragment")
        check_fragment(dest, fragment, lambda: read(dest))
    return "local"


# Reject common accidental transfers. Text review and release authorization remain separate.
RESTRICTED = re.compile(
    r"(?i)\b(?:drive|docs)[.]google[.]com/[\w.-]|\b[\w.-]+[.]blob[.]core[.]windows[.]net/"
    r"|(?:file://|sandbox:|/workspace/scratch/|/dev/shm/|/Users/|/home/)[\w/.-]+"
    r"|https?://[^/\s]+:[^/\s]+@|[?&](?:x-amz-signature|x-goog-signature|access_token|sig)="
    r"|-----BEGIN [^-\n]*PRIVATE KEY-----|data:[^\s,]*;base64,|[A-Za-z0-9+/]{768,}"
)


def reviewed_pdf(name, data):
    """Bind each reviewed PDF to its own path and digest."""
    papers = {PAPER: PAPER_SHA256, CURRENT_PAPER: CURRENT_SHA256}
    require(name in papers, "Unexpected manuscript path")
    require(data.startswith(b"%PDF-") and data.rstrip().endswith(b"%%EOF"), "Malformed paper")
    require(hashlib.sha256(data).hexdigest() == papers[name], "Paper differs from reviewed bytes")


def public_text(name, data):
    require(PurePosixPath(name).suffix in TEXT or name in TEX, "Unreviewed public file type")
    require(re.fullmatch(r"[a-zA-Z0-9_.-]+(?:/[a-zA-Z0-9_.-]+)*", name), "Unexpected filename")
    require(name == ".github/workflows/publication.yml" or not any(p.startswith(".") for p in name.split("/")),
            "Unexpected hidden file")
    require(not re.search(r"(?i)(?:^|[/._-])(?:private|restricted|credentials?|secrets?|"
                          r"weights?|journals?|checkpoints?|zip|tgz|tar|sqlite3?|pdf|whl)(?:[/._-]|$)", name),
            "Review possible non-public asset")
    text = data.decode("utf-8")
    require(not re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", text), "Binary or control characters")
    require(not RESTRICTED.search(text), "Review local, restricted or embedded content")
    return text


def changes(original, files, followup):
    published = set()
    for name, entry in original.items():
        if not followup and name not in REWRITE:
            require(files.get(name) == entry, f"Protected path or mode changed: {name}")
    for name in files:
        if name in original and name not in REWRITE:
            continue
        allowed = name in REWRITE | ADDITIONS or name.startswith(AREAS)
        if not allowed and followup:
            continue
        require(allowed, f"Unclassified addition: {name}")
        require(files[name][0] in {"100644", "100755"}, f"Non-regular file: {name}")
        published.add(name)
    return published


def check(original, files, followup, working):
    selected = changes(original, files, followup)
    required = REWRITE | ADDITIONS | TEX | {PAPER, CURRENT_PAPER, REGISTER, "docs/README.md", "docs/history/README.md",
                                   "verification/dev62/README.md", "release/README.md", "paper/README.md"}
    require(required <= selected, f"Missing publication paths: {sorted(required - selected)}")
    if not followup:
        for name in REWRITE:
            require(original[name][1] != files[name][1], f"Missing rewrite: {name}")
    md = {n for n in files if n.endswith(".md") and (not followup or n in selected)}
    names = selected | md
    data = ({n: (ROOT / n).read_bytes() for n in names} if working else
            dict(blobs({n: files[n] for n in names})))
    require(data[REGISTER] == register(original), "Historical inventory differs. Regenerate with --emit")

    def read(name):
        if name not in data:
            data[name] = (ROOT / name).read_bytes() if working else git("cat-file", "blob", files[name][1])
        return data[name].decode()

    counts = Counter(public_files=len(selected), markdown=len(md))
    errors = []
    for name in sorted(selected):
        try:
            if name in {PAPER, CURRENT_PAPER}:
                require(files[name][0] == "100644", "Paper must be a regular, non-executable file")
                reviewed_pdf(name, data[name])
            else:
                public_text(name, data[name])
        except ValueError as exc:
            errors.append(f"{name}: {exc}")
    for name in sorted(md):
        for target in links(read(name)):
            try:
                counts[check_link(name, target, files, read, name not in selected)] += 1
            except ValueError as exc:
                shown = "[redacted]" if RESTRICTED.search(target) else target
                errors.append(f"{name}: {exc} ({shown})")
    require(not errors, "\n".join(errors))
    return counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--emit", action="store_true", help="Write the DEV61 TSV to stdout")
    parser.add_argument("--revision", help="Check this full commit ID instead of the working tree")
    parser.add_argument("--base", help="Use publication-only scope once this Git base contains the inventory")
    args = parser.parse_args()
    original = tree(BASE)
    if args.emit:
        sys.stdout.buffer.write(register(original))
        return
    followup = bool(args.base and REGISTER in tree(args.base))
    files = tree(args.revision) if args.revision else working_files()
    counts = check(original, files, followup, not args.revision)
    print("Scope", "publication maintenance" if followup else "DEV62 candidate")
    print("DEV61 paths", len(original))
    for label, count in sorted(counts.items()):
        print(label, count)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
