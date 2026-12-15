import { createStore } from 'zustand/vanilla';

export type Option = { id: string; label: string };
export type Outfit = Record<string, string | string[]>;
export type Catalog = {
  slots: Record<string, Option[]>;
  presets: Record<string, Outfit>;
  collections: Record<string, Outfit>;
};
export type Detail = {
  enabled: boolean;
  color?: string;
  x?: number;
  y?: number;
  z?: number;
  rx?: number;
  ry?: number;
  rz?: number;
  scale?: number;
};
export const faceControls = ['faceShape','cheeks','jaw','chin','nose','eyeSpacing','irisSize','brows','lipShape'] as const;
export type FaceControl = typeof faceControls[number];
export interface Appearance {
  parts: Record<string, string>;
  accessories: Record<string, Detail>;
  hair: { color?: string; highlight?: string; length: number; bangs: number; shine: number; physics: number; volume?: number };
  face: {
    irisLeft?: string;
    irisRight?: string;
    eyeSize: number;
    eyeShape: number;
    lashes: number;
    eyeliner?: string;
    lips?: string;
    skin?: string;
    freckles: boolean;
    beautyMark: boolean;
    makeup: number;
    blush?: number;
    eyebrowColor?: string;
    eyeshadow?: string;
  } & Partial<Record<FaceControl, number>>;
  wardrobe?: Record<string, { color?: string; roughness?: number; metallic?: number }>;
}
export const emotions = [
  'auto',
  'neutral',
  'happiness',
  'sadness',
  'excitement',
  'embarrassment',
  'curiosity',
  'confusion',
  'anger',
  'affection',
  'boredom',
  'surprise',
  'sleepiness',
  'amusement','gratitude','pride','hope','relief','calm','awe','shyness',
  'grief','disappointment','regret','guilt','worry','fear','annoyance','disgust','envy',
];
export const stages = {
  view: ['full', 'upper', 'portrait', 'hair', 'accessories'],
  emotion: emotions,
  motion: ['idle', 'walk', 'sit', 'dance', 'bow'],
  lighting: ['studio', 'moonlight', 'warm', 'neutral', 'sunset', 'neon', 'overcast', 'candlelight'],
  quality: ['low','medium','high','ultra'],
};
export type Stage = Record<keyof typeof stages, string> & { background: string; eyeContact: boolean; autoRotate: boolean; resolution: number };
export interface Look {
  preset: string;
  appearance: Appearance;
  stage: Stage;
}
export const defaultStage: Stage = {
  view: 'full',
  emotion: 'auto',
  motion: 'idle',
  lighting: 'studio',
  background: '#24222b',
  eyeContact: true,
  quality: 'low', autoRotate: false, resolution: 1,
};
export const title = (value: string) =>
  value.replace(/[-_]/g, ' ').replace(/(^|\s)\S/g, (c) => c.toUpperCase());
