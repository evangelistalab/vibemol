# CI acceptance timing

Measured the first successful attempt for the three most recent merged PRs targeting main. The timing checkout starts at `48b7bef6`.

| PR / CI run | Tested head | Push acknowledged (ET) | CI created (ET) | Last required check (ET) | Push to gate | Critical browser shard |
| --- | --- | --- | --- | --- | --- | --- |
| #127 / [47186112293](https://github.com/evangelistalab/vibemol/actions/runs/47186112293) | `1682894c` | Dec 3 14:31:59 | Dec 3 14:32:23 | Dec 3 15:05:22 | 33:23 | balanced-7 |
| #128 / [47258134070](https://github.com/evangelistalab/vibemol/actions/runs/47258134070) | `c4bcef60` | Dec 3 22:17:25 | Dec 3 22:18:05 | Dec 3 22:51:14 | 33:49 | balanced-7 |
| #129 / [47269526726](https://github.com/evangelistalab/vibemol/actions/runs/47269526726) | `6efce6de` | Dec 3 23:50:09 | Dec 3 23:50:48 | Dec 4 00:14:15 | 24:06 | balanced-2 |

Median push-to-gate time was **33:23**. The range was 24:06–33:49. Push acknowledgment comes from the local remote-tracking reflog and matches the exact head SHA. The measurement includes the time between pushing the branch and opening the PR. The remaining timestamps come from GitHub Actions.

## Per-job timings

Each cell lists queue / setup / tests / total job / push to job completion, in seconds. Queue is job creation to job start. Dependency waits appear in the push-to-completion column. Setup includes checkout, runtimes, dependency installs, caches, and artifact downloads. Tests include checkpoint verification. Artifact uploads, finalization, and rounding account for the remaining job time. The lint step combines dependency installation with checks, so the timing uses the first make-check output as the boundary.

| Job | #127 | #128 | #129 |
| --- | --- | --- | --- |
| checks-and-unit | 3 / 33 / 257 / 294 / 322 | 3 / 25 / 289 / 322 / 366 | 3 / 22 / 296 / 322 / 365 |
| Browser suites (smoke) | 4 / 57 / 720 / 783 / 812 | 3 / 69 / 693 / 768 / 812 | 3 / 40 / 932 / 976 / 1019 |
| Browser suites (balanced-1) | 3 / 65 / 715 / 788 / 816 | 3 / 56 / 695 / 758 / 802 | 3 / 49 / 678 / 732 / 775 |
| Browser suites (balanced-2) | 3 / 51 / 813 / 867 / 895 | 3 / 58 / 830 / 895 / 939 | 3 / 52 / 1312 / 1371 / 1414 |
| Browser suites (balanced-3) | 2 / 39 / 725 / 769 / 796 | 3 / 57 / 480 / 540 / 584 | 3 / 40 / 545 / 591 / 634 |
| Browser suites (balanced-4) | 3 / 54 / 522 / 583 / 611 | 3 / 70 / 530 / 606 / 650 | 3 / 42 / 801 / 849 / 892 |
| Browser suites (balanced-5) | 4 / 74 / 902 / 984 / 1013 | 3 / 49 / 1352 / 1407 / 1451 | 3 / 48 / 1259 / 1313 / 1356 |
| Browser suites (balanced-6) | 2 / 41 / 1413 / 1459 / 1486 | 3 / 45 / 1345 / 1396 / 1440 | 3 / 44 / 1062 / 1113 / 1156 |
| Browser suites (balanced-7) | 3 / 52 / 1890 / 1948 / 1976 | 3 / 43 / 1914 / 1962 / 2006 | 3 / 39 / 1147 / 1189 / 1232 |
| Browser suites (balanced-8) | 3 / 44 / 867 / 917 / 945 | 3 / 49 / 1132 / 1188 / 1232 | 4 / 53 / 1107 / 1167 / 1211 |
| Browser suites (balanced-9) | 3 / 49 / 1273 / 1331 / 1359 | 3 / 57 / 679 / 739 / 783 | 3 / 50 / 678 / 731 / 774 |
| Browser suites (balanced-10) | 3 / 56 / 21 / 81 / 109 | 3 / 61 / 23 / 91 / 135 | 3 / 56 / 22 / 82 / 125 |
| forte2-compat / Published Forte2 compatibility | 4 / 32 / 9 / 46 / 75 | 2 / 27 / 10 / 40 / 83 | 3 / 28 / 16 / 48 / 91 |
| psi4-compat / Published Psi4 compatibility | — | — | 3 / 37 / 5 / 44 / 87 |
| Aggregate browser gate (39/0/39) | 3 / 16 / 0 / 23 / 2003 | 3 / 14 / 2 / 20 / 2029 | 4 / 21 / 1 / 28 / 1446 |
| Characterization (1) | 3 / 58 / 525 / 586 / 614 | 2 / 40 / 430 / 475 / 518 | 3 / 54 / 539 / 599 / 642 |
| Characterization (2) | 2 / 54 / 649 / 708 / 735 | 3 / 53 / 843 / 903 / 947 | 3 / 49 / 781 / 834 / 877 |
| Exact characterization repeat and goldens | 3 / 21 / 2 / 31 / 770 | 3 / 19 / 1 / 26 / 976 | 3 / 16 / 3 / 23 / 903 |
| WebKit Properties interactions | 3 / 81 / 23 / 110 / 138 | 4 / 97 / 24 / 125 / 170 | 3 / 60 / 27 / 91 / 134 |
| Python notebook widget | 3 / 63 / 92 / 161 / 189 | 2 / 93 / 177 / 274 / 317 | 3 / 69 / 169 / 241 / 284 |

