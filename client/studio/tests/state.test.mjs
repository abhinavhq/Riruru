import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import { build } from 'esbuild';

const result = await build({
  entryPoints: [fileURLToPath(new URL('../src/state.ts', import.meta.url))],
  bundle: true,
  write: false,
  platform: 'node',
  format: 'esm',
});
const { envelope, presetLook, readPreset, makeHistory, applyOutfit } = await import(
  'data:text/javascript;base64,' + Buffer.from(result.outputFiles[0].text).toString('base64')
);
const catalog = JSON.parse(await readFile(new URL('../assets/catalog.json', import.meta.url), 'utf8'));
const serialize = (look) => JSON.stringify(envelope(look));

test('every built-in preset and wardrobe collection resolves against the shipped catalog', () => {
  for (const id of Object.keys(catalog.presets)) {
    const look = presetLook(catalog, id);
    assert.deepEqual(readPreset(serialize(look), catalog), look);
    for (const collection of Object.values(catalog.collections)) {
      const dressed = { ...look, appearance: applyOutfit(look.appearance, collection) };
      assert.deepEqual(readPreset(serialize(dressed), catalog), dressed);
    }
  }
});
test('an imported preset reports its missing wearable and rejects invalid numeric settings', () => {
  const look = presetLook(catalog);
  look.appearance.parts.hair = 'custom-absent';
  assert.throws(() => readPreset(serialize(look), catalog), /Import its mesh first/);
  look.appearance.parts.hair = 'bob';
  look.appearance.hair.length = 999;
  assert.throws(() => readPreset(serialize(look), catalog), /length/);
});
test('resetting a material to its authored texture survives JSON reload', () => {
  const look = presetLook(catalog, 'crimson-noir');
  delete look.appearance.hair.color;
  delete look.appearance.face.eyeliner;
  assert.deepEqual(readPreset(serialize(look), catalog), look);
});
test('facial identity, fabric finish and camera quality survive preset serialization',()=>{
  const look=presetLook(catalog);
  assert.equal(look.preset,'crimson-noir');
  Object.assign(look.appearance.face,{jaw:.6,cheeks:-.4,irisSize:.3,blush:.4});
  look.appearance.wardrobe={jacket:{color:'#181923',roughness:.3,metallic:.1}};
  Object.assign(look.stage,{view:'hair',quality:'medium',resolution:.8,autoRotate:true,lighting:'sunset'});
  assert.deepEqual(readPreset(serialize(look),catalog),look);
  look.appearance.face.jaw=2;
  assert.throws(()=>readPreset(serialize(look),catalog),/jaw/);
});
test('a slider drag is one undo entry and branching after undo clears redo', () => {
  const a = presetLook(catalog),
    b = presetLook(catalog, 'gothic-automata'),
    store = makeHistory(a);
  const c = structuredClone(b);
  c.appearance.hair.length = 1.2;
  store.begin();
  store.update(b);
  store.update(c);
  store.finish();
  assert.equal(store.store.getState().past.length, 1);
  store.undo();
  assert.deepEqual(store.store.getState().look, a);
  store.redo();
  assert.deepEqual(store.store.getState().look, c);
  store.undo();
  store.update(b);
  assert.equal(store.store.getState().future.length, 0);
});
