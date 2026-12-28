# CI execution and evidence

A push to main first looks for a pull request run that already tested the same
tree. `tools/ci/find_tested_run.py` accepts a merge commit only if a CI run of
its pull request passed on attempt 1 and that run's browser gate recorded the
exact tree of the merge. The other jobs are then skipped, and the run summary
links to the accepted run. A direct push, a squash merge, a merge that changed
the tree, or any error in the search runs the full tests. Pull requests and
manual runs always run them.

Checks and units, the shared Chromium assertion probe, two characterization
workers and WebKit can start independently. The browser matrix starts after a
short job resolves `tests/baselines/browser-shards.json`. Chromium jobs
install Chromium and the WebKit job installs WebKit. The binary cache key
includes the installed Playwright package version, OS, architecture and
browser. Each job runs `playwright install --with-deps` to install Linux
system dependencies. [Playwright CI guidance](https://playwright.dev/python/docs/ci)

Main CI and release baseline recording use `tools/ci/use-ubuntu-archive.sh`
to select one Ubuntu mirror, disable other apt source files, reject active
entries in `/etc/apt/sources.list`, and configure three apt retries.

`browser_suite.py` measures subprocess wall time from startup to exit,
including browser setup. A planned part runs in its own subprocess with
its normal setup. The browser join reads the raw logs to verify each
Premerge section and checkpoint count, then reports Premerge as one suite.
The probe has its own artifact and the browser gate requires its success.
Forte2 and Psi4 compatibility environments can use a same-day cache.
Scheduled compatibility checks solve a fresh environment.

[CI timing and runner limits](maintenance/ci-timing.md) describes the
scheduling measurements, the shard refresh tool and the queue-time
accounting. A shard that runs more than 25% over its planned time produces a
warning. Smoke remains an intact suite in its own shard.

Workers run each assigned suite once and retain its actual nonzero exit code and raw log. Completing evidence collection does not certify the gate. `join_browser_shards.py` requires every planned shard and all 39 unique suites, verifies test hashes, recomputes each failure classification from raw logs and current workflow source, then checks exactly **39 passing /0 failing /39**. The accepted set is intentionally empty after#11/#45 and#52/#53 were repaired. Both exporter completion/activation records remain required by the policy check, including four fresh Save readbacks per site. Any failure, omission, duplication or different arithmetic blocks; the semantic matcher stays for attribution and negative controls, not as an allowance. [Diagnostic39129507791](https://github.com/evangelistalab/vibemol/actions/runs/39129507791) invalidated Edit320's fixed-sleep expectation: observable compact readiness and a presentation boundary now precede the unchanged overflow comparison and comparand log. #21 is closed as test synchronization; diagnostic results never supply merge acceptance.

Each characterization worker runs one full 102-capture pass, checks unchanged committed goldens using the existing float-only tolerance, exercises four fresh launch/theme identity contexts and verifies session camera pinning. It explicitly leaves repeat certification pending. `join_characterize.py` independently checks both golden comparisons, exact serialized capture equality, the current48-slot compositions and all reason minima in eight contexts. Workbench has47live+1legacy-only known absence; legacy has48live+0absent. PR75 removed four explicitly retired null slots; earlier52-slot results retain their historical compositions. Pixel hashes remain diagnostic. The default local two-run command and the separate original-tag baseline recording workflow retain their behavior.

Both joins require identical commit/tree, app/QA/golden/manifest hashes and CI run/attempt. Missing, duplicated, unfinished or mixed worker evidence fails. Joins run after failed workers so available diagnostics survive. Artifacts are:

- `browser-suite-{shard}`: all raw suite artifacts, `browser-suite/browser-results.json` and `browser-suite/{suite}/run.log`.
- `browser-results`: the independently joined result and raw logs in manifest order.
- `shared-assertion-probe`: the standalone assertion probe's browser and wait diagnostics.
- `characterize-{1,2}`: one full capture pass and its four identity contexts under `characterize/`.
- `characterization-results`: both captures, combined eight-context identities and exact-repeat evidence.
- `webkit-properties`: the independent WebKit interaction evidence (it may emit no artifact on success).
- `construction-order`: Stage 5 checks/unit retains the inverse audit report and exact source/run identity. It uses pinned test-only Babel packages and full Git history; it checks app/module construction plus newly introduced parameters/locals inside existing wrappers and callbacks.

Report push to the last required check, including queue, setup and artifact overhead. For a timing dispatch use dispatch to the last required check. Compare the critical path and cache hits using the job and step timestamps.

## Notebook smoke evidence

The widget smoke waits for an idle JupyterLab kernel and a dialog-free notebook before the first input. Each Shift+Enter must advance its cell prompt before the output checks begin. The test logs prompts, kernel state, open dialogs, focus, input delivery, elapsed time and the server log tail on pass and failure. It verifies a presented, non-blank VibeMol canvas and checks the same region in the saved PNG. Failures save a full-page diagnostic screenshot in the test artifact directory.

## Additional Stage 5 gates

The checks/unit job now requires the inverse construction-order audit in `tests/baselines/stage5/construction-order.json`; its separate artifact makes ten core artifacts, plus optional WebKit output. The self-test includes old-wrapper parameters and an early reading closure inside an existing callback. Unresolved early activation is a failed gate.

Historical trajectory5a/vibration5b gates required an unchanged#11 failure signature. Those strict policy fixtures remain tested. The current post-release policy explicitly requires39/0/39, every suite passed, an intentionally empty accepted set, and both complete exporter records. The earlier35/2/37 two-workflow allowance belongs to the historical#11/#45 repair, not the current gate. The join independently recomputes the records from raw logs; `tools/check-refactor-run.py` checks both sites and all activation/fresh-Save fields. Historical strictness never substitutes for the newly authorized composition.

Report Looks wall time and the actual completion of BOTH Studio and Properties material-family paths for every group run. If either path was not reached, record coverage as not exercised rather than absence of recurrence. The material-preset intermittent remains open after a passing run.

## Shared browser cache scope

The saved keys were correct, but all entries were under `refs/pull/N/merge`. The cache API confirmed no integration-branch entry; later PRs cannot restore another PR merge ref. `playwright-cache.yml` warms Chromium and WebKit on a trusted branch push when dependency/CI files change, using exactly the worker keys. PR27 disproved feature-branch priming: all eight jobs missed despite identical keys and versions. The merged workflow then saved both exact keys on `refs/heads/codex/app-js-decomposition` in automatic run39095059338. Warm only main/integration after relevant pushes; require the next PR’s actual restore logs before claiming the cache task complete. System dependencies are still installed on every worker. Verify actual cache hits from each candidate log; do not infer them from the presence of an action. See [GitHub cache scope](https://docs.github.com/en/actions/reference/workflows-and-actions/dependency-caching).

Ordinary CI and active diagnostics install `api/requirements-ci.lock`, including the same Playwright/transitive package versions, with Python3.12.15. The API client keeps its wider supported range in `api/requirements.txt`; the lock constrains CI deliberately. The published-tag baseline recorder retains its historical1.64.0 provenance and is not a control-comparison workflow. New diagnostic artifacts record the lock SHA256, installed versions and browser revision.

Issue50 arrival mode is part of the standing `smoke_input_diagnostic.py` tool. It executes the original complete prefix through the grow-add section, with the600ms assertion unchanged, and observes the existing authoritative selection setter. Native input, setter bounds, callback completion, first wait observations and frame/long-task records have separate timestamps. A late receipt never converts an original assertion failure into a pass. The separate30s observation ceiling reuses the existing default browser-wait ceiling solely to collect a late or missing receipt; it is not the selection budget. Five independent workers measure one activation each, without retries.

The#45 completion gate holds `performance.now()` before Start while real frames and input delivery continue. The render loop feeds that time to both playback owners, whose recording-start paths reset their timestamps. Every later delta is zero until the test releases the gate. This proves natural completion cannot overtake pointerdown, even if host action delivery stalls. The gate releases after the early-Stop click or between press/key-down and release/key-up for the product regression. No sleeps, retries or longer recording window establish readiness. Native MediaRecorder verification is available with `tests/e2e/video_export_activation.py`; Smoke uses its existing recorder stubs. #11 and#45 remain separate ledger entries.

## One-run infrastructure characterization (40396382688)

The repository is public; ordinary jobs use standard GitHub-hosted ubuntu-latest
VMs, not self-hosted runners. The one explicitly dispatched profile observed
Ubuntu24.04 image20261023.334.3, Linux6.17.0-1022-azure, four vCPUs (Intel Xeon
6973P-C),16,372,440KiB guest RAM, and a145GB root volume with85GB available.
These are observed VM values, distinct from GitHub's documented nominal runner
specifications. Each ordinary shard has its own VM; suites within a shard remain
serial. Chromium uses software SwiftShader.

Using the ordinary Python3.12.15/Playwright1.64.1 lockfile, the original Edit
prelude and unchanged slab assertions ran once on the actual2,000-atom/5,400-bond
scene.196 one-second samples include144 complete dense-phase process-tree
observations: peak PSS1,050,133KiB (~1.00GiB), at least14,397,880KiB (~13.73GiB)
host memory available. V8 used42.1MB against a3.76GB heap limit. Memory-pressure
some/full totals stayed0; memory-controller files were unavailable and are not
reported as zero.29 missing process-memory observations all occurred during
retirement as children exited. These are sampled peaks, not allocation maxima.

Dense-phase CPU utilization was98.43% across the four vCPUs, with zero recorded
steal ticks and no cgroup throttled time. This measures CPU saturation, not memory
limit proximity. It neither diagnoses the old unclassified navigations nor proves
that every timeout was external machine noise. No individual timeout issue is
filed from this profile; new occurrences belong in the shared infrastructure
record with their evidence. A distinct product mechanism stays separate.

The organization API reports the Free plan and larger hosted runners unsupported.
GitHub offers8-vCPU/32GB Ubuntu and larger configurations to Team/Enterprise
organizations; those runners are billed even for public repositories. Moving to
one requires an administrator's plan/billing/runner configuration change. No such
change was made. A controlled8-vCPU comparison would address the measured CPU
limit; increasing RAM alone is not supported by this profile.

Compact reference: tests/baselines/runner-characterization.json. Raw process,
pressure, runner identity and scene evidence: diagnostic run40396382688. This is
not ordinary merge acceptance, a recurring benchmark, or a new performance gate.
Sources: https://docs.github.com/en/actions/reference/runners/github-hosted-runners
and https://docs.github.com/en/actions/concepts/runners/larger-runners and
https://docs.github.com/en/actions/reference/runners/larger-runners.

## Verification tiers and local diagnostics

Run the source checks, units and audits in Tier 1. `make test-affected` prints
the matched paths and suite selections, then runs the corresponding shards in
parallel. The default comparison is against `origin/main`. To change it, pass
`BASE=<ref>`. Supply `FAILED_REPORT=<path-to-browser-results.json>` from the
latest CI run to include its failing suites. The suite-map unit checks all
tracked app, source and browser-harness paths.

Use `python3 tools/run_browser_shards_parallel.py` for a full local browser
diagnostic, or pass explicit suite paths. The launcher prints its `--jobs`
setting and defaults to two parallel shards, including with `--hardware-gl`.
Each shard has a loopback static server and separate
artifacts. The existing suites keep their browser and fresh-context lifecycles.
Specialized servers such as the Asset Cache deployment simulation keep their
own handlers. The standard join verifies evidence for the selected scope.

Only one session runs local browser suites on a machine at a time. The runner
records the one-minute host load at launch and every 30 seconds. A sample
above the logical core count triggers a warning and marks the run `contended`
in `run-summary.json`. Its results are not timing evidence. Pass `--max-load N`
to refuse to start when the initial load exceeds N.

For local Tier 1, use `--hardware-gl` or `VIBEMOL_LOCAL_GL=hardware` to opt
into hardware Chromium. The checks still execute. CI owns pixel-dependent
acceptance and uses SwiftShader for ordinary Chromium tests.

Use `node tools/audit-edit-api.cjs --record <target>... --reason "<text>"` to
record authorized edits to existing functions or named top-level statements.
Use `statement:<binding>` for an assignment or declaration and
`statement:let:<binding>` to select a `let` declaration when the binding also
has an assignment. Use `--delete <target>` for a function or standalone
declaration with all references removed. The recorder derives original
fingerprints from the pinned base commit and keeps the reason verbatim.
The under-15 rule applies to new or declared helper units. Existing
functions being edited keep their listed units, and `--unit <helper>`
adds a measured helper to the preceding target.

The 20 Looks cases now run in three parts, Materials, Surfaces and Presets.
The split unit checks each original case exactly once, original case bodies
and the original checkpoint inventory. The 0.12.2 plan
used the median of three CI measurements for each suite or Premerge part,
including separate measurements for all three Looks suites. Case timings
are logged separately. Smoke runs alone. Planned times exclude job setup,
artifact transport and joins.

The plan of 2026-12-28 uses the median of four full runs from their job logs. It has 10
shards with a target of **1,596 s**, the time of `looks_presets.py`. The first two full
runs with it took 34 and 40 minutes. [Next step](roadmap.md#2-shorter-browser-tests)

## Browser worker configuration

The historical 37-entrypoint plan used the direct synchronous Python Playwright
library. There is no Playwright Test/pytest worker pool or half-CPU worker
default in this execution path. `browser_suite.py` starts one suite with blocking
`subprocess.run` and waits for it to exit before starting the next. Per runner:

| Shard | Suite entrypoints | Concurrent suite workers |
| --- | ---: | ---: |
| Smoke | 1 | 1 |
| Looks | 1 | 1 |
| balanced-1 | 11 | 1 |
| balanced-2 | 12 | 1 |
| balanced-3 | 12 | 1 |

The two characterization jobs and WebKit also use one synchronous owner each on
separate hosted VMs. GitHub matrix concurrency is not a Playwright worker count
inside one VM. The original 40396382688 CPU profile already launched exactly one
browser, one context and one page before measuring98.43% CPU use. One browser's
software renderer can use multiple processes and threads. Re-reading the 144
saved dense-phase samples accounts for 98.41% of the VM CPU capacity in the
observed process tree, including 97.65% in Chrome processes (against 98.43%
whole-VM busy time). No second profile was dispatched. Process names cannot
distinguish GPU and renderer roles; this does not diagnose old timeouts. A one-worker owner
also does not mean one page: Looks persistence/library tests and Sessions'
cross-tab test deliberately open additional pages. Killing those pages would
change test coverage, not configure a worker pool.

`tests/baselines/browser-worker-configuration.json` enumerates all37 suites and
the source hash of the serial runner. No ignored `--workers` argument or inert
worker-count environment variable has been added. The first automatic main run
after PR76,40434881659, provides a further observation of the existing one-worker
configuration against the identical tested PR tree/run40428946697. Its wall-time
and recorded long-task comparison is **1→1 observational variation**, not a
2→1 concurrency experiment or a causal claim about contention. No extra CI run
is dispatched for that observation.

The completed 1→1 observation is recorded in
`tests/baselines/browser-worker-observation.json`. Both runs independently
passed the full 37/0/37 conjunction (738 checks) on the identical tree and
Playwright 1.64.1 / Chromium 156 software renderer:

| Run | Whole CI | Looks |
| --- | ---: | ---: |
| PR76 / 40428946697 | 42.8333 min | 1097.47 s / 18.2912 min |
| main / 40434881659 | 43.1333 min | 1651.18 s / 27.5197 min |

Whole time increased by 18 s (0.7004%); balanced-2 was critical in both runs. Both
material-family paths completed in both, with no appearanceMaterialPreset
timeout in either covered run; its risk remains open. Across the same 31 product
wait windows (synthetic controls excluded), wait-overlapping long-task durations
were median 142→108 ms, p95 546→797 ms, maximum 6217→4476 ms. The summed
duration of those tasks increased from 21,078 to 28,210 ms. These mixed changes do not establish
improvement, especially since no worker configuration changed. No drift
threshold or new allowance was added.


## 0.10.1 release preparation

The historical0.10.0 dataset was captured at
`3425e0231b71eeb8b8a11523806990f553265cba`. Its release tag now names the
shipping commit`44bcb5d534cecba27fd0ccfc60f74324a0920b73`. The comparator pins
capture SHAs, so correcting that tag does not redirect historical comparisons.
Raw historical evidence retains its original identity.

The first authorized0.10.1 recording, run40444609180, captured source
`1c4f2a23552f9f68a9723987c3cf3bc318ccc43f` on the CI-only branch after the tag
correction was verified. Two independent jobs each recorded102 captures twice;
all four serialized capture files are identical. Compared with the old goldens,
exactly204 leaves change: `session.appVersion` and
`session.preset.appVersion` in each capture,0.10.0→0.10.1. There are zero other
capture differences. No value was projected or rewritten, and no version
mapping helper exists. Golden promotion changes the repository tree after
capture; the comparator therefore pins the capture source, not the later
release commit. Both remain ancestors when local main fast-forwards.

Recording is separate from acceptance. The promoted candidate must pass its own
complete first ordinary37/0/37 conjunction, both exporters,102 goldens twice,
48-slot identity composition/eight contexts/all minima, units, WebKit and
construction-order audit. Material-family coverage is not exercised by the
recording; it must be reported from the ordinary Looks suite.

Main and the0.10.1 tag must remain unpushed until Francesco checks local main.
GitHub Pages publishes the repository root from main at vibemol.org, independently
of ordinary CI. Pushing main therefore publishes production after its Pages
build. The CI-only branch must not be merged through GitHub; fast-forward local
main to its exact accepted head for the human check. After sign-off, push main,
tag that exact commit, verify the Pages build and served tree match it, then
delete the CI branch. Beta deployment is retired; no beta workflow is dispatched.


The original promotion at `51b90e5` passed first ordinary run 40447991258
(37/0/37, complete conjunction). The human then explicitly included beta
retirement #77 in 0.10.1. That later candidate removes the obsolete channel
global, toolbar badge/styles, version suffix and beta deployment workflow.
The original capture and its metadata remain immutable; the authorized cleanup
must pass its own complete first gate against the unchanged 0.10.1 goldens.
The original version-only source identity statement applies to the recording
and its original promotion, before this separately audited cleanup.


Run 40505038734 on beta candidate b31f736 is rejected overall: both
characterization workers found exactly the retired toolbarChannelBadge ID
missing from every one of102 DOM inventories. Their full serialized captures
match each other, and every other value and numeric type matches the prior
baseline exactly. Its browser gate passed37/0/37; this does not accept the
failed characterization gate. The human then authorized a fresh CI recording
of exactly those102 ID removals, preserving all other values/types. No mapping
or ordinary comparison exception is permitted. The earlier C0 recording remains
immutable historical evidence; the unpublished0.10.1 dataset will pin its new
actual capture SHA after the replacement recording is independently verified.


Replacement recording40512282141 captured47b9fa63399fa25bbdc7f37f45d6da8ac2bb3802
with two independent jobs, each recording102 captures twice. All four serialized
capture files match exactly. Compared with the preceding0.10.1 recording, the
only change is exactly one toolbarChannelBadge removal from dom.ids per capture,
102 total; all other values and numeric types match exactly. Against the
published0.10.0 baseline,204 version leaves and those102 ID entries change, with
no other differences. The raw CI-generated golden is promoted without rewriting
values. No ordinary comparison helper, mask or tolerance changes. The new
candidate needs its own complete first gate; recording does not supply it.
