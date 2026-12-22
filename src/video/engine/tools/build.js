// Bundles the browser libraries into a site folder: node tools/build.js [site folder]
const esbuild = require('esbuild'), path = require('path');
const root = path.join(__dirname, '..'), out = path.resolve(process.argv[2] || path.join(root, 'site'));
const libs = {
  three: `export * from 'three';
    export { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
    export { clone as cloneSkinned } from 'three/addons/utils/SkeletonUtils.js';
    export { mergeGeometries, mergeVertices } from 'three/addons/utils/BufferGeometryUtils.js';
    export { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';`,
  rapier: `export * from '@dimforge/rapier3d-compat';`,
  mediabunny: `export * from 'mediabunny';`
};
Promise.all(Object.entries(libs).map(([name, contents]) => esbuild.build({
  stdin: { contents, resolveDir: root }, bundle: true, minify: true, format: 'esm', platform: 'browser', legalComments: 'eof', logLevel: 'error', outfile: path.join(out, name + '.js')
}))).then(() => console.log(`built ${Object.keys(libs).join(', ')} -> ${out}`), () => process.exit(1));
