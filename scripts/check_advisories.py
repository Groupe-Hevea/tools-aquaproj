"""Report the published advisories affecting the distributed versions.

Default: print a Markdown table, nothing when no version is affected.
--fixes: print one JSON object per affected package whose fix is released.
Needs an authenticated `gh`.
"""

import json
import sys
import re
import subprocess
from pathlib import Path

PACKAGES = Path(__file__).parent.parent / "aqua-config" / "packages"
CONDITION = re.compile(r"(>=|<=|>|<|=)?\s*v?(\d+(?:\.\d+)*)")


def parse(version):
    numbers = [int(n) for n in version.split(".")]
    return tuple(numbers + [0] * (4 - len(numbers)))


def is_affected(version, version_range, patched):
    """Whether version is vulnerable; an unreadable range counts as affected.

    Many advisories leave the range open-ended and only give the patched version.
    """
    current = parse(version)
    if re.fullmatch(r"v?\d+(\.\d+)*", patched) and current >= parse(patched.lstrip("v")):
        return False
    for condition in version_range.split(","):
        match = CONDITION.fullmatch(condition.strip())
        if not match:
            return True
        bound = parse(match[2])
        if not {
            ">=": current >= bound,
            "<=": current <= bound,
            ">": current > bound,
            "<": current < bound,
        }.get(match[1], current == bound):
            return False
    return True


def gh_api(path):
    output = subprocess.run(
        ["gh", "api", "--paginate", "--slurp", path], check=True, stdout=subprocess.PIPE
    ).stdout
    return [item for page in json.loads(output) for item in page]


def satisfies(version, patched):
    """Whether version meets a patched_versions value such as "v1.2.3", ">= 1.2.3" or ">1.2.3"."""
    match = CONDITION.fullmatch(patched.strip())
    if not match:
        return False
    current, bound = parse(version), parse(match[2])
    return current > bound if match[1] == ">" else current >= bound


def first_fixed_release(repo, current, patched_versions):
    """The oldest stable release newer than current meeting every patched version.

    The oldest one has been public the longest, which matters as it skips the quarantine.
    """
    candidates = []
    for release in gh_api(f"repos/{repo}/releases?per_page=100"):
        tag = release["tag_name"]
        version = tag.lstrip("v")
        if release["draft"] or release["prerelease"] or not re.fullmatch(r"\d+(\.\d+)*", version):
            continue
        if parse(version) > parse(current) and all(satisfies(version, p) for p in patched_versions):
            candidates.append((parse(version), tag))
    return min(candidates)[1] if candidates else None


def findings():
    for path in sorted(PACKAGES.glob("*.yaml")):
        for name, tag in re.findall(r"- name: (\S+)@(\S+)", path.read_text()):
            version = tag.lstrip("v")
            repo = "/".join(name.split("/")[:2])
            if not re.fullmatch(r"\d+(\.\d+)*", version):
                print(f"{name}@{tag}: version not compared, check it by hand", file=sys.stderr)
                continue
            for advisory in gh_api(f"repos/{repo}/security-advisories?per_page=100"):
                affected = [
                    v
                    for v in advisory["vulnerabilities"] or []
                    if is_affected(
                        version,
                        v["vulnerable_version_range"] or "",
                        v["patched_versions"] or "",
                    )
                ]
                if affected:
                    yield path, name, tag, repo, advisory, affected[0]["patched_versions"] or ""


def report():
    rows = []
    for _, name, tag, _, advisory, fixed in findings():
        summary = advisory["summary"].replace("|", "\\|")
        rows.append(
            f"| {name} | {tag} | {fixed or '?'} | {advisory['severity']} "
            f"| [{advisory['ghsa_id']}]({advisory['html_url']}) {summary} |"
        )
    if rows:
        print("| Outil | Version distribuée | Corrigé en | Gravité | Faille |")
        print("| --- | --- | --- | --- | --- |")
        print("\n".join(rows))


def fixes():
    packages = {}
    for path, name, tag, repo, advisory, fixed in findings():
        package = packages.setdefault(name, {"path": path, "tag": tag, "repo": repo, "found": []})
        package["found"].append((advisory, fixed))
    for name, package in packages.items():
        patched = [fixed for _, fixed in package["found"]]
        if not all(patched):
            continue  # an advisory without a fix: only the issue reports it
        target = first_fixed_release(package["repo"], package["tag"].lstrip("v"), patched)
        if target:
            print(json.dumps({
                "file": str(package["path"].relative_to(PACKAGES.parent.parent)),
                "name": name,
                "current": package["tag"],
                "target": target,
                "advisories": [
                    f"- [{a['ghsa_id']}]({a['html_url']}) ({a['severity']}) {a['summary']}"
                    for a, _ in package["found"]
                ],
            }))


if __name__ == "__main__":
    fixes() if sys.argv[1:] == ["--fixes"] else report()
