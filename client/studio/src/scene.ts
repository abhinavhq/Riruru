import { createRoot } from '@react-three/fiber';
import type { Scene, PerspectiveCamera, WebGLRenderer } from 'three';

export async function mountScene(
  canvas: HTMLCanvasElement,
  renderer: WebGLRenderer,
  scene: Scene,
  camera: PerspectiveCamera,
  size: { width: number; height: number },
) {
  const root = createRoot(canvas);
  await root.configure({
    gl: renderer,
    scene,
    camera,
    frameloop: 'never',
    dpr: renderer.getPixelRatio(),
    size: { ...size, top: 0, left: 0 },
  });
  const store = root.render(null);
  return {
    render(nowMs: number) {
      store.getState().advance(nowMs / 1000, false);
    },
    resize(width: number, height: number) {
      const state = store.getState();
      state.setDpr(renderer.getPixelRatio());
      state.setSize(width, height, 0, 0);
    },
    dispose() {
      root.unmount();
    },
  };
}