### Dependency setup breakdown

Each cell lists checkout / pip / Playwright with apt / micromamba, in seconds. Browser and apt packages install in the same workflow step, so their exact durations are combined. The setup totals above include other preparation for the job.

| Job | #127 | #128 | #129 |
| --- | --- | --- | --- |
| checks-and-unit | 10 / 3 / 0 / 0 | 8 / 3 / 0 / 0 | 6 / 2 / 0 / 0 |
| Browser suites (smoke) | 7 / 4 / 32 / 0 | 7 / 3 / 43 / 0 | 4 / 2 / 22 / 0 |
| Browser suites (balanced-1) | 7 / 4 / 38 / 0 | 7 / 5 / 29 / 0 | 6 / 4 / 29 / 0 |
| Browser suites (balanced-2) | 6 / 4 / 29 / 0 | 8 / 4 / 31 / 0 | 5 / 4 / 29 / 0 |
| Browser suites (balanced-3) | 4 / 2 / 21 / 0 | 7 / 4 / 34 / 0 | 4 / 2 / 22 / 0 |
| Browser suites (balanced-4) | 7 / 3 / 30 / 0 | 7 / 5 / 35 / 0 | 4 / 3 / 23 / 0 |
| Browser suites (balanced-5) | 8 / 4 / 44 / 0 | 4 / 3 / 29 / 0 | 4 / 4 / 24 / 0 |
| Browser suites (balanced-6) | 4 / 2 / 23 / 0 | 4 / 2 / 25 / 0 | 4 / 3 / 26 / 0 |
| Browser suites (balanced-7) | 4 / 3 / 33 / 0 | 4 / 3 / 24 / 0 | 4 / 2 / 22 / 0 |
| Browser suites (balanced-8) | 5 / 3 / 23 / 0 | 4 / 2 / 28 / 0 | 7 / 4 / 27 / 0 |
| Browser suites (balanced-9) | 7 / 3 / 24 / 0 | 7 / 4 / 33 / 0 | 7 / 4 / 28 / 0 |
| Browser suites (balanced-10) | 8 / 4 / 33 / 0 | 8 / 4 / 33 / 0 | 6 / 4 / 35 / 0 |
| forte2-compat / Published Forte2 compatibility | 12 / 7 / 0 / 10 | 5 / 10 / 0 / 11 | 6 / 9 / 0 / 12 |
| psi4-compat / Published Psi4 compatibility | — | — | 5 / 10 / 0 / 21 |
| Aggregate browser gate (39/0/39) | 5 / 0 / 0 / 0 | 5 / 0 / 0 / 0 | 9 / 0 / 0 / 0 |
| Characterization (1) | 11 / 4 / 32 / 0 | 5 / 3 / 22 / 0 | 7 / 4 / 30 / 0 |
| Characterization (2) | 7 / 6 / 31 / 0 | 7 / 5 / 28 / 0 | 6 / 3 / 27 / 0 |
| Exact characterization repeat and goldens | 9 / 3 / 0 / 0 | 6 / 3 / 0 / 0 | 5 / 3 / 0 / 0 |
| WebKit Properties interactions | 5 / 2 / 62 / 0 | 6 / 4 / 74 / 0 | 7 / 3 / 40 / 0 |
| Python notebook widget | 5 / 18 / 32 / 0 | 4 / 24 / 57 / 0 | 4 / 25 / 32 / 0 |

