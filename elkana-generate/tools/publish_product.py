"""Publish only the finished 3MFs and two-photo listing archive for one product."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import zipfile

from elkana_config import CFG, design_paths


def git(directory, *args, check=True):
    return subprocess.run(["git", "-C", str(directory), *args], check=check,
                          capture_output=True, text=True)


def validate_archive(path):
    with zipfile.ZipFile(path) as archive:
        info = json.loads(archive.read("product.json"))
        if info.get("gallery_kind") != "reviewed_product_photographs":
            raise ValueError("Review the listing photographs and finish the gallery with product.py --photos.")
        photos = [item["file"] for item in info["images"]]
        if len(photos) != 2 or len(set(photos)) != 2 or set(archive.namelist()) != {"product.md", "product.json", *photos}:
            raise ValueError("Expected the product sheet, metadata and two listing photographs.")
        if any(not name.startswith("images/") for name in photos) or archive.read(photos[0]) == archive.read(photos[1]):
            raise ValueError("The catalogue needs two distinct product photographs.")
        if archive.testzip() is not None:
            raise ValueError("Damaged product archive.")
    return info


def publish(name, models):
    if name in (".", "..") or Path(name).name != name or "/" in name or "\\" in name:
        raise ValueError("Use the design name, not a path.")
    repo = CFG.get("publishing", {}).get("repository")
    if not repo:
        raise ValueError("Configure the product repository with the git command first.")
    dp = design_paths(name)
    archive = dp["product_zip"]
    info = validate_archive(archive)
    if info.get("recipe") == "clicker" or "clicker" in name.lower():
        raise ValueError("Clickers are excluded from publication.")
    if not models and not CFG["folders"].get("per_design", True):
        raise ValueError("Supply the 3MFs belonging to this design in a shared output directory.")
    models = [Path(f) for f in models] or sorted(dp["threemf_dir"].glob("*.3mf"))
    destinations = {Path("Products", "Product ZIPs", archive.name): archive}
    for model in models:
        if model.suffix.lower() != ".3mf" or not model.is_file():
            raise ValueError(f"Expected a 3MF file: {model}")
        destinations[Path("Products", "3MF", name, model.name)] = model
    with tempfile.TemporaryDirectory(prefix="elkana-product-") as tmp:
        # Each job has its own index. Keep unrelated product blobs out of the checkout.
        git(tmp, "clone", "--filter=blob:none", "--depth=1", "--no-checkout", "--", repo, ".")
        branch = git(tmp, "symbolic-ref", "--short", "HEAD").stdout.strip()
        has_head = git(tmp, "rev-parse", "--verify", "HEAD", check=False).returncode == 0
        if has_head:
            git(tmp, "read-tree", "HEAD")
        for target, source in destinations.items():
            dst = Path(tmp) / target
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, dst)
        targets = [path.as_posix() for path in destinations]
        for attempt in range(3):
            previous = git(tmp, "rev-parse", "--verify", "HEAD", check=False)
            git(tmp, "add", "--", *targets)
            if git(tmp, "diff", "--cached", "--quiet", check=False).returncode == 0:
                print("Already published", name)
                return
            git(tmp, "-c", "user.name=Elkana Generate", "-c", "user.email=elkana-generate@users.noreply.github.com",
                "commit", "-m", f"Publish {name}")
            pushed = git(tmp, "push", "origin", "HEAD:refs/heads/" + branch, check=False)
            if pushed.returncode == 0:
                print("Published", name, git(tmp, "rev-parse", "HEAD").stdout.strip())
                return
            if attempt == 2 or not any(term in pushed.stderr for term in ("fetch first", "non-fast-forward", "failed to update ref", "cannot lock ref")):
                raise ValueError(pushed.stderr.strip())
            git(tmp, "fetch", "origin", branch)
            changes = (git(tmp, "diff", "--name-only", previous.stdout.strip(), "FETCH_HEAD", "--", *targets)
                       if previous.returncode == 0 else git(tmp, "ls-tree", "-r", "--name-only", "FETCH_HEAD", "--", *targets))
            if changes.stdout.strip():
                raise ValueError(f"Concurrent changes to {name}. Review the remote files before publishing.")
            git(tmp, "update-ref", "HEAD", "FETCH_HEAD")
            git(tmp, "read-tree", "HEAD")



if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name")
    parser.add_argument("models", nargs="*")
    args = parser.parse_args()
    try:
        publish(args.name, args.models)
    except ValueError as exc:
        raise SystemExit(str(exc)) from exc
    except subprocess.CalledProcessError as exc:
        raise SystemExit(exc.stderr.strip() or str(exc)) from exc
