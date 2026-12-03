import type { ReactNode } from 'react';
import type { Option } from './state';

const icons = {
  hair: 'M5 18c-2-4-1-12 4-14s11 1 11 8c0 4-1 7-3 9M7 20c1-4 0-7 1-10m2 4c3-1 5-4 5-7m1 4c1 2 1 4 0 6',
  face: 'M2 12s4-6 10-6 10 6 10 6-4 6-10 6S2 12 2 12Zm13 0a3 3 0 1 1-6 0 3 3 0 0 1 6 0Z',
  wardrobe: 'm8 4-5 3-2 5 4 2 2-3v10h10V11l2 3 4-2-2-5-5-3c-1 4-7 4-8 0Z',
  accessories: 'm12 2 8 8-8 12L4 10l8-8Zm-8 8h16m-8-8 3 8-3 12-3-12 3-8Z',
  scene: 'M12 2v3m0 14v3M2 12h3m14 0h3M5 5l2 2m10 10 2 2M5 19l2-2M17 7l2-2m-3 7a4 4 0 1 1-8 0 4 4 0 0 1 8 0Z',
  library: 'M4 4h5v16H4zM11 4h4v16h-4zm5 1 4-1 3 15-4 1z',
  undo: 'm8 5-5 5 5 5m-5-5h11a6 6 0 0 1 0 12',
  redo: 'm16 5 5 5-5 5m5-5H10a6 6 0 0 0 0 12',
  close: 'm6 6 12 12M6 18 18 6',
  down: 'm6 9 6 6 6-6',
  sliders: 'M3 6h8m4 0h6M3 12h2m4 0h12M3 18h12m4 0h2M11 3v6M5 9v6m10 0v6',
  export: 'M12 16V3m-5 5 5-5 5 5M4 14v6h16v-6',
  save: 'M4 3h12l4 4v14H4V3Zm4 0v6h8V3M8 21v-7h8v7',
  body: 'M14 4a2 2 0 1 1-4 0 2 2 0 0 1 4 0ZM5 12l4-4h6l4 4m-9-2v6l-2 6m6-12v6l2 6',
  portrait: 'M3 8V3h5m8 0h5v5m0 8v5h-5M3 16v5h5m7-12a3 3 0 1 1-6 0 3 3 0 0 1 6 0Zm-9 9c1-5 11-5 12 0',
  voice: 'M3 11v3m4-7v11m5-15v19m5-15v11m4-7v3',
  reset: 'M3 11a9 9 0 1 1 2 7M3 4v7h7',
  check: 'm4 12 5 5L20 6',
  folder: 'M3 7V4h6l3 3h9v14H3z',
  upload: 'M12 17V6m-5 5 5-5 5 5M4 17v4h16v-4',
  orbit: 'M21 12c0 3-4 6-9 6s-9-3-9-6 4-6 9-6 9 3 9 6Zm-14-8 5 2-3 3',
  logo: 'm4 20 7-16 6 1-6 14-7 1Zm5-7 7-4m0 3 3 7 3 1-4-10',
};
export type IconName = keyof typeof icons;
export function Icon({ name, size = 18 }: { name: IconName; size?: number }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.5"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <path d={icons[name]} />
    </svg>
  );
}
export function IconButton({
  name,
  label,
  onClick,
  disabled = false,
  active = false,
}: {
  name: IconName;
  label: string;
  onClick: () => void;
  disabled?: boolean;
  active?: boolean;
}) {
  return (
    <button
      type="button"
      className={'st-icon' + (active ? ' active' : '')}
      onClick={onClick}
      aria-label={label}
      title={label}
      disabled={disabled}
    >
      <Icon name={name} />
    </button>
  );
}
export function Section({ label, children }: { label: string; children: ReactNode }) {
  return (
    <section className="st-section">
      <h3>{label}</h3>
      {children}
    </section>
  );
}
export function Select({
  label,
  value,
  options,
  change,
}: {
  label: string;
  value: string;
  options: Option[];
  change: (value: string) => void;
}) {
  return (
    <label className="st-field">
      <span>{label}</span>
      <span className="st-select">
        <select value={value} onChange={(e) => change(e.target.value)}>
          {options.map((o) => (
            <option key={o.id} value={o.id}>
              {o.label}
            </option>
          ))}
        </select>
        <Icon name="down" size={14} />
      </span>
    </label>
  );
}
export function Slider({
  label,
  value,
  min,
  max,
  step = 0.01,
  change,
  begin,
  finish,
  unit = '',
}: {
  label: string;
  value: number;
  min: number;
  max: number;
  step?: number;
  change: (value: number) => void;
  begin: () => void;
  finish: () => void;
  unit?: string;
}) {
  return (
    <label className="st-slider">
      <span>
        {label}
        <output>
          {unit === '%' ? Math.round(value * 100) : Number(value.toFixed(3))}
          {unit}
        </output>
      </span>
      <input
        type="range"
        value={value}
        min={min}
        max={max}
        step={step}
        onPointerDown={(e) => {
          e.currentTarget.setPointerCapture(e.pointerId);
          begin();
        }}
        onPointerUp={finish}
        onPointerCancel={finish}
        onKeyDown={begin}
        onKeyUp={finish}
        onBlur={finish}
        onChange={(e) => change(e.target.valueAsNumber)}
      />
    </label>
  );
}
export function ColorField({
  label,
  value,
  change,
  reset,
}: {
  label: string;
  value: string;
  change: (value: string) => void;
  reset?: () => void;
}) {
  return (
    <div className="st-color">
      <label>
        <span>{label}</span>
        <span className="st-color-value">
          {value.toUpperCase()}
          <input aria-label={label} type="color" value={value} onChange={(e) => change(e.target.value)} />
        </span>
      </label>
      {reset && <IconButton name="reset" label={'Restore original ' + label.toLowerCase()} onClick={reset} />}
    </div>
  );
}
export function Toggle({
  label,
  checked,
  change,
}: {
  label: string;
  checked: boolean;
  change: (value: boolean) => void;
}) {
  return (
    <label className="st-toggle">
      <span>{label}</span>
      <input type="checkbox" role="switch" checked={checked} onChange={(e) => change(e.target.checked)} />
      <i aria-hidden="true" />
    </label>
  );
}