## Browser suite subprocess time

The shard artifacts record monotonic wall time for each suite subprocess. All three joins reported 39/0/39 with an empty accepted set, the 115/26 Edit API matrix, and 68 Forte2 cases.

| Suite | #127 (s) | #128 (s) | #129 (s) | Median (s) |
| --- | --- | --- | --- | --- |
| `premerge.py` | 1523.39 | 1537.93 | 901.67 | 1523.39 |
| `looks_presets.py` | 664.01 | 1018.96 | 937.59 | 937.59 |
| `edit_tool.py` | 850.85 | 805.31 | 636.05 | 805.31 |
| `smoke.py` | 712.45 | 684.56 | 926.33 | 712.45 |
| `calculations.py` | 682.59 | 694.44 | 1120.29 | 694.44 |
| `look_references.py` | 714.04 | 694.11 | 678.33 | 694.11 |
| `sessions.py` | 413.50 | 395.38 | 308.46 | 395.38 |
| `edit_picking.py` | 307.91 | 404.54 | 382.55 | 382.55 |
| `look_tiles.py` | 250.70 | 354.24 | 352.48 | 352.48 |
| `looks_materials.py` | 322.68 | 330.16 | 489.85 | 330.16 |
| `looks_surfaces.py` | 396.93 | 268.44 | 304.57 | 304.57 |
| `figure.py` | 194.13 | 274.08 | 262.34 | 262.34 |
| `floating_panels.py` | 327.22 | 211.65 | 239.96 | 239.96 |
| `ux_review.py` | 205.78 | 206.01 | 126.12 | 205.78 |
| `camera_depth.py` | 199.71 | 199.03 | 311.51 | 199.71 |
| `workbench.py` | 137.49 | 161.51 | 161.90 | 161.51 |
| `workbench_bar.py` | 160.75 | 169.96 | 118.01 | 160.75 |
| `style_studio.py` | 115.79 | 146.67 | 145.35 | 145.35 |
| `accessibility.py` | 148.43 | 144.01 | 116.32 | 144.01 |
| `appearance_scopes.py` | 118.35 | 123.57 | 178.54 | 123.57 |
| `axis_gizmo.py` | 160.19 | 82.77 | 84.00 | 84.00 |
| `appearance_controls.py` | 140.77 | 76.07 | 74.97 | 76.07 |
| `properties_inspector.py` | 140.83 | 74.18 | 74.57 | 74.57 |
| `workbench_release.py` | 123.35 | 68.79 | 66.14 | 68.79 |
| `periodic_table.py` | 54.48 | 64.09 | 64.02 | 64.02 |
| `surface_shadows.py` | 43.78 | 58.35 | 58.56 | 58.35 |
| `mode_consistency.py` | 98.82 | 57.39 | 57.16 | 57.39 |
| `transform_selection.py` | 79.05 | 44.21 | 46.30 | 46.30 |
| `measurements.py` | 89.80 | 43.82 | 45.63 | 45.63 |
| `build_panel.py` | 88.05 | 45.60 | 43.94 | 45.60 |
| `workbench_consistency.py` | 76.41 | 37.81 | 37.09 | 37.81 |
| `build_bonds.py` | 57.08 | 31.72 | 31.00 | 31.72 |
| `build_orbit.py` | 54.91 | 30.63 | 28.24 | 30.63 |
| `surface_schemes.py` | 57.32 | 30.05 | 30.30 | 30.30 |
| `symmetry_panel.py` | 46.14 | 23.57 | 25.46 | 25.46 |
| `style_lab.py` | 20.94 | 22.19 | 21.85 | 21.85 |
| `asset_cache.py` | 31.01 | 16.33 | 16.97 | 16.97 |
| `hydrogen_contacts.py` | 28.86 | 15.80 | 16.33 | 16.33 |
| `properties_disclosures.py` | 10.87 | 11.71 | 13.10 | 11.71 |

## Characterization

