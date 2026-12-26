#!/usr/bin/env python3
"""Check that every package directory is consistent.

    tools/check.py [repository]

For each packages/<name>/ it verifies that:

  * the spec is packages/<name>/<name>.spec;
  * every *.patch in the directory is listed in the spec;
  * every aurora-*.patch the spec lists is in the directory;
  * every Source and Patch URL that points at this repository names a file
    of the same directory that exists, so that the Copr can download it;
  * every patch has a From: and a Subject: header;
  * the package has a README.md.

It also checks that scripts/copr-build-all.sh submits every package.
Nothing is built. Exits with status 1 when a check fails.
"""
import pathlib
import re
import sys

RAW = "https://raw.githubusercontent.com/jhenrique09/aurora-silicon-dde/refs/heads/main/packages/"


def macros(spec):
    """The simple macros a URL of a spec may use."""
    values = {}
    for key in ("Name", "Version"):
        found = re.search(rf"^{key}:\s*(\S+)", spec, re.M)
        if found:
            values[key.lower()] = found.group(1)
    for name, value in re.findall(r"^%global\s+(\w+)\s+(\S+)", spec, re.M):
        values.setdefault(name, value)
    return values


def expand(text, values):
    for _ in range(5):
        expanded = re.sub(
            r"%\{\??(\w+)\}", lambda m: values.get(m.group(1), m.group(0)), text
        )
        if expanded == text:
            break
        text = expanded
    return text


def check_package(directory):
    name = directory.name
    problems = []
    spec_file = directory / f"{name}.spec"
    if not spec_file.is_file():
        return [f"no {name}.spec"]
    spec = spec_file.read_text()
    values = macros(spec)

    if values.get("name") != name:
        problems.append(f"the spec says Name: {values.get('name')}")
    if not (directory / "README.md").is_file():
        problems.append("no README.md")

    listed = [
        expand(url, values)
        for _, url in re.findall(r"^(?:Patch|Source)(\d*):\s*(\S+)", spec, re.M)
    ]
    listed_names = {url.rsplit("/", 1)[-1] for url in listed}

    patches = sorted(p.name for p in directory.glob("*.patch"))
    for patch in patches:
        if patch not in listed_names:
            problems.append(f"{patch} is not listed in the spec")
        head = (directory / patch).read_text(errors="replace")[:4000]
        for header in ("From: ", "Subject: "):
            if not re.search(rf"^{header}", head, re.M):
                problems.append(f"{patch} has no {header.strip()} header")
    for listed_name in sorted(listed_names):
        if listed_name.startswith("aurora-") and listed_name.endswith(".patch"):
            if listed_name not in patches:
                problems.append(f"the spec lists {listed_name}, which is missing")

    for url in listed:
        if "aurora-silicon-dde" not in url:
            continue
        if not url.startswith(RAW + name + "/"):
            problems.append(f"{url} does not point at packages/{name}/ on main")
            continue
        relative = url[len(RAW + name + "/"):]
        if not (directory / relative).is_file():
            problems.append(f"{url} names a file that does not exist")

    if patches and not re.search(r"^%auto(setup|patch)", spec, re.M):
        applied = set(re.findall(r"^%patch\s*(?:-P\s*)?(\d+)", spec, re.M))
        numbers = dict(
            (expand(url, values).rsplit("/", 1)[-1], number)
            for number, url in re.findall(r"^Patch(\d*):\s*(\S+)", spec, re.M)
        )
        for patch in patches:
            if numbers.get(patch) not in applied:
                problems.append(f"{patch} is listed and never applied")
    return problems


def main():
    root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else __file__ + "/../..")
    root = root.resolve()
    packages = sorted(p for p in (root / "packages").iterdir() if p.is_dir())
    failed = 0
    for directory in packages:
        problems = check_package(directory)
        print(f"{'FAIL' if problems else 'ok  '} {directory.name}")
        for problem in problems:
            print(f"       {problem}")
        failed += bool(problems)

    script = (root / "scripts" / "copr-build-all.sh").read_text()
    words = set(re.findall(r"[\w-]+", script))
    missing = [p.name for p in packages if p.name not in words]
    if missing:
        print("FAIL scripts/copr-build-all.sh does not submit: " + " ".join(missing))
        failed += 1

    print(f"{len(packages)} packages, {failed} with problems")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
