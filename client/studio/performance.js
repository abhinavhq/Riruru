import { MathUtils, Vector3, Euler, Quaternion } from 'three';

const aliases = {
  happiness: 'joy', happy: 'joy', excited: 'excitement', affectionate: 'affection',
  tired: 'tiredness', sleepy: 'tiredness', sleepiness: 'tiredness', surprised: 'surprise',
  embarrassed: 'embarrassment', angry: 'anger', curious: 'curiosity', confused: 'confusion',
  sad: 'sadness', shy: 'shyness', bored: 'boredom'
};

export function createPerformance(vrm, presets, camera, canvas, armAngle) {
  const bones = vrm.humanoid.normalizedHumanBones;
  const bone = name => bones[name]?.node;
  const hips = bone('hips');
  const homeY = hips.position.y;
  const direction = vrm.meta.metaVersion === '0' ? -1 : 1;
  const pointer = { x: 0, y: 0 };
  const cameraDirection = new Vector3();
  const mood = Array(5).fill(0);
  const facial = { happy: 0, sad: 0, relaxed: 0, angry: 0, surprised: 0 };
  const visemes = { aa: 0, ee: 0, ih: 0, oh: 0, ou: 0 };
  const expressions = vrm.expressionManager;
  let elapsed = 0, nextBlink = 1.7, nextGlance = 1, glance = 0, greetAt = -10;
  let walk = 0, sit = 0, gait = 0, stateOverride = null;
  let nextGesture = 3, gestureAt = -10, gestureSide = 1;
  let gestureDuration = 3, gestureStrength = .08;
  const ikPosition = new Vector3();
  const ikTarget = new Vector3();
  const ikEnd = new Vector3();
  const ikFrom = new Vector3();
  const ikTo = new Vector3();
  const ikWorld = new Quaternion();
  const ikParent = new Quaternion();
  const ikDelta = new Quaternion();
  const handPosition = new Vector3();
  const hipPosition = new Vector3();
  const pushOut = {left:0,right:0};

  canvas.addEventListener('pointermove', event => {
    if (event.buttons) return;
    const box = canvas.getBoundingClientRect();
    pointer.x = 2 * (event.clientX - box.left) / box.width - 1;
    pointer.y = 2 * (event.clientY - box.top) / box.height - 1;
  });
  canvas.addEventListener('pointerleave', () => { pointer.x = pointer.y = 0; });

  const desiredEuler = new Euler();
  const desiredRotation = new Quaternion();
  let blend = 1;
  function rot(name, x, y, z) {
    const node = bone(name);
    if (!node) return;
    desiredRotation.setFromEuler(desiredEuler.set(x,y,z));
    node.quaternion.slerp(desiredRotation,blend);
  }
  function restHandOnThigh(side, amount) {
    const upper = bone(side + 'UpperArm'), lower = bone(side + 'LowerArm');
    const hand = bone(side + 'Hand'), thigh = bone(side + 'UpperLeg'), knee = bone(side + 'LowerLeg');
    if (!upper || !lower || !hand || !thigh || !knee) return;
    thigh.updateWorldMatrix(true, true);
    thigh.getWorldPosition(ikTarget);
    knee.getWorldPosition(ikPosition);
    ikTarget.lerp(ikPosition,.68);
    ikTarget.y += .085;
    hand.getWorldPosition(ikEnd);
    ikTarget.lerp(ikEnd,1-amount);
    for (let iteration=0; iteration<5; iteration++) {
      for (const joint of [lower,upper]) {
        joint.updateWorldMatrix(true,true);
        joint.getWorldPosition(ikPosition);
        hand.getWorldPosition(ikEnd);
        ikFrom.copy(ikEnd).sub(ikPosition).normalize();
        ikTo.copy(ikTarget).sub(ikPosition).normalize();
        ikDelta.setFromUnitVectors(ikFrom,ikTo);
        joint.getWorldQuaternion(ikWorld);
        joint.parent.getWorldQuaternion(ikParent).invert();
        joint.quaternion.copy(ikParent.multiply(ikDelta).multiply(ikWorld));
      }
    }
  }
  function envelope(age, duration) {
    return age < 0 || age > duration ? 0 : Math.sin(Math.PI * age / duration) ** 2;
  }
  function pose(dt, stage, hud, speech) {
    blend = 1 - Math.exp(-9 * dt);
    elapsed += dt;
    const name = aliases[stage.emotion] ?? stage.emotion;
    const [face, ...offsets] = presets[name] ?? presets.neutral;
    const auto = !name || name === 'auto';
    const live = hud.emotion;
    const target = auto ? live?.face ?? {} : face;
    const posture = auto
      ? [live?.tilt, live?.pitch, live?.gazeX, live?.gazeY, live?.posture]
      : offsets;
    for (let i = 0; i < mood.length; i++) mood[i] = MathUtils.damp(mood[i], posture[i] || 0, 5, dt);
    const greeting = envelope(elapsed - greetAt, 2.6);
    for (const key of Object.keys(facial)) {
      facial[key] = MathUtils.damp(facial[key], target[key] || 0, 5, dt);
      expressions?.setValue(key, key === 'happy' ? Math.max(facial.happy, 0.62 * greeting) : facial[key]);
    }
    const blinkAge = elapsed - nextBlink;
    const blink = envelope(blinkAge, 0.19);
    if (blinkAge > 0.19) nextBlink = elapsed + 2.5 + Math.random() * 3;
    expressions?.setValue('blink', Math.max(blink, facial.relaxed * 0.20));
    if (elapsed >= nextGlance) {
      glance = (Math.random() - 0.5) * 0.15;
      nextGlance = elapsed + 1.7 + Math.random() * 3.2;
    }
    camera.getWorldPosition(cameraDirection);
    vrm.scene.worldToLocal(cameraDirection);
    const front = stage.eyeContact && cameraDirection.z * direction > 0;
    const tracking = front ? MathUtils.clamp(Math.atan2(cameraDirection.x * direction,
      cameraDirection.z * direction), -0.7, 0.7) : 0;
    for (const side of ['left', 'right']) {
      const eye = bone(side + 'Eye');
      if (!eye) continue;
      eye.rotation.x = MathUtils.damp(eye.rotation.x, mood[3] + (front ? pointer.y * 0.07 : 0), 10, dt);
      eye.rotation.y = MathUtils.damp(eye.rotation.y, mood[2] + glance + tracking * 0.23
        + (front ? pointer.x * 0.08 : 0), 10, dt);
    }
    const state = (stateOverride ?? hud.state ?? '').toLowerCase();
    const speaking = speech.level > .008 || state.startsWith('speak');
    const breath = Math.sin(elapsed * 1.75);
    walk = MathUtils.damp(walk, stage.motion === 'walk' ? 1 : 0, 4, dt);
    sit = MathUtils.damp(sit, stage.motion === 'sit' ? 1 : 0, 4.8, dt);
    gait += dt * 4.7;
    const sway = Math.sin(elapsed * 0.71);
    hips.position.y = homeY * (1 - sit * 0.445) + walk * 0.016 * Math.abs(Math.cos(gait));
    rot('hips', 0.055 * sit, walk * Math.cos(gait) * 0.05, 0.012 * sway + walk * Math.sin(gait) * 0.025);
    rot('chest', mood[4] + 0.012 * breath - 0.055 * sit, walk * Math.cos(gait) * -0.075, 0.01 * sway);
    rot('head', mood[1] + (speaking ? 0.028 * Math.sin(elapsed * 5) : 0)
      - (state.startsWith('listen') ? 0.045 : 0), tracking * 0.25
      + 0.045 * Math.sin(elapsed * 0.59) + (state === 'thinking' ? 0.10 : 0),
      mood[0] + 0.027 * sway + 0.12 * greeting);
    if (elapsed > nextGesture) {
      gestureAt = elapsed;
      gestureSide *= -1;
      gestureDuration = speaking ? 2.2 : 3;
      gestureStrength = speaking ? .32 : .08;
      nextGesture = elapsed + (speaking ? 2.9 : 6.5) + Math.random() * 3;
    }
    const gesture = envelope(elapsed - gestureAt, gestureDuration)
      * gestureStrength * (1 - walk);
    for (const [side, sign] of [['left', 1], ['right', -1]]) {
      const swing = sign * Math.sin(gait) * walk;
      const knee = walk * Math.max(0, -sign * Math.cos(gait)) * 0.49;
      const hand = (gestureSide === sign ? gesture : 0) + (sign === -1 ? greeting * 0.70 : 0);
      rot(side + 'UpperLeg', direction * (-1.38 * sit - 0.40 * swing), sign * sit * 0.035, sign * 0.02 * sit);
      rot(side + 'LowerLeg', direction * (1.46 * sit + knee), 0, 0);
      rot(side + 'Foot', direction * (-0.08 * sit - 0.36 * knee), 0, 0);
      rot(side + 'Shoulder', 0, 0, sign * direction * 0.009 * breath);
      const handNode = vrm.humanoid.getRawBoneNode(side + 'Hand');
      const hipNode = vrm.humanoid.getRawBoneNode('hips');
      handNode?.getWorldPosition(handPosition);
      hipNode.getWorldPosition(hipPosition);
      const relativeY = handPosition.y - hipPosition.y;
      const inSkirt = relativeY > -.48 && relativeY < .12
        && Math.hypot(handPosition.x-hipPosition.x,handPosition.z-hipPosition.z) < .25;
      pushOut[side] = MathUtils.damp(pushOut[side],inSkirt ? .18 : 0,5,dt);
      rot(side + 'UpperArm', direction * (0.24 * swing - 0.85 * sit - hand * 0.30),
        -sign * direction * hand * 0.25, -sign * direction * (armAngle - .22 - pushOut[side] - sit * .18 - hand * .30));
      rot(side + 'LowerArm', 0, -sign * direction * (0.175 + sit * 0.65 + hand * 0.72 + facial.happy * 0.09), 0);
      rot(side + 'Hand', hand * 0.18, sign * hand * 0.14, sign * (0.05 * sway + hand * 0.28));
    }
    if (sit > .2) {
      restHandOnThigh('left',sit);
      restHandOnThigh('right',sit);
    }
    for (const key of Object.keys(visemes)) {
      visemes[key] = MathUtils.damp(visemes[key], speech[key] ?? 0, 19, dt);
      expressions?.setValue(key, visemes[key]);
    }
    vrm.update(dt);
  }
  return { pose, greet() { greetAt = elapsed; }, state(value) { stateOverride = value; } };
}
