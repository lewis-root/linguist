#!/usr/bin/env python3
"""Assemble the Rattle detection corpus and write manifest.tsv.

Layout: corpus/<class>/<split>/<source>/<path>
Classes: rattle, rust, react, minirt, shell, edge
Splits: dev (tuning), heldout (evaluation only)

Genuine Rattle is split by directory so that tuning cannot see held-out files:
  dev     = compiler/, tests/
  heldout = everything else (library/, reference/, examples/, third_party/, ...)
Rust is split by project; React Templates and miniRT by content hash.
"""
import hashlib
import os
import shutil
import subprocess

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ROOT, "src")
OUT = os.path.join(ROOT, "corpus")
RATTLE_SRC = os.environ.get("RATTLE_SRC", "/workspace/rattle-src/rattle")

RATTLE_DEV_DIRS = {"compiler", "tests"}
RUST = {
    "ripgrep": "dev",
    "tokio": "dev",
    "serde": "heldout",
    "clap": "heldout",
    "syn": "heldout",
}
RUST_PER_REPO = 150

EDGE_FILES = {
    "empty.rt": "",
    "newline.rt": "\n",
    "shebang.rt": "#!/bin/sh\necho hello\n",
    "comment_only.rt": "// nothing to see here\n",
    "block_comment_contract.rt": "/*\nrequires x > 0\n*/\nfn f() {}\n",
    "rust_call_space.rt": "fn f() {\n    spec (1);\n}\n",
    "truncated_rattle.rt": "fn clamp(x: i32) -> i32\n    requires x >",
    "single_token.rt": "fn\n",
    "json_like.rt": '{"a": 1, "b": [2, 3]}\n',
    "prose.rt": "This file describes the scene.\nNothing here is code.\n",
}

manifest = []


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def add(cls, split, source, original, relative):
    dest = os.path.join(OUT, cls, split, source, relative)
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    shutil.copyfile(original, dest)
    manifest.append((cls, split, source, os.path.abspath(original), dest))


def build_rattle():
    for dirpath, _, names in os.walk(RATTLE_SRC):
        for name in sorted(names):
            if not name.endswith(".rt"):
                continue
            path = os.path.join(dirpath, name)
            rel = os.path.relpath(path, RATTLE_SRC)
            top = rel.split(os.sep)[0]
            split = "dev" if top in RATTLE_DEV_DIRS else "heldout"
            add("rattle", split, "rattle-repo", path, rel)


def build_rust():
    for repo, split in RUST.items():
        base = os.path.join(SRC, repo)
        paths = []
        for dirpath, dirnames, names in os.walk(base):
            dirnames[:] = sorted(d for d in dirnames if d != ".git")
            for name in sorted(names):
                if name.endswith(".rs"):
                    paths.append(os.path.join(dirpath, name))
        for path in sorted(paths)[:RUST_PER_REPO]:
            rel = os.path.relpath(path, base)[:-3] + ".rt"
            add("rust", split, repo, path, rel)


def build_simple(cls, source, base, split_by_hash=True):
    paths = []
    for dirpath, dirnames, names in os.walk(base):
        dirnames[:] = sorted(d for d in dirnames if d != ".git")
        for name in sorted(names):
            if name.endswith(".rt"):
                paths.append(os.path.join(dirpath, name))
    for path in sorted(paths):
        rel = os.path.relpath(path, base)
        split = "dev" if int(digest(source + rel)[:8], 16) % 2 == 0 else "heldout"
        add(cls, split, source, path, rel)


def build_edge():
    for name, body in EDGE_FILES.items():
        tmp = os.path.join(OUT, "_tmp", name)
        os.makedirs(os.path.dirname(tmp), exist_ok=True)
        with open(tmp, "w") as handle:
            handle.write(body)
        dest = os.path.join(OUT, "edge", "dev", "synthetic", name)
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        shutil.move(tmp, dest)
        manifest.append(("edge", "dev", "synthetic", "synthetic", dest))


def source_lock():
    lines = ["# source\tcommit_or_url"]
    if os.path.isdir(os.path.join(RATTLE_SRC, ".git")):
        rev = subprocess.run(["git", "-C", RATTLE_SRC, "rev-parse", "HEAD"],
                             capture_output=True, text=True).stdout.strip()
        lines.append(f"rattle-repo\t{rev}")
    for repo in RUST:
        rev = subprocess.run(["git", "-C", os.path.join(SRC, repo), "rev-parse", "HEAD"],
                             capture_output=True, text=True).stdout.strip()
        lines.append(f"{repo}\t{rev}")
    for repo in ("react-templates", "minirt"):
        rev = subprocess.run(["git", "-C", os.path.join(SRC, repo), "rev-parse", "HEAD"],
                             capture_output=True, text=True).stdout.strip()
        lines.append(f"{repo}\t{rev}")
    lines.append("brlcad\thttps://raw.githubusercontent.com/BRL-CAD/brlcad/main/db/{aet,cube,cornell,traffic_light}.rt")
    with open(os.path.join(ROOT, "sources.lock"), "w") as handle:
        handle.write("\n".join(lines) + "\n")


def main():
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)
    build_rattle()
    build_rust()
    build_simple("react", "react-templates", os.path.join(SRC, "react-templates"))
    build_simple("minirt", "minirt", os.path.join(SRC, "minirt"))
    for name in sorted(os.listdir(os.path.join(SRC, "brlcad"))):
        path = os.path.join(SRC, "brlcad", name)
        add("shell", "heldout", "brlcad", path, name)
    build_edge()
    with open(os.path.join(OUT, "manifest.tsv"), "w") as handle:
        handle.write("id\tclass\tsplit\tsource\toriginal\tcorpus\n")
        for i, row in enumerate(manifest):
            handle.write(str(i) + "\t" + "\t".join(row) + "\n")
    source_lock()
    counts = {}
    for cls, split, *_ in manifest:
        counts[(cls, split)] = counts.get((cls, split), 0) + 1
    for key in sorted(counts):
        print(f"{key[0]:8s} {key[1]:8s} {counts[key]:6d}")
    print(f"total    {'':8s} {len(manifest):6d}")


if __name__ == "__main__":
    main()