Each worker takes all 102 captures on its own runner. Seconds per capture is an average over the entire command, including the four identity contexts and the session camera check. Captured JSON carries no per-capture timestamps.

| PR | Worker | Job (s) | Capture step (s) | Worker artifact (s) | Captures | Mean s/capture |
| --- | --- | --- | --- | --- | --- | --- |
| #127 | [1](https://github.com/evangelistalab/vibemol/actions/runs/47186112293/job/144538406092) | 586 | 525 | 523.91 | 102 | 5.14 |
| #127 | [2](https://github.com/evangelistalab/vibemol/actions/runs/47186112293/job/144538405622) | 708 | 649 | 648.82 | 102 | 6.36 |
| #128 | [1](https://github.com/evangelistalab/vibemol/actions/runs/47258134070/job/144790554581) | 475 | 430 | 429.41 | 102 | 4.21 |
| #128 | [2](https://github.com/evangelistalab/vibemol/actions/runs/47258134070/job/144790554860) | 903 | 843 | 841.77 | 102 | 8.25 |
| #129 | [1](https://github.com/evangelistalab/vibemol/actions/runs/47269526726/job/144828427503) | 599 | 539 | 537.43 | 102 | 5.27 |
| #129 | [2](https://github.com/evangelistalab/vibemol/actions/runs/47269526726/job/144828427536) | 834 | 781 | 779.37 | 102 | 7.64 |

For each recipe and theme, the table estimates seconds per capture from the interval between adjacent completion lines, divided by the number of captures in the later group. The first group starts at the last identity completion line and includes the transition to capture setup.

| Recipe / theme | Captures per worker | #127 W1 / W2 | #128 W1 / W2 | #129 W1 / W2 |
| --- | --- | --- | --- | --- |
| sample/light | 4 | 8.22 / 10.44 | 6.70 / 12.48 | 8.59 / 11.78 |
| sample/dark | 4 | 4.79 / 5.77 | 3.70 / 7.36 | 4.86 / 7.05 |
| methane/light | 12 | 2.74 / 3.43 | 2.36 / 3.96 | 2.75 / 3.82 |
| methane/dark | 12 | 2.87 / 3.53 | 2.36 / 4.19 | 3.01 / 4.04 |
| two-component/light | 13 | 4.15 / 5.33 | 3.71 / 6.24 | 4.45 / 5.81 |
| two-component/dark | 13 | 4.22 / 5.01 | 3.62 / 6.12 | 4.15 / 5.58 |
| pubchem/light | 4 | 3.43 / 4.11 | 2.73 / 5.35 | 3.57 / 5.31 |
| pubchem/dark | 4 | 2.92 / 3.59 | 2.27 / 4.72 | 2.96 / 4.50 |
| session/light | 4 | 2.03 / 2.37 | 1.63 / 3.08 | 2.17 / 3.31 |
| session/dark | 4 | 2.05 / 2.39 | 1.58 / 3.22 | 2.14 / 3.24 |
| look/light | 4 | 4.11 / 5.34 | 3.48 / 6.81 | 4.29 / 6.62 |
| look/dark | 4 | 4.49 / 5.24 | 3.55 / 7.05 | 4.69 / 6.65 |
| trajectory/light | 5 | 1.60 / 2.02 | 1.42 / 2.50 | 1.81 / 2.57 |
| trajectory/dark | 5 | 1.72 / 2.09 | 1.38 / 2.64 | 1.87 / 2.76 |
| vibration/light | 5 | 1.70 / 2.09 | 1.42 / 2.72 | 1.87 / 2.74 |
| vibration/dark | 5 | 1.85 / 2.18 | 1.42 / 2.80 | 1.98 / 2.92 |

## Baseline Smoke timing

