import { execFileSync } from 'node:child_process';
import { test } from 'node:test';

test('committed command coverage census matches the current app', () => {
  execFileSync(process.execPath, ['tools/census/command_census.cjs', '--check'], {
    cwd: new URL('../../', import.meta.url),
    stdio: 'inherit',
  });
});
