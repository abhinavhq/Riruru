import test from 'node:test';
import assert from 'node:assert/strict';
import {sampleMotionClip} from '../motion-clips.js';

test('authored motions sample smoothly and loop at the same pose',()=>{
  for(const name of ['dance','bow']){
    const start=sampleMotionClip(name,0),half=sampleMotionClip(name,.4);
    assert.ok(start.hips&&half.hips);
    assert.notDeepEqual(start.hips,half.hips);
    assert.deepEqual(sampleMotionClip(name,name==='dance'?3.2:2.4),start);
  }
  assert.equal(sampleMotionClip('missing',0),null);
});
