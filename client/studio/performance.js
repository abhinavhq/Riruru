import { MathUtils, Vector3, Euler, Quaternion } from 'three';
import { sampleMotionClip } from './motion-clips.js';

const aliases = {
  happiness: 'joy', happy: 'joy', excited: 'excitement', affectionate: 'affection',
  tired: 'tiredness', sleepy: 'tiredness', sleepiness: 'tiredness', surprised: 'surprise',
  embarrassed: 'embarrassment', angry: 'anger', curious: 'curiosity', confused: 'confusion',
  sad: 'sadness', shy: 'shyness', bored: 'boredom'
};

export function createPerformance(vrm, presets, camera, canvas, armAngle, behavior) {
  const reducedMotion = globalThis.matchMedia?.('(prefers-reduced-motion: reduce)');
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
  let lastState='idle', doubleBlink=false, interruptAt=-10;
  const extraFace={blinkLeft:0,blinkRight:0,browRaise:0,browFurrow:0,mouthCornerLift:0,lipPress:0};
  let elapsed = 0, nextBlink = 1.7, nextGlance = 1, glance = 0, greetAt = -10;
  let walk = 0, sit = 0, gait = 0, stateOverride = null;
  let clipWeight=0;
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
    const action=behavior.frame(dt), tuning=action.options, traits=action.traits;
    const state = (elapsed-interruptAt<.8?'listening':stateOverride ?? hud.state ?? '').toLowerCase();
    const calm = reducedMotion?.matches === true;
    const idleGain=calm?0:tuning.idle*(.5+traits.energy)*(state==='focused'?.35:state==='resting'?.5:1);
    const name = aliases[stage.emotion] ?? stage.emotion;
    const [face, ...offsets] = presets[name] ?? presets.neutral;
    const auto = !name || name === 'auto';
    const live = hud.emotion;
    const target = action.manual || auto && action.hasFace ? action.face : auto ? live?.face ?? {} : face;
    const posture = auto
      ? action.hasFace ? action.posture : [live?.tilt, live?.pitch, live?.gazeX, live?.gazeY, live?.posture]
      : offsets;
    for (let i = 0; i < mood.length; i++) mood[i] = MathUtils.damp(mood[i], posture[i] || 0, 5, dt);
    const greeting = envelope(elapsed - greetAt, 2.6);
    for (const key of Object.keys(facial)) {
      const micro=!calm&&(key==='happy'||key==='relaxed')?Math.max(0,Math.sin(elapsed*.83+2))*tuning.micro*.025:0;
      const stateWeight=key==='relaxed'?(state==='resting'?.18:state==='relaxed'?.08:0):0;
      facial[key] = MathUtils.damp(facial[key], (target[key] || 0)+micro+stateWeight*tuning.intensity, tuning.transition, dt);
      // Emotional mouth shapes yield to the audio layer while speaking.
      const speechBlend=speech.level>.008?.65:1;
      expressions?.setValue(key, (key === 'happy' ? Math.max(facial.happy, 0.62 * greeting) : facial[key])*speechBlend);
    }
    const blinkAge = elapsed - nextBlink;
    const blinkDuration=.17+facial.relaxed*.12;
    const blink = envelope(blinkAge, blinkDuration);
    if (blinkAge > blinkDuration) {
      nextBlink = elapsed + (doubleBlink?.16:(2.5 + Math.random() * 3)/tuning.blink);
      doubleBlink = !doubleBlink && Math.random()<.12;
    }
    expressions?.setValue('blink', Math.max(blink, facial.relaxed * 0.20,action.face.blink||0));
    for(const key of Object.keys(extraFace)){
      const mouth=key==='mouthCornerLift'||key==='lipPress';
      const stateBrow=key==='browFurrow'&&state==='focused'?.08:key==='browRaise'&&['thinking','reflecting','understanding'].includes(state)?.05:0;
      const weight=speech.level>.008&&mouth?0:action.face[key]||stateBrow*tuning.intensity;
      extraFace[key]=MathUtils.damp(extraFace[key],weight,tuning.transition,dt);expressions?.setValue(key,extraFace[key]);
    }
    if (elapsed >= nextGlance) {
      glance = calm?0:(Math.random() - 0.5) * 0.15;
      nextGlance = elapsed + 1.7 + Math.random() * 3.2;
    }
    camera.getWorldPosition(cameraDirection);
    vrm.scene.worldToLocal(cameraDirection);
    const front = stage.eyeContact && tuning.eye_contact>0 && cameraDirection.z * direction > 0;
    const tracking = front ? MathUtils.clamp(Math.atan2(cameraDirection.x * direction,
      cameraDirection.z * direction), -0.7, 0.7) : 0;
    for (const side of ['left', 'right']) {
      const eye = bone(side + 'Eye');
      if (!eye) continue;
      const gazeY=action.gaze==='down'?.12:action.gaze==='up'||state.includes('think')||state==='reflecting'?-.12:0;
      eye.rotation.x = MathUtils.damp(eye.rotation.x, mood[3]+gazeY + (front && !calm ? pointer.y * 0.07 : 0), 10, dt);
      eye.rotation.y = MathUtils.damp(eye.rotation.y, MathUtils.clamp(mood[2] + glance*idleGain + tracking * .23*tuning.eye_contact
        +(action.gaze==='away'?.16:0)+ (front && !calm ? pointer.x * 0.08*tuning.eye_contact : 0),-.4,.4), 10, dt);
    }
    const speaking = speech.level > .008;
    lastState=speaking?'speaking':['listening','understanding','thinking','responding','interrupted','reflecting','focused','relaxed','resting'].find(name=>state.includes(name))||'idle';
    const breath = Math.sin(elapsed * 1.75)*tuning.breathing*(calm?.25:1);
    const emphasis=envelope(action.gestureAge,2.4)*tuning.gesture_intensity;
    walk = MathUtils.damp(walk, stage.motion === 'walk' ? 1 : 0, 4, dt);
    sit = MathUtils.damp(sit, stage.motion === 'sit' ? 1 : 0, 4.8, dt);
    clipWeight=MathUtils.damp(clipWeight,['dance','bow'].includes(stage.motion)?1:0,5,dt);
    gait += dt * 4.7;
    const sway = Math.sin(elapsed * 0.71)*idleGain;
    hips.position.y = homeY * (1 - sit * 0.445) + walk * 0.016 * Math.abs(Math.cos(gait));
    rot('hips', 0.055 * sit, walk * Math.cos(gait) * 0.05, 0.012 * sway + walk * Math.sin(gait) * 0.025);
    rot('chest', mood[4] + 0.012 * breath - 0.055 * sit, walk * Math.cos(gait) * -0.075, 0.01 * sway);
    rot('head', mood[1] + (speaking ? 0.028 * Math.sin(elapsed * 5)*(.4+traits.energy) : 0)
      +(action.gesture==='nod'?Math.sin(action.gestureAge*8)*emphasis*.13:0)
      - (state.startsWith('listen') ? 0.045+Math.max(0,Math.sin(elapsed*.41))*.018 : 0), tracking * 0.25
      + 0.045 * Math.sin(elapsed * 0.59)*idleGain + (state === 'thinking' ? 0.10 : 0)
      +(action.gesture==='shake'?Math.sin(action.gestureAge*9)*emphasis*.14:0),
      mood[0] + 0.027 * sway + 0.12 * greeting+traits.shyness*.012+traits.curiosity*.01);
    if (elapsed > nextGesture) {
      gestureAt = elapsed;
      gestureSide *= -1;
      gestureDuration = speaking ? 2.2 : 3;
      gestureStrength = calm?0:(speaking ? .32 : .08)*tuning.gesture_intensity*(.4+traits.playfulness)*(.75+traits.extraversion*.5)*(1-traits.seriousness*.6);
      nextGesture = elapsed + ((speaking ? 2.9 : 6.5) + Math.random() * 3)/Math.max(.05,tuning.gesture_frequency);
    }
    const gesture = envelope(elapsed - gestureAt, gestureDuration)
      * gestureStrength * (1 - walk)*(tuning.gesture_frequency>0&&!calm?1:0);
    for (const [side, sign] of [['left', 1], ['right', -1]]) {
      const swing = sign * Math.sin(gait) * walk;
      const knee = walk * Math.max(0, -sign * Math.cos(gait)) * 0.49;
      const manual=['wave','celebrate','think'].includes(action.gesture)?emphasis*(action.gesture==='think'?.45:.8):0;
      const hand = (gestureSide === sign ? gesture : 0) + (sign === -1 ? greeting * 0.70+manual : action.gesture==='celebrate'?manual:0);
      rot(side + 'UpperLeg', direction * (-1.38 * sit - 0.40 * swing), sign * sit * 0.035, sign * 0.02 * sit);
      rot(side + 'LowerLeg', direction * (1.46 * sit + knee), 0, 0);
      rot(side + 'Foot', direction * (-0.08 * sit - 0.36 * knee), 0, 0);
      rot(side + 'Shoulder', 0, 0, sign * direction * (0.009 * breath+(action.gesture==='shrug'?emphasis*.09:0)));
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
      for(const finger of ['Index','Middle','Ring','Little'])rot(side+finger+'Proximal',0,0,sign*(.035+hand*.045));
    }
    const clip=sampleMotionClip(stage.motion,elapsed);
    if(clip&&clipWeight>.01)for(const [name,angles] of Object.entries(clip)){
      const joint=bone(name);
      if(!joint)continue;
      desiredRotation.setFromEuler(desiredEuler.set(...angles));
      joint.quaternion.slerp(desiredRotation,Math.min(1,blend*clipWeight));
    }
    if (sit > .2) {
      restHandOnThigh('left',sit);
      restHandOnThigh('right',sit);
    }
    for (const key of Object.keys(visemes)) {
      visemes[key] = speech.level<=.008?0:MathUtils.damp(visemes[key], MathUtils.clamp((speech[key]??0)*tuning.lip_sensitivity*tuning.jaw,0,1), 25, dt);
      expressions?.setValue(key, visemes[key]);
    }
    vrm.update(dt);
  }
  return { pose, greet() { greetAt = elapsed; }, state(value) { stateOverride = value; },
    interrupt(){interruptAt=elapsed;},
    diagnostics:()=>({state:lastState,face:{...facial,...extraFace},visemes:{...visemes},blink:expressions?.getValue('blink'),
      eyes:['leftEye','rightEye'].map(name=>bone(name)?.quaternion.toArray()),head:bone('head')?.quaternion.toArray()}) };
}
