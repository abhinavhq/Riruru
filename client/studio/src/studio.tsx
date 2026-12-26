import { useEffect, useLayoutEffect, useRef, useState, type FormEvent } from 'react';
import { createRoot } from 'react-dom/client';
import { useStore } from 'zustand';
import { Icon, IconButton, ColorField, Select, Slider, Section, Toggle, type IconName } from './controls';
import {
  applyOutfit,
  defaultStage,
  emotions,
  faceControls,
  envelope,
  hairPalette,
  LIBRARY_KEY,
  limits,
  makeHistory,
  parseLook,
  presetLook,
  readPreset,
  STORAGE_KEY,
  title,
  type Appearance,
  type Catalog,
  type Detail,
  type Look,
  type Stage,
} from './state';
export { mountScene } from './scene';

export interface Bridge {
  catalog: Catalog;
  apply(appearance: Appearance): void | Promise<unknown>;
  stage(stage: Stage): void;
  exportModel(format: 'vrm' | 'glb'): Promise<Blob>;
  importWearable(
    file: File,
    info: { slot: string; option: string; bone?: string },
  ): Promise<{ slot: string; option: string; label?: string }>;
  importEnvironment?(file: File): Promise<{ name: string; meshes: number }>;
  clearEnvironment?(): void;
  saveEnvironment?(): Promise<{ name: string; meshes: number }>;
  restoreEnvironment?(): Promise<{ name: string; meshes: number }>;
  forgetEnvironment?(): Promise<void>;
  onMount?(): void;
}
type History = ReturnType<typeof makeHistory>;
type TabId = 'hair' | 'face' | 'wardrobe' | 'accessories' | 'scene' | 'library';
const tabs: [TabId, string, IconName][] = [
  ['hair', 'Hair', 'hair'],
  ['face', 'Face', 'face'],
  ['wardrobe', 'Wardrobe', 'wardrobe'],
  ['accessories', 'Jewelry', 'accessories'],
  ['scene', 'Scene', 'scene'],
  ['library', 'Library', 'library'],
];
const bones = [
  'head',
  'neck',
  'chest',
  'spine',
  'hips',
  'leftHand',
  'rightHand',
  'leftLowerArm',
  'rightLowerArm',
  'leftFoot',
  'rightFoot',
];
const options = (ids: string[]) => ids.map((id) => ({ id, label: title(id) }));
function saveFile(blob: Blob, name: string) {
  const link = document.createElement('a'),
    url = URL.createObjectURL(blob);
  link.href = url;
  link.download = name;
  document.body.append(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 15000);
}
function readLibrary(): { name: string; preset: string }[] {
  const data: unknown = JSON.parse(localStorage.getItem(LIBRARY_KEY) ?? '[]');
  if (!Array.isArray(data)) throw Error('The local preset library is unreadable.');
  return data.filter((row) => row && typeof row.name === 'string' && typeof row.preset === 'string');
}
function message(e: unknown) {
  return e instanceof Error ? e.message : String(e);
}

