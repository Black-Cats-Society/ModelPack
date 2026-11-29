"""Publish the update manifest for the latest public Model Pack GitHub release."""

import argparse
import base64
import json
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ModelPack_ReCurve"))
from model_pack_release_install import _GITHUB_REPO, plan_release


BRANCH = "modelpack-update-feed"
REPO = f"repos/{_GITHUB_REPO}"


def github(endpoint, body=None):
    command = ["gh", "api", f"{REPO}/{endpoint}"]
    if body is not None:
        command.extend(["--method", "PUT", "--input", "-"])
    result = subprocess.run(command, input=None if body is None else json.dumps(body),
                            encoding="utf-8", stdout=subprocess.PIPE, check=True)
    return json.loads(result.stdout)


def manifest():
    releases = github("releases?per_page=100")
    release = max((item for item in releases if not item["draft"] and item["published_at"]),
                  key=lambda item: item["published_at"])
    plan = plan_release(release)
    if not plan["sha256"]:
        raise ValueError("GitHub must provide a SHA-256 digest for the archive.")
    feed = {key: release[key] for key in ("tag_name", "draft", "prerelease",
                                        "published_at", "body")}
    feed["assets"] = [{
        "name": plan["name"],
        "browser_download_url": plan["url"],
        "size": plan["size"],
        "digest": "sha256:" + plan["sha256"],
    }]
    plan_release(feed)
    return feed


def publish(feed, content):
    tree = github(f"git/trees/{BRANCH}")["tree"]
    previous = next((entry["sha"] for entry in tree if entry["path"] == "latest.json"), None)
    body = {"branch": BRANCH, "message": f"Publish Model Pack {feed['tag_name']} update manifest",
            "content": base64.b64encode(content.encode("utf-8")).decode("ascii")}
    if previous:
        body["sha"] = previous
    github("contents/latest.json", body)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--publish", action="store_true", help=f"Update latest.json on {BRANCH}.")
    args = parser.parse_args()
    feed = manifest()
    content = json.dumps(feed, ensure_ascii=False, indent=2) + "\n"
    if args.publish:
        publish(feed, content)
        print(f"Published {feed['tag_name']} on {BRANCH}.")
    else:
        print(content, end="")
