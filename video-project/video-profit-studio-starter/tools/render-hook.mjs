import {spawnSync} from 'node:child_process';
import {existsSync, linkSync, mkdirSync, mkdtempSync, rmSync} from 'node:fs';
import {createRequire} from 'node:module';
import path from 'node:path';

const [filename, ...options] = process.argv.slice(2);
if (!filename || !/^hook-v\d+\.mp4$/.test(path.basename(filename))) {
  console.error('Usage: npm run render -- output/hook-vN.mp4 [Remotion options]');
  process.exit(1);
}

const output = path.resolve(filename);
const compositionOption = options.find((value) => value.startsWith('--composition='));
const composition = compositionOption?.slice('--composition='.length) ?? 'DocumentaryHookComposition';
const renderOptions = options.filter((value) => value !== compositionOption);
if (existsSync(output)) {
  console.error(`This render already exists: ${output}. Choose the next revision number.`);
  process.exit(1);
}

const require = createRequire(import.meta.url);
const cli = path.join(path.dirname(require.resolve('@remotion/cli/package.json')), 'remotion-cli.js');
mkdirSync(path.dirname(output), {recursive: true});
const scratch = mkdtempSync(path.join(path.dirname(output), '.hook-render-'));
const temporary = path.join(scratch, 'hook.mp4');
try {
  const result = spawnSync(process.execPath, [cli, 'render', 'src/index.jsx', composition, temporary, ...renderOptions], {stdio: 'inherit'});
  if (result.error) throw result.error;
  if (result.status !== 0) throw new Error(`Remotion render failed (${result.signal ?? result.status}).`);
  linkSync(temporary, output);
  console.log(`Saved ${output}`);
} catch (error) {
  console.error(error.message);
  process.exitCode = 1;
} finally {
  rmSync(scratch, {recursive: true, force: true});
}