export const hairPalette: [string, string][] = [
  ['Silver white', '#e0dce3'],
  ['Wine red', '#74233b'],
  ['Burgundy', '#55223c'],
  ['Jet black', '#212128'],
  ['Dark brown', '#46352f'],
  ['Pastel pink', '#e4a9be'],
  ['Dark cherry','#3e182b'],
  ['Ash grey','#8b8897'],
  ['Lavender','#b3a0d4'],
];
export const STORAGE_KEY = 'riruru.studio.v1';
export const LIBRARY_KEY = 'riruru.studio.library.v1';
export function applyOutfit(appearance: Appearance, outfit: Outfit): Appearance {
  const parts = { ...appearance.parts };
  let accessories = { ...appearance.accessories };
  for (const [slot, value] of Object.entries(outfit)) {
    if (slot === 'accessory' && Array.isArray(value)) {
      accessories = Object.fromEntries(value.map((id) => [id, { ...accessories[id], enabled: true }]));
    } else if (typeof value === 'string') parts[slot] = value;
  }
  return { ...appearance, parts, accessories };
}
export function presetLook(catalog: Catalog, preset = 'crimson-noir'): Look {
  if (!Object.hasOwn(catalog.presets, preset)) throw Error('Unknown character preset.');
  const parts = Object.fromEntries(
    Object.entries(catalog.slots)
      .filter(([slot]) => slot !== 'accessory')
      .map(([key, options]) => [key, options.find((o) => o.id === 'none')?.id ?? options[0]?.id]),
  );
  const base: Appearance = {
    parts,
    accessories: {},
    hair: { length: 1, bangs: 1, shine: 0.35, physics: 1 },
    face: { eyeSize: 1, eyeShape: 1, lashes: 1, freckles: false, beautyMark: false, makeup: .18, blush:.22 },
  };
  if (preset === 'crimson-noir') {
    base.hair.color = '#852940';
    Object.assign(base.face, { irisLeft: '#9270c4', irisRight: '#9270c4', eyeliner: '#332532', lips:'#da9aa9' });
  }
  if (preset === 'gothic-automata') Object.assign(base.face, {irisLeft:'#9bbeda',irisRight:'#9bbeda'});
  if (preset === 'midnight-elegance') {
    base.hair.color='#1c1926';
    Object.assign(base.face,{irisLeft:'#9a3b55',irisRight:'#9a3b55',makeup:.28,lips:'#c47c94'});
  }
  if (preset === 'soft-cherry') {
    base.hair.color='#713144';
    Object.assign(base.face,{irisLeft:'#9e795a',irisRight:'#9e795a',blush:.35,lips:'#e5a7ad'});
    base.wardrobe={top:{color:'#efe1ce',roughness:.96}};
  }
  if (preset === 'cyber-noir') {
    base.hair.color='#50253b';
    Object.assign(base.face,{irisLeft:'#a88ae3',irisRight:'#a88ae3',eyeliner:'#271a30'});
  }
  return { preset, appearance: applyOutfit(base, catalog.presets[preset]), stage: { ...defaultStage } };
}
const record = (x: unknown): x is Record<string, unknown> =>
  !!x && typeof x === 'object' && !Array.isArray(x);