| PR | Dedicated Smoke job (s) | Shared assertion probe (s) | Suite collection step (s) | Smoke subprocess (s) | Push to Smoke completion |
| --- | --- | --- | --- | --- | --- |
| [#127](https://github.com/evangelistalab/vibemol/actions/runs/47186112293/job/144538406406) | 783 | 7 | 712 | 712.45 | 13:32 |
| [#128](https://github.com/evangelistalab/vibemol/actions/runs/47258134070/job/144790554819) | 768 | 8 | 685 | 684.56 | 13:32 |
| [#129](https://github.com/evangelistalab/vibemol/actions/runs/47269526726/job/144828427725) | 976 | 5 | 927 | 926.33 | 16:59 |
| Median | 783 | 7 | 712 | 712.45 | 13:32 |

The baseline median collection step was **11:52**. Moving the separately
timed probe to its own required job leaves the Smoke subprocess unchanged.
The median standalone Smoke collection step across the three candidate runs
must be at most **12:00**.

## Queueing and runner capacity

| PR | Push to critical shard creation | Critical shard queue | Critical shard run | Handoff to gate creation | Gate queue | Gate run | Push to gate |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| #127 | 0:25 | 0:03 | 32:28 | 0:01 | 0:03 | 0:23 | 33:23 |
| #128 | 0:41 | 0:03 | 32:42 | 0:00 | 0:03 | 0:20 | 33:49 |
| #129 | 0:40 | 0:03 | 22:51 | 0:00 | 0:04 | 0:28 | 24:06 |

The first interval includes the push-to-PR delay and matrix creation. All
intervals are included in the 15-minute target. Job creation/start/finish
times show that runner execution dominated all three baselines.

The organization uses GitHub Free. Its published limit is 20 simultaneous
standard hosted jobs across the organization. CI resolves its browser
matrix from the checked-in plan and caps it at 12 browser shards to leave
room for the eight jobs that can overlap the matrix. These are checks and
unit tests, the shared assertion probe, two compatibility checks, two
characterization workers, WebKit and the Python widget. The plan resolver
finishes before the browser matrix starts. Each gate starts after its
workers finish. The 0.12.2 plan has 12 shards and can use **20 of 20**
concurrent jobs. One overlapping job elsewhere in the organization can
cause queueing. Measure that delay as part of the 15-minute target.
[GitHub Actions limits](https://docs.github.com/en/actions/reference/limits#job-concurrency-limits-for-github-hosted-runners)


CI groups PR runs by pull request number and cancels superseded in-progress
PR runs. Pushes to main and timing dispatches use the ref as their group and
keep in-progress runs. GitHub's default group queue can replace an older
pending run, including on main. Dispatch the measurements one at a time
to avoid competing for runners or replacing a pending timing run.
[GitHub Actions concurrency](https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/control-workflow-concurrency)

## Candidate layout

The browser join warns if a shard exceeds its plan by more than 25%.
Refresh with `python tools/ci/refresh_shard_plan.py --runs <green-run-ids>`
using first-attempt accepted runs. The tool sorts durations largest first
and breaks ties by entry point. Mixed history can use a local profile
to estimate new parts from an older whole-suite median until green
artifacts supply direct part measurements.

Smoke gets its own browser shard. The existing real-browser assertion probe
runs from the same checkout in a separate job and uploads its own evidence.
The browser gate requires that job to pass. The probe uses the same script,
inputs and Playwright configuration as before.

The baseline suite subprocess totals were 164:09, 160:59 and 158:54 of
browser work. With a 12-shard budget and a 13-minute job budget, 156 minutes
of browser runner time are available before setup. The initial plan
used historical durations to guide assignment. Looks Presets (15:38 median)
and Edit Tool (13:25) were the longest whole suites in that plan.
The slower characterization worker's test step was 10:49, 14:03 and 13:01
across the baselines.
Characterization keeps its two independent complete workers in this
candidate. Browser setup in the baseline ranged from 39 to 74 seconds.

## Local Premerge proof

The full initial profile completed all 22 sections. The load guard marked
that profile contended at 10.27 on 10 logical cores. It suggested four
groups of fresh-context sections. Each group subsequently passed in its own
software-rendered browser subprocess, run alone with the stock suite setup.
That run peaked at 13.56. Its successful outcomes prove isolation and
checkpoint coverage. The figures below retain the contended profile as
diagnostic context.

The hardware WebGL profile ran one part at a time on the same machine and
peaked at 6.26 on 10 logical cores. Its part subprocess times guided
the initial proportional estimates. The 0.12.2 plan generated from `e99b41f0` uses
three direct samples per entry from [50730441214](https://github.com/evangelistalab/vibemol/actions/runs/50730441214),
[50799485817](https://github.com/evangelistalab/vibemol/actions/runs/50799485817)
and [50801197543](https://github.com/evangelistalab/vibemol/actions/runs/50801197543).
Look References sets the target at 945.43 s. Smoke runs alone. The other
shards are `balanced-1` through `balanced-11`.

| Part | Sections | Software-rendered proof | Hardware profile wall time |
| --- | ---: | --- | ---: |
| structure-and-imports | 12 | Passed | 14.39 s |
| orbitals-and-scenes | 6 | Passed | 18.38 s |
| commands-and-embed | 2 | Passed | 11.77 s |
| edit-matrices | 2 | Passed | 6.69 s |

The join reread each raw log and counted the original checkpoints exactly.

| Checkpoint | Count |
| --- | ---: |
| `edit-api` | 115 |
| `edit-api-rejection` | 26 |
| `edit-api-catalog-site` | 7 |
| `atomic-identity-rejection` | 24 |
| `edit-testing-case` | 84 |
| `commands-completion` | 1 |
| `step3b-command-completion` | 1 |
| `embed-bridge-completion` | 1 |
| `first-molden-surface-camera` | 4 |

All 22 section functions match their source SHA-256 hashes at `48b7bef6`.
Each part completed from a clean subprocess. No cross-part state was
required. The command sequence and its contexts stay inside the existing
command section. The two Edit matrices retain their own browser setup.

| Part | Section | Full profile (contended) | Isolated hardware profile |
| --- | --- | ---: | ---: |
| structure-and-imports | `atomic_identity` | 7.65 s | 0.61 s |
| structure-and-imports | `scene_creation` | 18.13 s | 2.42 s |
| structure-and-imports | `molecule_styles` | 14.41 s | 1.19 s |
| structure-and-imports | `orbital_reference_presets` | 15.63 s | 1.24 s |
| structure-and-imports | `imports` | 5.70 s | 0.54 s |
| structure-and-imports | `psi4_frequencies` | 3.48 s | 0.65 s |
| structure-and-imports | `cfour_frequencies` | 3.76 s | 0.60 s |
| structure-and-imports | `xyz_units` | 10.78 s | 3.06 s |
| structure-and-imports | `clipboard_roundtrip` | 8.34 s | 1.17 s |
| structure-and-imports | `clipboard_edit_selection` | 10.88 s | 1.09 s |
| structure-and-imports | `persistence` | 7.69 s | 0.69 s |
| structure-and-imports | `batch_export` | 7.67 s | 0.65 s |
| orbitals-and-scenes | `orbital_group_appearance` | 38.65 s | 2.87 s |
| orbitals-and-scenes | `molden_group_appearance` | 28.01 s | 2.06 s |
| orbitals-and-scenes | `molden_browsing` | 145.41 s | 10.15 s |
| orbitals-and-scenes | `molden_fractional_occupations` | 4.23 s | 0.52 s |
| orbitals-and-scenes | `arithmetic` | 23.64 s | 1.25 s |
| orbitals-and-scenes | `synchronized_trajectories` | 4.91 s | 1.03 s |
| commands-and-embed | `run_commands` | 136.80 s | 9.56 s |
| commands-and-embed | `run_embed_bridge` | 8.78 s | 1.72 s |
| edit-matrices | `edit_api_matrix` | 24.70 s | 3.02 s |
| edit-matrices | `edit_testing_matrix` | 28.69 s | 3.52 s |

## First scheduling measurement

[PR #130 run 47362180993](https://github.com/evangelistalab/vibemol/actions/runs/47362180993)
tested head `5edc6143` on attempt 1. The push was acknowledged at 10:11:47 ET
and the final required check finished at 10:33:39 ET, **21:52** later.
The planned peak was 19 jobs and the recorded peak was 19.
The browser gate passed 39/0/39 with an empty accepted set. Both
characterization workers and the repeat gate passed. Two unit harness
failures made the run fail acceptance. The completed job and suite timings
remain a measurement of this scheduling layout.

The final browser shard was `balanced-4`. It queued for 0:02 and ran for
20:47, including a 20:00 collection step. Its three suite subprocesses
were Look References (947.12 s), UX Review (206.35 s), and Build Bonds
(45.90 s). The aggregate gate queued for 0:04 and ran for 0:20.
Smoke’s collection step was **11:36**.

Queue is job creation to job start. Run is job start to completion. Times
are minutes and seconds. The push-to-finish column includes dependencies.

| Job | Queue | Run | Push to finish | Result |
| --- | ---: | ---: | ---: | --- |
| checks-and-unit | 0:03 | 1:27 | 1:54 | failure |
| Characterization (2) | 0:03 | 14:43 | 15:10 | success |
| psi4-compat / Published Psi4 compatibility | 0:03 | 0:50 | 1:17 | success |
| Characterization (1) | 0:03 | 9:41 | 10:08 | success |
| WebKit Properties interactions | 0:03 | 1:56 | 2:23 | success |
| Shared assertion contract | 0:03 | 1:09 | 1:36 | success |
| Python notebook widget | 0:08 | 3:28 | 4:00 | success |
| forte2-compat / Published Forte2 compatibility | 0:03 | 0:53 | 1:20 | success |
| Resolve browser shard plan | 0:03 | 0:11 | 0:38 | success |
| Browser suites (balanced-4) | 0:02 | 20:47 | 21:28 | success |
| Browser suites (smoke) | 0:03 | 12:47 | 13:29 | success |
| Browser suites (balanced-1) | 0:02 | 9:46 | 10:27 | success |
| Browser suites (balanced-2) | 0:03 | 16:36 | 17:18 | success |
| Browser suites (balanced-10) | 0:02 | 9:04 | 9:45 | success |
| Browser suites (balanced-7) | 0:03 | 12:04 | 12:46 | success |
| Browser suites (balanced-9) | 0:02 | 13:50 | 14:31 | success |
| Browser suites (balanced-5) | 0:03 | 15:19 | 16:01 | success |
| Browser suites (balanced-6) | 0:03 | 9:57 | 10:39 | success |
| Browser suites (balanced-8) | 0:03 | 14:58 | 15:40 | success |
| Browser suites (balanced-3) | 0:03 | 16:25 | 17:07 | success |
| Exact characterization repeat and goldens | 0:03 | 0:33 | 15:46 | success |
| Aggregate browser gate (39/0/39) | 0:04 | 0:20 | 21:52 | success |

The standalone probe step took **0:08** within its
1:09 job after 0:03 in the queue.
The four Premerge measurements below come from the successful worker
artifacts. The queue and run columns refer to each containing shard.

| Premerge part | Shard | Shard queue | Shard run | Part subprocess |
| --- | --- | ---: | ---: | ---: |
| structure-and-imports | balanced-6 | 0:03 | 9:57 | 151.64 s |
| orbitals-and-scenes | balanced-5 | 0:03 | 15:19 | 594.83 s |
| commands-and-embed | balanced-7 | 0:03 | 12:04 | 185.49 s |
| edit-matrices | balanced-9 | 0:02 | 13:50 | 56.34 s |

## Accepted candidate and timing target

All three runs on `0979cfac` passed the full conjunction on attempt 1
against tree `ce25d748198889582b1d60ed8ea2b99641e8bbd5`.

| Run | Trigger to last required check | Smoke collection |
| --- | ---: | ---: |
| [Acceptance 47370414128](https://github.com/evangelistalab/vibemol/actions/runs/47370414128) | 30:09 | 11:44 |
| [Timing 1 47376066403](https://github.com/evangelistalab/vibemol/actions/runs/47376066403) | 29:32 | 11:27 |
| [Timing 2 47381590503](https://github.com/evangelistalab/vibemol/actions/runs/47381590503) | 19:53 | 12:40 |
| Median | 29:32 | 11:44 |

The end-to-end median improved by **3:51** from 33:23. The **15-minute
target remains open**. The Smoke median met its 12:00 target. Francesco
approved merging #130 with the tested tree while the timing target
remains open.

The acceptance run's critical shard was
[Browser suites (balanced-3)](https://github.com/evangelistalab/vibemol/actions/runs/47370414128/job/145171715251).
It queued for 0:03 and ran for 25:18, with a 24:23 collection step.
Calculations took 1,136.61 s and Floating Panels took 325.59 s.
Calculations ran its five browser sections and the Forte2 export matrix
with 68 cases. The artifact records the suite duration as one subtotal.
The aggregate gate then queued for 3:36.

Timing 1's `balanced-4` was queued from 11:28:42 to 11:38:47 ET. The
[Forte2 conda-nightly run 47373568748](https://github.com/evangelistalab/forte2/actions/runs/47373568748)
overlapped the entire interval, with 13 jobs active for at least part
of it. The two workflows reached a combined peak of 20 running jobs
during the queue window. The overlap was verified from Actions job
timestamps across 67 visible organization repositories.
