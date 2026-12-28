#!/usr/bin/env python3
"""Find the pull request run that already tested the tree of this merge.

A merge often has exactly the files that its pull request tested. The push to
main then needs no second full run. Any doubt or error means that it does.
"""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]


def output(*command):
    return subprocess.check_output(command, cwd=ROOT, text=True, timeout=120).strip()


def merged_head(parents):
    """Return the pull request's side of a two-parent merge, or None."""
    return parents[1] if len(parents) == 2 else None


def accepted_runs(runs, head, repository):
    """Keep the runs of this repository's pull requests that passed on attempt 1."""
    return [run['id'] for run in runs
            if run['event'] == 'pull_request' and run['head_sha'] == head
            and run['head_repository']['full_name'] == repository
            and run['conclusion'] == 'success' and run['run_attempt'] == 1]


def tested_tree(result, run, repository):
    """Return the tree that the run's browser gate recorded, or None."""
    identity = result['artifactIdentity']
    assert identity['ciRunUrl'] == f'https://github.com/{repository}/actions/runs/{run}', identity
    assert identity['ciRunAttempt'] == '1', identity
    return identity['tree'] if result['matchesAcceptedBaseline'] is True else None


def download_result(run, repository):
    with tempfile.TemporaryDirectory() as folder:
        output('gh', 'run', 'download', str(run), '--repo', repository, '--name', 'browser-results', '--dir', folder)
        return json.loads((Path(folder) / 'browser-results.json').read_text())


def find_tested_run(repository):
    """Return (run or None, explanation) for the commit that is checked out."""
    head = merged_head(output('git', 'rev-list', '--parents', '--max-count=1', 'HEAD').split()[1:])
    if head is None:
        return None, 'This commit is not a merge.'
    tree = output('git', 'rev-parse', 'HEAD^{tree}')
    listing = json.loads(output('gh', 'api', '--method', 'GET', f'repos/{repository}/actions/workflows/ci.yml/runs',
                                '-f', 'event=pull_request', '-f', f'head_sha={head}'))
    for run in accepted_runs(listing['workflow_runs'], head, repository):
        if tested_tree(download_result(run, repository), run, repository) == tree:
            return run, f'Run {run} tested this exact tree, {tree}.'
    return None, f'No pull request run that passed on attempt 1 tested tree {tree}.'


def main():
    repository = os.environ['GITHUB_REPOSITORY']
    try:
        run, reason = find_tested_run(repository)
    except (AssertionError, KeyError, OSError, TypeError, ValueError, subprocess.SubprocessError) as error:
        run, reason = None, f'The search failed: {error!r}'
    lines = [reason, f'The tests are not repeated: https://github.com/{repository}/actions/runs/{run}' if run
             else 'The full tests run.']
    print('\n'.join(lines))
    with open(os.environ['GITHUB_STEP_SUMMARY'], 'a') as summary:
        summary.write('\n\n'.join(lines) + '\n')
    with open(os.environ['GITHUB_OUTPUT'], 'a') as outputs:
        outputs.write(f'tested={"true" if run else "false"}\n')
    return 0


if __name__ == '__main__':
    sys.exit(main())
