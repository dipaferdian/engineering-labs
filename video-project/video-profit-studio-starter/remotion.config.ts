import {Config} from '@remotion/cli/config';
import path from 'node:path';

Config.setOverwriteOutput(false);
Config.overrideWebpackConfig((configuration) => ({
  ...configuration,
  module: {
    ...configuration.module,
    rules: [
      ...(configuration.module?.rules ?? []),
      {
        test: /storyboard\.json$/,
        resourceQuery: /hook-project/,
        type: 'javascript/auto',
        use: path.resolve('tools/load-hook-project.cjs'),
      },
    ],
  },
}));