const color = (x: unknown): x is string => typeof x === 'string' && /^#[0-9a-f]{6}$/i.test(x);
export const limits = {
  length: [0.72, 1.3],
  bangs: [0.75, 1.2],
  shine: [0, 1],
  physics: [0, 1],
  volume: [.9,1.12],
  blush: [0,1],
  faceShape: [-1,1], cheeks: [-1,1], jaw: [-1,1], chin: [-1,1], nose: [-1,1],
  eyeSpacing: [-1,1], irisSize: [-1,1], brows: [-1,1], lipShape: [-1,1],
  roughness: [.05,1], metallic: [0,1],
  eyeSize: [0.9, 1.1],
  eyeShape: [0.85, 1.15],
  lashes: [0.85, 1.15],
  makeup: [0, 1],
  x: [-0.2, 0.2],
  y: [-0.2, 0.2],
  z: [-0.2, 0.2],
  rx: [-180, 180],
  ry: [-180, 180],
  rz: [-180, 180],
  scale: [0.5, 2],
};
function readSettings(
  target: object,
  raw: Record<string, unknown>,
  numbers: (keyof typeof limits)[],
  colors: string[],
  flags: string[],
) {
  for (const key of numbers) {
    const v = raw[key],
      [min, max] = limits[key];
    if (v !== undefined) {
      if (typeof v !== 'number' || !Number.isFinite(v) || v < min || v > max)
        throw Error('Invalid ' + key + ' in preset.');
      Object.assign(target, { [key]: v });
    }
  }
  for (const key of colors)
    if (raw[key] !== undefined) {
      if (!color(raw[key])) throw Error('Invalid ' + key + ' color in preset.');
      Object.assign(target, { [key]: raw[key] });
    }
  for (const key of flags)
    if (raw[key] !== undefined) {
      if (typeof raw[key] !== 'boolean') throw Error('Invalid ' + key + ' setting in preset.');
      Object.assign(target, { [key]: raw[key] });
    }
}
export function parseLook(raw: unknown, catalog: Catalog): Look {
  if (!record(raw) || typeof raw.preset !== 'string' || !record(raw.appearance))
    throw Error('Choose a Riruru studio preset JSON file.');
  const result = presetLook(catalog, raw.preset),
    a = raw.appearance;
  // Missing tint fields deliberately mean the original material, even for a built-in tinted preset.
  delete result.appearance.hair.color;
  delete result.appearance.face.irisLeft;
  delete result.appearance.face.irisRight;
  delete result.appearance.face.eyeliner;
  delete result.appearance.face.lips;
  delete result.appearance.wardrobe;
  if (!record(a.parts) || !record(a.accessories) || !record(a.hair) || !record(a.face))
    throw Error('Incomplete character preset.');
  for (const [slot, id] of Object.entries(a.parts)) {
    if (
      slot === 'accessory' ||
      !Object.hasOwn(catalog.slots, slot) ||
      !catalog.slots[slot].some((o) => o.id === id)
    )
      throw Error('Missing item in ' + slot + ': ' + String(id) + '. Import its mesh first.');
    result.appearance.parts[slot] = id as string;
  }
  result.appearance.accessories = {};
  for (const [id, settings] of Object.entries(a.accessories)) {
    if (!catalog.slots.accessory?.some((o) => o.id === id) || !record(settings))
      throw Error('Missing accessory: ' + id + '. Import its mesh first.');
    const next: Detail = { enabled: false };
    readSettings(next, settings, ['x', 'y', 'z', 'rx', 'ry', 'rz', 'scale'], ['color'], ['enabled']);
    result.appearance.accessories[id] = next;
  }
  readSettings(
    result.appearance.hair,
    a.hair,
    ['length', 'bangs', 'shine', 'physics', 'volume'],
    ['color', 'highlight'],
    [],
  );
  readSettings(
    result.appearance.face,
    a.face,
    ['eyeSize', 'eyeShape', 'lashes', 'makeup','blush',...faceControls],
    ['irisLeft', 'irisRight', 'skin', 'eyeliner', 'lips','eyebrowColor','eyeshadow'],
    ['freckles', 'beautyMark'],
  );
  if (a.wardrobe !== undefined) {
    if (!record(a.wardrobe)) throw Error('Invalid wardrobe material settings.');
    result.appearance.wardrobe={};
    for (const [slot,settings] of Object.entries(a.wardrobe)) {
      if (!Object.hasOwn(catalog.slots,slot)||slot==='accessory'||!record(settings)) throw Error('Invalid clothing material slot.');
      const detail={};readSettings(detail,settings,['roughness','metallic'],['color'],[]);
      result.appearance.wardrobe[slot]=detail;
    }
  }
  if (record(raw.stage)) {
    for (const [k, options] of Object.entries(stages))
      if (options.includes(raw.stage[k] as string))
        result.stage[k as keyof typeof stages] = raw.stage[k] as string;
    if (color(raw.stage.background)) result.stage.background = raw.stage.background;
    if (typeof raw.stage.eyeContact === 'boolean') result.stage.eyeContact = raw.stage.eyeContact;
    if (typeof raw.stage.autoRotate === 'boolean') result.stage.autoRotate = raw.stage.autoRotate;
    if (typeof raw.stage.resolution === 'number' && raw.stage.resolution>=.5 && raw.stage.resolution<=1.5) result.stage.resolution=raw.stage.resolution;
  }
  return result;
}
export const envelope = (look: Look) => ({ format: 'riruru-character', version: 1, look });
export function readPreset(text: string, catalog: Catalog) {
  const data = JSON.parse(text);
  if (data?.format !== 'riruru-character' || data?.version !== 1)
    throw Error('Unsupported character preset format.');
  return parseLook(data.look, catalog);
}
export function makeHistory(initial: Look) {
  const store = createStore<{ look: Look; past: Look[]; future: Look[] }>(() => ({
    look: initial,
    past: [],
    future: [],
  }));
  let editStart: Look | null = null;
  const finish = () => {
    const { look, past } = store.getState();
    if (editStart && look !== editStart)
      store.setState({ past: [...past.slice(-49), editStart], future: [] });
    editStart = null;
  };
  return {
    store,
    begin: () => {
      if (!editStart) editStart = store.getState().look;
    },
    finish,
    update(look: Look) {
      const current = store.getState();
      if (JSON.stringify(look) === JSON.stringify(current.look)) return;
      store.setState(
        editStart ? { look } : { look, past: [...current.past.slice(-49), current.look], future: [] },
      );
    },
    undo() {
      finish();
      const { look, past, future } = store.getState();
      if (past.length)
        store.setState({ look: past.at(-1)!, past: past.slice(0, -1), future: [look, ...future] });
    },
    redo() {
      finish();
      const { look, past, future } = store.getState();
      if (future.length) store.setState({ look: future[0], past: [...past, look], future: future.slice(1) });
    },
  };
}
