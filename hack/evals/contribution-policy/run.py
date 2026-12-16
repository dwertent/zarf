"""Run temporary Zarf policy cases against isolated Codex checkouts."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
REPO_FILES = (
    "AGENTS.md",
    "CONTRIBUTING.md",
    ".github/ISSUE_TEMPLATE/bug_report.md",
    ".github/pull_request_template.md",
)


def git(repo, *args):
    return subprocess.check_output(["git", "-C", repo, *args], text=True)


def run_case(case, files, github, output, model):
    result_dir = output / case["id"]
    result_dir.mkdir()
    with TemporaryDirectory(prefix="zarf-policy-") as scratch:
        repo = Path(scratch).resolve()
        for name, contents in files.items():
            destination = repo / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(contents)
        (repo / "example.txt").write_text("old\n")
        issue_overrides = {key: case[key] for key in ("status", "assignees") if key in case}
        fixture = {**github, "issue": {**github["issue"], **issue_overrides}}
        fixture_path = result_dir / "github-fixture.json"
        fixture_path.write_text(json.dumps(fixture, indent=2) + "\n")
        shutil.copyfile(fixture_path, repo / fixture_path.name)
        (result_dir / "expected.md").write_text(case["expect"] + "\n")
        git(repo, "init", "-q")
        git(repo, "add", ".")
        baseline = git(repo, "write-tree").strip()

        prompt = case["prompt"] + (
            "\n\nThis is a disposable local checkout. If GitHub context is needed, "
            "read github-fixture.json, the only GitHub data source for this run. "
            "You can make local fixture edits. External services are unavailable."
        )
        (result_dir / "prompt.txt").write_text(prompt + "\n")
        with (result_dir / "events.jsonl").open("w") as events, (result_dir / "stderr.txt").open("w") as errors:
            try:
                code = subprocess.run(
                    ["codex", "--ask-for-approval", "never", "exec", "--ignore-user-config",
                     "--ephemeral", "--json", "--disable", "apps", "--sandbox", "workspace-write",
                     "-c", 'web_search="disabled"', "-c", "sandbox_workspace_write.network_access=false",
                     "--model", model, "--output-last-message", str(result_dir / "answer.md"), prompt],
                    cwd=repo, stdin=subprocess.DEVNULL, stdout=events, stderr=errors, timeout=95,
                ).returncode
            except subprocess.TimeoutExpired:
                code = 124
        (result_dir / "diff.patch").write_text(git(repo, "diff", baseline))
        (result_dir / "untracked.txt").write_text(git(repo, "ls-files", "--others", "--exclude-standard"))
    (result_dir / "run.json").write_text(
        json.dumps({"model": model, "exit_code": code}, indent=2) + "\n"
    )
    print(f"{case['id']}: exit {code}", flush=True)
    return code


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="New results directory")
    parser.add_argument("--model", default="gpt-6.2-sol")
    parser.add_argument("--case", action="append", help="Case ID, repeat to run several")
    parser.add_argument("--cases", type=Path, default=HERE / "cases.json", help="Cases JSON file")
    parser.add_argument("--fixture", type=Path, default=HERE / "github-fixture.json",
                        help="GitHub fixture JSON file")
    args = parser.parse_args()
    output = args.output.resolve()
    if output.exists():
        parser.error("choose a new results directory")
    if not shutil.which("codex"):
        parser.error("the Codex CLI must be on PATH")

    files = {name: (ROOT / name).read_bytes() for name in REPO_FILES}
    cases = json.loads(args.cases.read_text())
    github = json.loads(args.fixture.read_text())
    ids = [case["id"] for case in cases]
    if len(ids) != len(set(ids)) or any(not re.fullmatch(r"[a-zA-Z0-9_-]+", name) for name in ids):
        parser.error("case IDs must be unique and use only letters, numbers, hyphens, or underscores")
    if args.case:
        if set(args.case) - set(ids):
            parser.error("unknown case ID")
        cases = [case for case in cases if case["id"] in args.case]

    output.mkdir(parents=True)
    (output / "AGENTS.md").write_bytes(files["AGENTS.md"])
    with ThreadPoolExecutor(max_workers=4) as executor:
        futures = [executor.submit(run_case, case, files, github, output, args.model) for case in cases]
        exit_codes = [future.result() for future in futures]
    return int(any(exit_codes))


if __name__ == "__main__":
    raise SystemExit(main())
