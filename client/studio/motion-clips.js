/** Lightweight authored pose keys, sampled on the existing humanoid rig. Radians. */
export const motionClips = {
  dance: {duration:3.2,frames:[
    {at:0,hips:[0,0,0],chest:[0,0,0],head:[0,0,0],leftUpperArm:[-.12,0,-.62],rightUpperArm:[-.12,0,.62],leftLowerArm:[0,.4,0],rightLowerArm:[0,-.4,0]},
    {at:.8,hips:[0,.12,.07],chest:[0,-.14,-.07],head:[0,.12,.07],leftUpperArm:[-.42,0,-.75],rightUpperArm:[.12,0,.72],leftLowerArm:[0,.65,0],rightLowerArm:[0,-.38,0]},
    {at:1.6,hips:[0,0,0],chest:[0,0,0],head:[0,0,0],leftUpperArm:[-.12,0,-.62],rightUpperArm:[-.12,0,.62],leftLowerArm:[0,.4,0],rightLowerArm:[0,-.4,0]},
    {at:2.4,hips:[0,-.12,-.07],chest:[0,.14,.07],head:[0,-.12,-.07],leftUpperArm:[.12,0,-.72],rightUpperArm:[-.42,0,.75],leftLowerArm:[0,.38,0],rightLowerArm:[0,-.65,0]},
    {at:3.2,hips:[0,0,0],chest:[0,0,0],head:[0,0,0],leftUpperArm:[-.12,0,-.62],rightUpperArm:[-.12,0,.62],leftLowerArm:[0,.4,0],rightLowerArm:[0,-.4,0]},
  ]},
  bow: {duration:2.4,frames:[
    {at:0,hips:[0,0,0],chest:[0,0,0],head:[0,0,0]},
    {at:.7,hips:[.13,0,0],chest:[.26,0,0],head:[.08,0,0]},
    {at:1.5,hips:[.13,0,0],chest:[.26,0,0],head:[.08,0,0]},
    {at:2.4,hips:[0,0,0],chest:[0,0,0],head:[0,0,0]},
  ]},
};

export function sampleMotionClip(name, time) {
  const clip=motionClips[name];
  if(!clip)return null;
  const at=((time%clip.duration)+clip.duration)%clip.duration;
  let index=0;
  while(index<clip.frames.length-2&&clip.frames[index+1].at<at)index++;
  const a=clip.frames[index],b=clip.frames[index+1],weight=(at-a.at)/(b.at-a.at);
  const result={};
  for(const bone of Object.keys(a))if(b[bone]&&bone!=='at')result[bone]=a[bone].map((value,i)=>value+(b[bone][i]-value)*weight);
  return result;
}
