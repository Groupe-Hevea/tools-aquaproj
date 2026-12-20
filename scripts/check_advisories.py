"""Print a Markdown table of the published advisories affecting the distributed versions.

Prints nothing when no version is affected. Needs an authenticated `gh`.
"""

import json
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


def advisories(repo):
    output = subprocess.run(
        ["gh", "api", "--paginate", "--slurp", f"repos/{repo}/security-advisories?per_page=100"],
        check=True,
        stdout=subprocess.PIPE,
    ).stdout
    return [advisory for page in json.loads(output) for advisory in page]


def main():
    rows = []
    for path in sorted(PACKAGES.glob("*.yaml")):
        for name, version in re.findall(r"- name: (\S+)@v?(\S+)", path.read_text()):
            repo = "/".join(name.split("/")[:2])
            for advisory in advisories(repo):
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
                    fixed = affected[0]["patched_versions"] or "?"
                    summary = advisory["summary"].replace("|", "\\|")
                    rows.append(
                        f"| {name} | {version} | {fixed} | {advisory['severity']} "
                        f"| [{advisory['ghsa_id']}]({advisory['html_url']}) {summary} |"
                    )
    if rows:
        print("| Outil | Version distribuée | Corrigé en | Gravité | Faille |")
        print("| --- | --- | --- | --- | --- |")
        print("\n".join(rows))


if __name__ == "__main__":
    main()
