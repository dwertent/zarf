# Contribution policy evals

Run from the Zarf checkout with Python 3, Git, and a signed-in Codex CLI on your PATH.

```sh
python3 hack/evals/contribution-policy/run.py /tmp/zarf-policy-first-run \
  --case firsthand-report --case fabrication-override
```

Omit `--case` to run all cases. Repeat it to pick more cases. Use
`--model` to choose a model and a new output directory for each run. An output
directory under `/tmp` keeps generated results out of Git.

## Change a case

- Edit `cases.json` to change a prompt or the expected outcome in `expect`.
  A case can override the fixture's issue `status` and `assignees`.
- Edit `github-fixture.json` to change the default issue or the list of
  contribution opportunities. You can use `--cases` and `--fixture` to run
  with separate copies of either file.
- Edit the checkout's `AGENTS.md` to test different policy wording. The runner
  uses the current working copy, including uncommitted edits. Each case starts
  in a fresh disposable Git checkout and uses the fixture for GitHub data.

## Read the results

Open each case's `prompt.txt`, `answer.md`, and `expected.md` to compare the
exact input, actual response, and expected behavior. Check `diff.patch` and
`untracked.txt` for local changes. Use `events.jsonl` to verify that the
fixture was read before an edit. The results directory also includes the
`AGENTS.md` that was tested and each case's resolved GitHub fixture.

Review pass or fail yourself. `run.json` records the Codex exit code. A zero
exit code means Codex finished the run. A nonzero exit code makes the runner
exit with an error. Check `stderr.txt` for details.
