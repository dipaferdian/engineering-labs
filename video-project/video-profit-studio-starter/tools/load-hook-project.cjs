const {spawnSync} = require('node:child_process');
const {existsSync, readFileSync} = require('node:fs');
const path = require('node:path');

const root = path.resolve(__dirname, '..');

module.exports = function loadHookProject() {
  this.cacheable(false);
  const dataDir = path.dirname(this.resourcePath);
  const documentary = path.dirname(dataDir) === path.join(root, 'projects');
  const names = ['script', 'timing', 'storyboard', 'overlays', 'people', 'clips'];
  if (documentary) names.push('assets', 'project');
  const watch = (file) => {
    if (existsSync(file)) this.addDependency(file);
    else this.addMissingDependency(file);
    return file;
  };
  const inputPaths = names.map((name) => {
    if (name !== 'assets' && name !== 'project') watch(path.join(root, 'schemas', `${name}.schema.json`));
    return watch(path.join(dataDir, `${name}.json`));
  });
  const validator = watch(path.join(root, 'tools', 'validate.py'));
  watch(path.join(root, 'tools', 'validate_people_clips.py'));
  watch(path.join(root, 'tools', 'narration.py'));
  watch(path.join(root, 'reports', 'narration-verification.json'));
  const venvPython = path.join(root, '.venv', ...(process.platform === 'win32'
    ? ['Scripts', 'python.exe']
    : ['bin', 'python']));
  const python = process.env.HOOK_PYTHON || (existsSync(venvPython) ? venvPython : 'python3');
  const publicDir = path.join(root, 'public');

  let project;
  try {

    // Watch referenced media even if validation reports it missing. Watch the
    // authoritative JSON directly so Studio recovers when malformed data is fixed.
    const data = Object.fromEntries(inputPaths.map((file, index) => {
      try {
        return [names[index], JSON.parse(readFileSync(file, 'utf8'))];
      } catch {
        return [names[index], null];
      }
    }));
    const assets = [
      ...(Array.isArray(data.storyboard?.shots) ? data.storyboard.shots.map((shot) => shot?.assetPath) : []),
      ...(Array.isArray(data.clips?.clips) ? data.clips.clips.map((clip) => clip?.mediaPath) : []),
      data.timing?.audioFile,
      data.project?.mixPath,
    ];
    for (const file of assets) {
      if (typeof file !== 'string' || !file) continue;
      const candidate = path.resolve(publicDir, file);
      if (candidate.startsWith(publicDir + path.sep)) watch(candidate);
    }

    const result = spawnSync(python, [validator, '--root', root, '--data-dir', dataDir, '--studio-json'], {encoding: 'utf8'});
    if (result.error) throw new Error(`Could not run the project validator with ${python}. ${result.error.message}`);
    if (result.status > 1 || !result.stdout?.trim()) {
      throw new Error(result.stderr?.trim() || `Validator exited with status ${result.status}`);
    }
    const {errors, media} = JSON.parse(result.stdout);
    if (result.status !== 0 || errors.length) throw new Error(errors.join('\n') || 'Project validation failed.');
    project = {data: {...data, media}, error: null};
  } catch (error) {
    project = {data: null, error: error.message};
  }
  return `export default ${JSON.stringify(project)};`;
};
