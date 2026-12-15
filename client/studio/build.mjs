import { build } from 'esbuild';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import postcss from 'postcss';
import tailwind from 'tailwindcss';

process.chdir(fileURLToPath(new URL('.', import.meta.url)));
await mkdir('dist', { recursive: true });
const common = {
  bundle: true,
  format: 'esm',
  target: 'es2022',
  minify: true,
  legalComments: 'eof',
  define: { 'process.env.NODE_ENV': '"production"' },
  logLevel: 'warning',
};
// Only the exact bare Three import is shared. Examples may bundle their own utility modules.
const sharedThree = {
  name: 'shared-three',
  setup(build) {
    build.onResolve({ filter: /^three$/ }, (args) => ({ path: args.path, external: true }));
  },
};
const vendors = {
  'three.module': ['three', '*'],
  loaders: ['three/addons/loaders/GLTFLoader.js', '{ GLTFLoader }'],
  controls: ['three/addons/controls/OrbitControls.js', '{ OrbitControls }'],
  vrm: ['@pixiv/three-vrm', '{ VRMLoaderPlugin, VRMUtils, VRMExpression, VRMExpressionMorphTargetBind }'],
};
await Promise.all(
  Object.entries(vendors).map(([name, [pkg, exports]]) =>
    build({
      ...common,
      plugins: name === 'three.module' ? [] : [sharedThree],
      stdin: { contents: 'export ' + exports + ' from ' + JSON.stringify(pkg), resolveDir: process.cwd() },
      outfile: 'dist/' + name + '.js',
    }),
  ),
);
await build({
  ...common,
  plugins: [sharedThree],
  entryPoints: ['src/studio.tsx'],
  outfile: 'dist/studio.js',
});
const css = await readFile('src/studio.css', 'utf8');
const result = await postcss([
  tailwind({ content: ['./src/**/*.tsx'], corePlugins: { preflight: false } }),
]).process(css, { from: 'src/studio.css', to: 'dist/studio.css' });
await writeFile('dist/studio.css', result.css);
