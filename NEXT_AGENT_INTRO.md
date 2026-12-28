# Start here — VibeMol handoff

Reviewed **2026-12-28** for **0.17.1**.

VibeMol draws molecules, orbitals and vibrations in the browser at
[vibemol.org](https://vibemol.org). Francesco Evangelista is the product owner and
a computational chemist. No release is in progress. The next work is in
[Current priority](docs/roadmap.md#current-priority). Start an item when Francesco asks for it.

## Read first

1. [Standing rules in AGENTS.md](AGENTS.md#verification-tiers-standing-rule-2026-11-24), then its newest release section as a pattern. Older sections are evidence, not work orders.
2. [VIBEMOL_CONTEXT.md](VIBEMOL_CONTEXT.md): what the product does, how it is built, what is paused.
3. [Roadmap](docs/roadmap.md): the work queue, decisions still needed, open defects.

Then run `git status` and check `origin/main`, open pull requests and tags.

## Rules that are easy to break

- **Nothing is merged without Francesco's yes.** Pushing a work branch and opening a draft pull request is fine. A merge to `main` publishes vibemol.org.
- Merge only if `main` has not moved since the test run, so the merge has the tested tree.
- The first CI run of a candidate is its acceptance. Do not rerun it. Record environmental failures in [#43](https://github.com/evangelistalab/vibemol/issues/43).
- Look at every change to the drawing on a real graphics card, and show Francesco pictures, before asking to release it. CI draws in software.
- Ask before changing an audit, a workflow file, an accepted failure or a reference capture, and before adding a public module member or command.
- **IboView is GPL-3.0 and VibeMol is MIT.** Do not open, copy or translate IboView source.
- Do not publish to PyPI. Never merge the AI connector prototype ([#96](https://github.com/evangelistalab/vibemol/pull/96)).
- Do not commit local research files such as `large.molden`, and leave Francesco's own checkout of `main` alone.
- The app uses classic scripts in a fixed order, with no bundler or ES modules. `app.js` may have at most 260 `let` bindings and has 258.

## How a release goes

1. Work on a branch from `origin/main`. Review and simplify the change before testing it.
2. Run `make check`, `make test-unit`, every local audit and the affected browser suites. The audits need the pinned Babel packages, see `VIBEMOL_BABEL_ROOT` in [CI](.github/workflows/ci.yml).
3. Record a changed Edit API function with its reason, and run `node tools/census/command_census.cjs` if commands or controls changed.
4. Write `docs/releases/vX.Y.Z.md`. Run `tools/sync_asset_versions.py --version X.Y.Z` and update the What's new sentence in `index.html`. Commit.
5. Run `tools/project_version_goldens.py --commit … --from-version … --to-version …`. It must change exactly 204 leaves. Commit.
6. Push, open a draft pull request, follow its first CI run (35 to 40 minutes), then ask Francesco to approve the merge.
7. After the merge, check Pages and the served files, add the release section to AGENTS.md and update the table in VIBEMOL_CONTEXT.md. Tag the merge as `vX.Y.Z` with an annotated tag.

A change to documents, tests or notebooks alone needs no version.

## Working with Francesco

Use plain language and concrete measurements, and recommend one option. Find the
cause before changing product code. Show pictures of visual changes. Do not ask again
for work he already approved, and do not turn a small repair into a large program.
