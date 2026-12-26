import { unpack, validateAvatar } from './studio/export-model.js';

const MAX_BYTES = 32 * 1024 * 1024;
const MAX_NODES = 2000;
const MAX_VERTICES = 500000;

const localRoomStore = {
  async request(mode, method, value) {
    if (typeof indexedDB === 'undefined') throw Error('Local room storage is unavailable in this browser.');
    const db = await new Promise((resolve, reject) => {
      const open = indexedDB.open('riruru-saved-room-v1', 1);
      open.onupgradeneeded = () => open.result.createObjectStore('room');
      open.onsuccess = () => resolve(open.result);
      open.onerror = () => reject(open.error || Error('Could not open local room storage.'));
    });
    try {
      return await new Promise((resolve, reject) => {
        const tx = db.transaction('room', mode), table = tx.objectStore('room');
        const request = method === 'put' ? table.put(value, 'saved') : table[method]('saved');
        tx.oncomplete = () => resolve(request.result);
        tx.onabort = tx.onerror = () => reject(tx.error || Error('Could not update local room storage.'));
      });
    } finally { db.close(); }
  },
  save(file) { return this.request('readwrite', 'put', file); },
  load() { return this.request('readonly', 'get'); },
  erase() { return this.request('readwrite', 'delete'); },
};

export function validateRoom(bytes) {
  if (!(bytes instanceof ArrayBuffer) || !bytes.byteLength || bytes.byteLength > MAX_BYTES)
    throw Error('Choose a self-contained room GLB under 32 MB.');
  const source = unpack(bytes);
  validateAvatar(source, 'glb');
  const { json } = source;
  if (!json.meshes?.length || !json.nodes?.length || json.nodes.length > MAX_NODES)
    throw Error('Choose a room with supported static geometry.');
  if (json.skins?.length || json.animations?.length || json.extensions?.VRMC_vrm || json.extensions?.VRM)
    throw Error('Choose a static room GLB without a character rig or animation.');
  const vertices = json.meshes.flatMap(mesh => mesh.primitives).reduce(
    (count, primitive) => count + json.accessors[primitive.attributes.POSITION].count, 0);
  if (vertices > MAX_VERTICES) throw Error('Room geometry exceeds the 500,000 vertex limit.');
  return { nodes: json.nodes.length, meshes: json.meshes.length, vertices };
}

function disposeRoom(root) {
  const resources = new Set();
  root.traverse(node => {
    if (node.geometry) resources.add(node.geometry);
    for (const material of [node.material].flat().filter(Boolean)) {
      resources.add(material);
      for (const value of Object.values(material)) if (value?.isTexture) resources.add(value);
    }
  });
  for (const resource of resources) resource.dispose?.();
}

export function createWorld(scene, parse, store = localRoomStore) {
  let active = null;
  let activeFile = null;
  let revision = 0;
  let details = null;
  async function importRoom(file) {
      if (!file || file.size > MAX_BYTES) throw Error('Choose a room GLB under 32 MB.');
      const token = ++revision;
      const bytes = await file.arrayBuffer();
      if (token !== revision) throw Error('Room import was cancelled.');
      const inventory = validateRoom(bytes);
      const imported = await parse(bytes);
      if (!imported?.scene) throw Error('The room has no scene.');
      if (token !== revision) {
        disposeRoom(imported.scene);
        throw Error('Room import was cancelled.');
      }
      const previous = active;
      scene.add(imported.scene);
      active = imported.scene;
      activeFile = file;
      details = { name: String(file.name || 'Imported room').slice(0, 120), ...inventory };
      if (previous) { scene.remove(previous); disposeRoom(previous); }
      return { ...details };
  }
  return {
    importRoom,
    async saveRoom() {
      if (!activeFile) throw Error('Import a room before saving it.');
      await store.save(activeFile);
      return { ...details };
    },
    async restoreRoom() {
      const token = ++revision;
      const file = await store.load();
      if (token !== revision) throw Error('Room restore was cancelled.');
      if (!file) throw Error('No room is saved in this browser.');
      return importRoom(file);
    },
    forgetRoom() { return store.erase(); },
    clear() {
      revision++;
      if (active) { scene.remove(active); disposeRoom(active); }
      active = null;
      activeFile = null;
      details = null;
    },
    snapshot: () => details ? { ...details } : null,
  };
}
