import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { Group, Mesh, BoxGeometry, MeshBasicMaterial, Scene } from 'three';
import { createWorld, validateRoom } from '../../world.js';

const roomBytes = readFileSync(new URL('../assets/ginkgo-barrette.glb', import.meta.url));
const vrmBytes = readFileSync(new URL('../../models/riruru-studio.vrm', import.meta.url));
const bytes = source => source.buffer.slice(source.byteOffset, source.byteOffset + source.byteLength);
const file = (name = 'room.glb') => ({ name, size: roomBytes.length, arrayBuffer: async () => bytes(roomBytes) });

test('static room import validates GLB geometry and rejects character VRM', () => {
  assert.deepEqual(validateRoom(bytes(roomBytes)), { nodes: 1, meshes: 1, vertices: 2043 });
  assert.throws(() => validateRoom(bytes(vrmBytes)), /static room GLB/);
});

test('loading another room replaces and disposes the previous scene, while clear preserves avatar', async () => {
  const scene = new Scene(), avatar = new Group();
  scene.add(avatar);
  let disposed = 0;
  const world = createWorld(scene, async () => {
    const root = new Group(), geometry = new BoxGeometry(), material = new MeshBasicMaterial();
    geometry.dispose = () => disposed++;
    material.dispose = () => disposed++;
    root.add(new Mesh(geometry, material));
    return { scene: root };
  });
  await world.importRoom(file('first.glb'));
  assert.equal(world.snapshot().name, 'first.glb');
  assert.equal(scene.children.length, 2);
  await assert.rejects(world.importRoom({ name: 'broken.glb', size: 4, arrayBuffer: async () => new ArrayBuffer(4) }),
    /Expected a binary glTF 2 file/);
  assert.equal(world.snapshot().name, 'first.glb');
  assert.equal(scene.children.length, 2);
  await world.importRoom(file('second.glb'));
  assert.equal(world.snapshot().name, 'second.glb');
  assert.equal(disposed, 2);
  world.clear();
  assert.equal(world.snapshot(), null);
  assert.deepEqual(scene.children, [avatar]);
  assert.equal(disposed, 4);
});

test('clear cancels a pending room parse without adding it', async () => {
  const scene = new Scene();
  let finish;
  const world = createWorld(scene, () => new Promise(resolve => { finish = resolve; }));
  const pending = world.importRoom(file());
  for (let n = 0; !finish && n < 20; n++) await new Promise(resolve => setTimeout(resolve, 1));
  assert.equal(typeof finish, 'function');
  world.clear();
  finish({ scene: new Group() });
  await assert.rejects(pending, /cancelled/);
  assert.equal(scene.children.length, 0);
});