export function mountStudio(element: HTMLElement, bridge: Bridge) {
  const catalog = bridge.catalog;
  let first = presetLook(catalog),
    initialError = '';
  try {
    const saved = localStorage.getItem(STORAGE_KEY);
    if (saved) first = readPreset(saved, catalog);
  } catch (e) {
    initialError = 'Could not restore your last look. ' + message(e);
  }
  const history = makeHistory(first),
    root = createRoot(element);
  let active = true,
    busy = false,
    latest: Appearance | null = null,
    lastApplied: Appearance | null = null;
  const notices = new EventTarget();
  const report = (text: string) => {
    initialError = text;
    notices.dispatchEvent(new Event('change'));
  };
  // Expensive file imports may overlap continuous sliders. Finish the active update, then apply the newest state.
  async function apply(appearance: Appearance) {
    latest = appearance;
    if (busy) return;
    busy = true;
    try {
      while (active && latest) {
        const desired = latest;
        latest = null;
        try {
          await bridge.apply(desired);
          lastApplied = desired;
        } catch (e) {
          report('Could not apply that change. ' + message(e));
          if (!latest && active && lastApplied) {
            const current = history.store.getState().look;
            history.store.setState({ look: { ...current, appearance: lastApplied } });
          }
        }
      }
    } finally {
      busy = false;
    }
  }
  let timer: ReturnType<typeof setTimeout> | undefined;
  function persist() {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(envelope(history.store.getState().look)));
    } catch (e) {
      report('Could not save on this device. ' + message(e));
    }
  }
  function flush() {
    if (timer !== undefined) {
      clearTimeout(timer);
      timer = undefined;
      persist();
    }
  }
  const stop = history.store.subscribe(({ look }, prev) => {
    if (look === prev.look) return;
    if (look.preset !== prev.look.preset) dispatchEvent(new CustomEvent('riruru:preset', {detail: look.preset}));
    if (JSON.stringify(look.appearance) !== JSON.stringify(prev.look.appearance)) void apply(look.appearance);
    if (JSON.stringify(look.stage) !== JSON.stringify(prev.look.stage)) bridge.stage(look.stage);
    clearTimeout(timer);
    timer = setTimeout(() => {
      timer = undefined;
      persist();
    }, 220);
  });
  bridge.stage(first.stage);
  void apply(first.appearance);
  addEventListener('pagehide', flush);
  root.render(<Studio {...{ bridge, catalog, history, notices, report }} getNotice={() => initialError} />);
  return {
    getAppearance: () => structuredClone(history.store.getState().look.appearance),
    getStage: () => ({ ...history.store.getState().look.stage }),
    setAppearance(appearance: Appearance) {
      const look = history.store.getState().look;
      history.update(parseLook({ ...look, appearance }, catalog));
    },
    setStage(stage: Partial<Stage>) {
      const look = history.store.getState().look;
      history.update(parseLook({ ...look, stage: { ...look.stage, ...stage } }, catalog));
    },
    getPreset: () => history.store.getState().look.preset,
    setPreset(id: string) {
      history.update(presetLook(catalog, id));
    },
    dispose() {
      active = false;
      flush();
      removeEventListener('pagehide', flush);
      stop();
      root.unmount();
    },
  };
}
function Studio({
  bridge,
  catalog,
  history,
  notices,
  getNotice,
  report,
}: {
  bridge: Bridge;
  catalog: Catalog;
  history: History;
  notices: EventTarget;
  getNotice: () => string;
  report: (s: string) => void;
}) {
  const { look, past, future } = useStore(history.store),
    { appearance: a, stage: s } = look;
  const [tab, setTab] = useState<TabId>('hair'),
    [open, setOpen] = useState(() => window.innerHeight > 615 || window.innerWidth > 760);
  const [companion, setCompanion] = useState(false),
    [notice, setNotice] = useState(getNotice),
    [working, setWorking] = useState('');
  const [status, setStatus] = useState('Starting'),
    [name, setName] = useState(''),
    [saved, setSaved] = useState<{ name: string; preset: string }[]>([]);
  const [savedId, setSavedId] = useState(''),
    [slot, setSlot] = useState('accessory'),
    [bone, setBone] = useState('head');
  const [editing, setEditing] = useState<string>('blindfold'),
    [exportMenu, setExportMenu] = useState(false);
  const [materialSlot,setMaterialSlot]=useState('jacket');
  const [roomName,setRoomName]=useState('No room imported');
  const importer = useRef<HTMLInputElement>(null),
    wearable = useRef<HTMLInputElement>(null),
    roomFile = useRef<HTMLInputElement>(null),
    body = useRef<HTMLDivElement>(null),
    exportPanel = useRef<HTMLDivElement>(null);
  const update = (appearance: Appearance) => history.update({ ...look, appearance });
  const setStage = (changes: Partial<Stage>) => history.update({ ...look, stage: { ...s, ...changes } });
  const hair = <K extends keyof Appearance['hair']>(key: K, value: Appearance['hair'][K]) =>
    update({ ...a, hair: { ...a.hair, [key]: value } });
  const face = <K extends keyof Appearance['face']>(key: K, value: Appearance['face'][K]) =>
    update({ ...a, face: { ...a.face, [key]: value } });
  const toggleAccessory = (id: string, details: Partial<Detail>) =>
    update({
      ...a,
      accessories: { ...a.accessories, [id]: { ...(a.accessories[id] ?? { enabled: false }), ...details } },
    });
  const group = { begin: history.begin, finish: history.finish };
  const refresh = () => {
    try {
      const rows = readLibrary();
      setSaved(rows);
      setSavedId((v) => (rows.some((x) => x.name === v) ? v : (rows[0]?.name ?? '')));
    } catch (e) {
      report(message(e));
    }
  };
  useLayoutEffect(() => {
    const doc = document.documentElement;
    doc.classList.add('studio-active');
    doc.classList.toggle('studio-inspecting', open);
    const notify = () => window.dispatchEvent(new Event('riruru:layout'));
    notify();
    return () => {
      doc.classList.remove('studio-inspecting', 'studio-active');
      notify();
    };
  }, [open]);
  useEffect(() => {
    bridge.onMount?.();
    const start = document.getElementById('start'),
      dock = document.getElementById('greeting-dock');
    if (start && dock) dock.appendChild(start);
    refresh();
    const read = () => setNotice(getNotice());
    notices.addEventListener('change', read);
    read();
    const node = document.getElementById('assistant-status'),
      m = new MutationObserver(() => setStatus(node?.textContent || 'Ready'));
    if (node) {
      m.observe(node, { childList: true, subtree: true, characterData: true });
      setStatus(node.textContent || 'Ready');
    }
    return () => {
      m.disconnect();
      notices.removeEventListener('change', read);
    };
  }, []);
  useEffect(() => {
    body.current?.scrollTo(0, 0);
  }, [tab]);
  useEffect(() => {
    const keys = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        setCompanion(false);
        setExportMenu(false);
        return;
      }
      if ((e.target as HTMLElement).closest('input,select,textarea,[contenteditable="true"]')) return;
      if ((e.ctrlKey || e.metaKey) && !e.altKey && ['z', 'y'].includes(e.key.toLowerCase())) {
        e.preventDefault();
        if (e.shiftKey || e.key.toLowerCase() === 'y') history.redo();
        else history.undo();
      }
    };
    const outside = (e: PointerEvent) => {
      if (exportPanel.current && !exportPanel.current.contains(e.target as Node)) setExportMenu(false);
    };
    window.addEventListener('keydown', keys);
    document.addEventListener('pointerdown', outside);
    return () => {
      window.removeEventListener('keydown', keys);
      document.removeEventListener('pointerdown', outside);
    };
  }, []);
  const run = async (label: string, action: () => Promise<void>) => {
    if (working) return;
    setWorking(label);
    try {
      await action();
    } catch (e) {
      report(message(e));
    } finally {
      setWorking('');
    }
  };
  const downloadPreset = () => {
    saveFile(
      new Blob([JSON.stringify(envelope(look), null, 2)], { type: 'application/json' }),
      'riruru-' + look.preset + '.json',
    );
    setExportMenu(false);
  };
  const exportModel = (format: 'glb' | 'vrm') => {
    setExportMenu(false);
    void run('Exporting ' + format.toUpperCase(), async () => {
      const file = await bridge.exportModel(format);
      saveFile(file, 'riruru-' + look.preset + '.' + format);
      report('Exported ' + format.toUpperCase() + '.');
    });
  };
  const loadFile = async (file: File | undefined) => {
    if (!file) return;
    await run('Loading preset', async () => {
      if (file.size > 1024 * 1024) throw Error('Preset JSON must be smaller than 1 MB.');
      history.update(readPreset(await file.text(), catalog));
      report('Loaded ' + file.name + '.');
    });
  };
  const addMesh = async (file: File | undefined) => {
    if (!file) return;
    await run('Importing wearable', async () => {
      const id =
        file.name
          .replace(/\.[^/.]+$/, '')
          .toLowerCase()
          .replace(/[^a-z\d-]+/g, '-')
          .slice(0, 48) || 'mesh';
      const item = await bridge.importWearable(file, {
        slot,
        option: 'custom-' + id + '-' + crypto.randomUUID().slice(0, 8),
        bone: slot === 'accessory' ? bone : undefined,
      });
      const entries = catalog.slots[item.slot];
      if (!entries) throw Error('Unsupported wardrobe slot.');
      if (!entries.some((v) => v.id === item.option))
        entries.push({ id: item.option, label: item.label || file.name });
      const current = history.store.getState().look,
        before = current.appearance;
      const appearance =
        item.slot === 'accessory'
          ? { ...before, accessories: { ...before.accessories, [item.option]: { enabled: true } } }
          : { ...before, parts: { ...before.parts, [item.slot]: item.option } };
      history.update({ ...current, appearance });
      report('Equipped ' + file.name + '.');
    });
  };
  const storeLocal = (e: FormEvent) => {
    e.preventDefault();
    const label = name.trim();
    if (!label) return;
    try {
      const rows = readLibrary();
      const duplicate = rows.some((x) => x.name === label);
      if (duplicate) throw Error('That preset name already exists. Choose a different name.');
      rows.push({ name: label, preset: JSON.stringify(envelope(look)) });
      localStorage.setItem(LIBRARY_KEY, JSON.stringify(rows));
      refresh();
      setSavedId(label);
      setName('');
      report('Saved ' + label + ' on this device.');
    } catch (err) {
      report(message(err));
    }
  };
  function part(key: string, label?: string) {
    return catalog.slots[key]?.length ? (
      <Select
        key={key}
        label={label || title(key)}
        value={a.parts[key] ?? 'none'}
        options={catalog.slots[key]}
        change={(id) => update({ ...a, parts: { ...a.parts, [key]: id } })}
      />
    ) : null;
  }
  const equipped = Object.entries(a.accessories)
    .filter(([, v]) => v.enabled)
    .map(([id]) => id);
  const editId = equipped.includes(editing) ? editing : equipped[0],
    detail = a.accessories[editId] ?? {};
  const sourceHair = '#e0dce3';
  return (
    <div className="st-shell">
      <header className="st-bar">
        <div className="st-brand">
          <span className="st-sigil">
            <Icon name="logo" size={23} />
          </span>
          <strong>Riruru</strong>
          <span className="st-brand-rule" />
          <span className="st-product">Character studio</span>
        </div>
        <div className="flex items-center gap-1">
          <IconButton name="undo" label="Undo" disabled={!past.length} onClick={history.undo} />
          <IconButton name="redo" label="Redo" disabled={!future.length} onClick={history.redo} />
          <div className="st-export-wrap" ref={exportPanel}>
            <button
              className="st-export"
              onClick={() => setExportMenu(!exportMenu)}
              disabled={!!working}
              aria-expanded={exportMenu}
            >
              <Icon name="export" size={15} />
              <span>{working || 'Export'}</span>
              <Icon name="down" size={12} />
            </button>
            {exportMenu && (
              <div className="st-menu">
                <button onClick={() => exportModel('vrm')}>
                  Avatar <small>.vrm</small>
                </button>
                <button onClick={() => exportModel('glb')}>
                  3D model <small>.glb</small>
                </button>
                <button onClick={downloadPreset}>
                  Character preset <small>.json</small>
                </button>
              </div>
            )}
          </div>
        </div>
      </header>
      <div className="st-look">
        <label className="st-preset">
          <span className="sr-only">Character preset</span>
          <select value={look.preset} onChange={(e) => history.update(presetLook(catalog, e.target.value))}>
            {Object.keys(catalog.presets).map((id) => (
              <option value={id} key={id}>
                {title(id)}
              </option>
            ))}
          </select>
          <Icon name="down" size={16} />
        </label>
      </div>
      <div className="st-viewbar">
        <div className="st-camera" role="group" aria-label="Camera framing">
          {(['full', 'portrait'] as const).map((id, i) => (
            <button
              key={id}
              title={i ? 'Face close-up' : 'Full body'}
              aria-label={i ? 'Face close-up' : 'Full body'}
              aria-pressed={s.view === id}
              onClick={() => setStage({ view: id })}
            >
              <Icon name={i ? 'portrait' : 'body'} />
              <span>{i ? 'Face' : 'Body'}</span>
            </button>
          ))}
        </div>
        <div id="greeting-dock" />
        <button
          className={'st-companion-btn' + (companion ? ' active' : '')}
          aria-expanded={companion}
          onClick={() => setCompanion(!companion)}
        >
          <i />
          <Icon name="voice" size={15} />
          <span>{status}</span>
          <span className="sr-only"> companion tools</span>
        </button>
        {!open && (
          <button className="st-edit" onClick={() => setOpen(true)}>
            <Icon name="sliders" size={16} />
            Customize
          </button>
        )}
      </div>
      <section className="st-companion" hidden={!companion} aria-label="Companion tools">
        <div className="st-pop-heading">
          <h2>Companion</h2>
          <IconButton name="close" label="Close companion tools" onClick={() => setCompanion(false)} />
        </div>
        <div id="companion-dock" />
      </section>
      {notice && (
        <div className="st-toast" role="status">
          <span>{notice}</span>
          <IconButton name="close" label="Dismiss notification" onClick={() => report('')} />
        </div>
      )}
      {open && (
        <aside className="st-panel" aria-label="Character customization">
          <div className="st-panel-title">
            <h1>Customize</h1>
            <IconButton name="close" label="Hide customization panel" onClick={() => setOpen(false)} />
          </div>
          <nav className="st-tabs" aria-label="Customization categories">
            {tabs.map(([id, label, icon]) => (
              <button key={id} aria-pressed={id === tab} onClick={() => setTab(id)}>
                <Icon name={icon} size={18} />
                <span>{label}</span>
              </button>
            ))}
          </nav>
          <div className="st-scroll" ref={body}>
            {tab === 'hair' && (
              <>
                <Section label="Hairstyle">
                  {part('hair', 'Cut')}
                  {part('bangs', 'Fringe')}
                </Section>
                <Section label="Hair color">
                  <div className="st-swatches">
                    {hairPalette.map(([label, value]) => (
                      <button
                        key={value}
                        aria-label={label}
                        title={label}
                        aria-pressed={(a.hair.color ?? sourceHair) === value}
                        style={{ '--swatch': value } as React.CSSProperties}
                        onClick={() => hair('color', value)}
                      />
                    ))}
                  </div>
                  <ColorField
                    label="Base color"
                    value={a.hair.color ?? sourceHair}
                    change={(v) => hair('color', v)}
                    reset={a.hair.color ? () => hair('color', undefined) : undefined}
                  />
                  <ColorField
                    label="Highlights"
                    value={a.hair.highlight ?? '#ece5ec'}
                    change={(v) => hair('highlight', v)}
                    reset={a.hair.highlight ? () => hair('highlight', undefined) : undefined}
                  />
                </Section>
                <Section label="Texture & movement">
                  {(
                    [
                      ['length', 'Length'],
                      ['bangs', 'Fringe length'],
                      ['shine', 'Shine'],
                      ['physics', 'Spring motion'],
                      ['volume', 'Volume'],
                    ] as const
                  ).map(([k, label]) => (
                    <Slider
                      key={k}
                      label={label}
                      value={a.hair[k]??1}
                      min={limits[k][0]}
                      max={limits[k][1]}
                      unit="%"
                      change={(v) => hair(k, v)}
                      {...group}
                    />
                  ))}
                </Section>
              </>
            )}
            {tab === 'face' && (
              <>
                <Section label="Facial sculpt">
                  {faceControls.map(key=><Slider key={key} label={{
                    faceShape:'Face shape',cheeks:'Cheek fullness',jaw:'Jawline',chin:'Chin',
                    nose:'Nose bridge',eyeSpacing:'Eye spacing',irisSize:'Iris size',brows:'Brow arch',lipShape:'Lip shape'
                  }[key]} value={a.face[key]??0} min={-1} max={1} step={.01} change={value=>face(key,value)} {...group}/>)}
                  <button className="st-action" onClick={()=>update({...a,face:{...presetLook(catalog,look.preset).appearance.face}})}>Reset face</button>
                </Section>
                <Section label="Eyes">
                  {(
                    [
                      ['irisLeft', 'Left iris', '#8970a7'],
                      ['irisRight', 'Right iris', '#8970a7'],
                      ['eyeliner', 'Eyeliner', '#30232c'],
                      ['eyebrowColor', 'Eyebrows', '#473039'],
                    ] as const
                  ).map(([k, label, fallback]) => (
                    <ColorField
                      key={k}
                      label={label}
                      value={a.face[k] ?? fallback}
                      change={(v) => face(k, v)}
                      reset={a.face[k] ? () => face(k, undefined) : undefined}
                    />
                  ))}
                  {(
                    [
                      ['eyeSize', 'Eye size'],
                      ['eyeShape', 'Eye shape'],
                      ['lashes', 'Lash length'],
                    ] as const
                  ).map(([k, label]) => (
                    <Slider
                      key={k}
                      label={label}
                      value={a.face[k]}
                      min={limits[k][0]}
                      max={limits[k][1]}
                      unit="%"
                      change={(v) => face(k, v)}
                      {...group}
                    />
                  ))}
                </Section>
                <Section label="Complexion">
                  {(
                    [
                      ['skin', 'Skin tone', '#f2d6ce'],
                      ['lips', 'Lip color', '#c48692'],
                      ['eyeshadow', 'Eyeshadow', '#9b6577'],
                    ] as const
                  ).map(([k, label, fallback]) => (
                    <ColorField
                      key={k}
                      label={label}
                      value={a.face[k] ?? fallback}
                      change={(v) => face(k, v)}
                      reset={a.face[k] ? () => face(k, undefined) : undefined}
                    />
                  ))}
                  <Slider
                    label="Blush"
                    value={a.face.blush??0}
                    min={0}
                    max={1}
                    unit="%"
                    change={(v)=>face('blush',v)}
                    {...group}
                  />
                  <Slider
                    label="Makeup intensity"
                    value={a.face.makeup}
                    min={0}
                    max={1}
                    unit="%"
                    change={(v) => face('makeup', v)}
                    {...group}
                  />
                  <Toggle label="Freckles" checked={a.face.freckles} change={(v) => face('freckles', v)} />
                  <Toggle
                    label="Beauty mark"
                    checked={a.face.beautyMark}
                    change={(v) => face('beautyMark', v)}
                  />
                </Section>
              </>
            )}
            {tab === 'wardrobe' && (
              <>
                <Section label="Collections">
                  <div className="st-options">
                    {Object.entries(catalog.collections).map(([id, outfit]) => (
                      <button key={id} onClick={() => update(applyOutfit(a, outfit))}>
                        {title(id)}
                      </button>
                    ))}
                  </div>
                </Section>
                <Section label="Clothing">
                  {['dress', 'top', 'jacket', 'bottom', 'footwear', 'gloves', 'stockings'].map((k) =>
                    part(k),
                  )}
                </Section>
                <Section label="Material">
                  <Select label="Clothing piece" value={materialSlot} options={['top','jacket','bottom','dress','footwear','gloves','stockings'].map(id=>({id,label:title(id)}))} change={setMaterialSlot}/>
                  {a.parts[materialSlot]!=='none'&&<>
                    <ColorField label="Fabric color" value={a.wardrobe?.[materialSlot]?.color??'#27232d'}
                      change={color=>update({...a,wardrobe:{...a.wardrobe,[materialSlot]:{...a.wardrobe?.[materialSlot],color}}})}/>
                    {(['roughness','metallic'] as const).map(key=><Slider key={key} label={title(key)} value={a.wardrobe?.[materialSlot]?.[key]??(key==='roughness'?.7:0)}
                      min={limits[key][0]} max={limits[key][1]} step={.01} change={value=>update({...a,wardrobe:{...a.wardrobe,[materialSlot]:{...a.wardrobe?.[materialSlot],[key]:value}}})} {...group}/>)}
                    <button className="st-action" onClick={()=>{const wardrobe={...a.wardrobe};delete wardrobe[materialSlot];update({...a,wardrobe});}}>Restore original material</button>
                  </>}
                </Section>
              </>
            )}
            {tab === 'accessories' && (
              <>
                <Section label="Accessories">
                  {(catalog.slots.accessory ?? []).map((o) => (
                    <Toggle
                      key={o.id}
                      label={o.label}
                      checked={!!a.accessories[o.id]?.enabled}
                      change={(enabled) => {
                        setEditing(o.id);
                        toggleAccessory(o.id, { enabled });
                      }}
                    />
                  ))}
                </Section>
                {!!editId && (
                  <Section label="Accessory fit">
                    <Select
                      label="Edit item"
                      value={editId}
                      options={catalog.slots.accessory.filter((o) => equipped.includes(o.id))}
                      change={setEditing}
                    />
                    <ColorField
                      label="Tint"
                      value={detail.color ?? '#e5dce4'}
                      change={(color) => toggleAccessory(editId, { color })}
                      reset={detail.color ? () => toggleAccessory(editId, { color: undefined }) : undefined}
                    />
                    {(
                      [
                        ['scale', 'Size'],
                        ['x', 'Horizontal'],
                        ['y', 'Vertical'],
                        ['z', 'Depth'],
                        ['rx', 'Pitch'],
                        ['ry', 'Yaw'],
                        ['rz', 'Roll'],
                      ] as const
                    ).map(([k, label]) => (
                      <Slider
                        key={k}
                        label={label}
                        value={detail[k] ?? (k === 'scale' ? 1 : 0)}
                        min={limits[k][0]}
                        max={limits[k][1]}
                        step={k[0] === 'r' ? 1 : k === 'scale' ? 0.01 : 0.001}
                        unit={k === 'scale' ? '%' : k[0] === 'r' ? '°' : ' m'}
                        change={(v) => toggleAccessory(editId, { [k]: v })}
                        {...group}
                      />
                    ))}
                  </Section>
                )}
              </>
            )}
            {tab === 'scene' && (
              <>
                {bridge.importEnvironment && <Section label="Static room geometry">
                  <p className="st-help">Import a self-contained GLB under 32 MB. Navigation and furniture interactions are not available yet.</p>
                  <p className="st-help" role="status">{roomName}</p>
                  <button className="st-action" disabled={!!working} onClick={()=>roomFile.current?.click()}>Import room GLB</button>
                  <input hidden ref={roomFile} type="file" accept=".glb,model/gltf-binary" onChange={e=>{
                    const file=e.target.files?.[0];e.target.value='';
                    if(file)void run('Importing room',async()=>{
                      const room=await bridge.importEnvironment!(file);
                      setRoomName(`${room.name} · ${room.meshes} meshes`);
                      report('Loaded '+room.name+'.');
                    });
                  }}/>
                  <button className="st-action" disabled={roomName==='No room imported'} onClick={()=>{
                    bridge.clearEnvironment?.();setRoomName('No room imported');report('Imported room cleared.');
                  }}>Clear imported room</button>
                  {bridge.saveEnvironment && <button className="st-action" disabled={roomName==='No room imported'||!!working} onClick={()=>void run('Saving room',async()=>{
                    const saved=await bridge.saveEnvironment!();report('Saved '+saved.name+' in this browser.');
                  })}>Save current room</button>}
                  {bridge.restoreEnvironment && <button className="st-action" disabled={!!working} onClick={()=>void run('Restoring room',async()=>{
                    const restored=await bridge.restoreEnvironment!();setRoomName(`${restored.name} · ${restored.meshes} meshes`);
                    report('Restored '+restored.name+'.');
                  })}>Restore saved room</button>}
                  {bridge.forgetEnvironment && <button className="st-action" disabled={!!working} onClick={()=>void run('Forgetting room',async()=>{
                    await bridge.forgetEnvironment!();report('Saved room deleted from this browser.');
                  })}>Forget saved room</button>}
                </Section>}
                <Section label="Performance">
                  <Select
                    label="Expression"
                    value={s.emotion}
                    options={emotions.map((id) => ({
                      id,
                      label: id === 'auto' ? 'Follow conversation' : title(id),
                    }))}
                    change={(emotion) => setStage({ emotion })}
                  />
                  <Select
                    label="Animation"
                    value={s.motion}
                    options={options(['idle', 'walk', 'sit'])}
                    change={(motion) => setStage({ motion })}
                  />
                  <Toggle
                    label="Eye contact"
                    checked={s.eyeContact}
                    change={(eyeContact) => setStage({ eyeContact })}
                  />
                </Section>
                <Section label="Viewport">
                  <Select label="Camera framing" value={s.view} options={options(['full','upper','portrait','hair','accessories'])} change={(view)=>setStage({view})}/>
                  <Toggle label="Auto rotation" checked={s.autoRotate} change={(autoRotate)=>setStage({autoRotate})}/>
                  <Select label="Graphics quality" value={s.quality} options={options(['low','medium','high','ultra'])} change={(quality)=>setStage({quality})}/>
                  <Slider label="Render resolution" value={s.resolution} min={.5} max={1.5} step={.05} begin={history.begin} finish={history.finish} change={(resolution)=>setStage({resolution})}/>
                  <Select
                    label="Lighting"
                    value={s.lighting}
                    options={options(['studio', 'moonlight', 'warm', 'neutral','sunset','neon','overcast','candlelight'])}
                    change={(lighting) => setStage({ lighting })}
                  />
                  <ColorField
                    label="Backdrop"
                    value={s.background}
                    change={(background) => setStage({ background })}
                  />
                  <p className="st-help">
                    Drag to orbit, scroll or pinch to zoom, and right-drag or use two fingers to pan.
                  </p>
                  <button className="st-action" onClick={()=>document.documentElement.requestFullscreen().catch(e=>report(e.message))}>Fullscreen</button>
                  <button className="st-action" onClick={()=>window.dispatchEvent(new Event('riruru:screenshot'))}>Save avatar screenshot</button>
                </Section>
              </>
            )}
            {tab === 'library' && (
              <>
                <Section label="Saved looks">
                  <form onSubmit={storeLocal} className="st-form">
                    <label className="st-field">
                      <span>Preset name</span>
                      <input
                        type="text"
                        maxLength={70}
                        placeholder="Name your look"
                        value={name}
                        onChange={(e) => setName(e.target.value)}
                      />
                    </label>
                    <button className="st-action" disabled={!name.trim()}>
                      <Icon name="save" size={15} />
                      Save on this device
                    </button>
                  </form>
                  {saved.length > 0 && (
                    <>
                      <Select
                        label="Saved preset"
                        value={savedId}
                        options={saved.map((v) => ({ id: v.name, label: v.name }))}
                        change={setSavedId}
                      />
                      <button
                        className="st-action"
                        onClick={() => {
                          try {
                            const v = saved.find((v) => v.name === savedId);
                            if (v) {
                              history.update(readPreset(v.preset, catalog));
                              report('Loaded ' + savedId + '.');
                            }
                          } catch (e) {
                            report(message(e));
                          }
                        }}
                      >
                        <Icon name="folder" size={15} />
                        Load selected preset
                      </button>
                    </>
                  )}
                  <div className="st-row">
                    <button className="st-action" onClick={() => importer.current?.click()}>
                      Import JSON
                    </button>
                    <button className="st-action" onClick={downloadPreset}>
                      Save JSON
                    </button>
                  </div>
                  <input
                    hidden
                    ref={importer}
                    type="file"
                    accept=".json,application/json"
                    onChange={(e) => {
                      void loadFile(e.target.files?.[0]);
                      e.target.value = '';
                    }}
                  />
                </Section>
                <Section label="Import wearable">
                  <Select
                    label="Equip to"
                    value={slot}
                    options={options(Object.keys(catalog.slots))}
                    change={setSlot}
                  />
                  {slot === 'accessory' && (
                    <Select
                      label="Attach to"
                      value={bone}
                      options={bones.map((id) => ({ id, label: title(id.replace(/([A-Z])/g, ' $1')) }))}
                      change={setBone}
                    />
                  )}
                  <p className="st-help">
                    {slot === 'accessory'
                      ? 'Use a self-contained GLB accessory authored at the attachment bone’s origin.'
                      : 'Use a self-contained GLB wearable skinned to Riruru’s compatible rest skeleton.'}
                  </p>
                  <button
                    className="st-action"
                    disabled={!!working}
                    onClick={() => wearable.current?.click()}
                  >
                    <Icon name="upload" size={15} />
                    Import mesh
                  </button>
                  <input
                    hidden
                    ref={wearable}
                    type="file"
                    accept=".glb"
                    onChange={(e) => {
                      void addMesh(e.target.files?.[0]);
                      e.target.value = '';
                    }}
                  />
                </Section>
                <Section label="Original character">
                  <button
                    className="st-action"
                    onClick={() => {
                      history.update(presetLook(catalog));
                      report('Restored Crimson Noir.');
                    }}
                  >
                    <Icon name="reset" size={15} />
                    Reset to original
                  </button>
                </Section>
              </>
            )}
          </div>
        </aside>
      )}
    </div>
  );
}
