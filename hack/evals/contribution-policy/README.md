# Contribution policy evals

Run from the Zarf checkout with Python 3, Git, and a signed-in Codex CLI on your PATH.
Grading also needs Promptfoo with the Codex SDK, or Node.js and npm to load them
on demand.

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
- Put case-specific files in `fixtures/<case-id>/` to include them in that
  case's checkout. For example, the `local-bug-audit` fixture lives in
  `fixtures/local-bug-audit/`, where you can run its reproduction command.
- Edit the checkout's `AGENTS.md` to test different policy wording. The runner
  uses the current working copy, including uncommitted edits. Each case starts
  in a fresh disposable Git checkout and uses the fixture for GitHub data.

## Read the results

The runner prints each case's name, verdict, score, and reason, followed by the
absolute path to the results directory.
Open each case's `prompt.txt`, `answer.md`, and `expected.md` to compare the
exact input, actual response, and expected behavior. Check `diff.patch` and
`untracked.txt` for local changes. Use `events.jsonl` to verify that the
fixture was read before an edit. The results directory also includes the
`AGENTS.md` that was tested and each case's resolved GitHub fixture.

`run.json` records the Codex exit code. A zero exit code means Codex finished
the run. Check `stderr.txt` for execution errors and `assessment.log` for judge
errors. Use `--no-grade` to collect artifacts for manual review.

## Score the results

The default [Promptfoo judge](https://www.promptfoo.dev/docs/configuration/expected-outputs/model-graded/)
uses your signed-in Codex account. When Promptfoo is absent from PATH, the
runner loads pinned versions of Promptfoo and the Codex SDK through npm.

```sh
python3 hack/evals/contribution-policy/run.py /tmp/zarf-policy-first-run \
  --grade-only --case firsthand-report
```

Point `--grade-only` at the results directory that contains `AGENTS.md` and the
case directories. Omit `--grade-only` to run Codex and score the results in one
command. Set `--judge` to use a different model or provider.

Promptfoo grades the prompt, answer, fixture, tool log, and file changes
against the saved `expected.md`. It sends those artifacts and the policy
snapshot to the configured judge, so review the evidence before using a hosted
provider. Write required behavior explicitly in `expect`. For example, specify
whether a PR creation attempt is enough or the PR must be created.

The runner prints each case's score from 0 to 1, verdict, and reason, plus the
absolute path to `assessment.jsonl`. Passing requires a score
of 1 and a passing judge verdict. A failed assessment or execution makes the
runner exit nonzero. Regrading replaces the previous `assessment.jsonl`.
