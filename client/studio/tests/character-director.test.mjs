import test from 'node:test';
import assert from 'node:assert/strict';
import { createCharacterDirector } from '../../character-director.js';

test('conversation temporarily takes priority over walking and restores it', () => {
  const motions=[];
  const director=createCharacterDirector(motion=>motions.push(motion));
  director.ingest({activity:{active:true,pose:'walking',motion:'walk'},status:'ready'});
  director.ingest({status:'Speaking'});
  director.ingest({voicePlaying:true});
  director.ingest({status:'ready',voicePlaying:false});
  director.ingest({activity:{active:false}});
  assert.deepEqual(motions,['walk','idle','walk','idle']);
});

test('inactive activity leaves manual stage motion untouched', () => {
  const motions=[];
  const director=createCharacterDirector(motion=>motions.push(motion));
  director.ingest({activity:{active:false},status:'speaking',voicePlaying:true});
  assert.deepEqual(motions,[]);
  director.ingest({activity:{active:true,pose:'sitting',motion:'sit'},status:'Listening...'});
  director.ingest({status:'ready',voicePlaying:false});
  assert.deepEqual(motions,['idle','sit']);
});

test('explicit pose keeps priority until a new activity is selected', () => {
  const motions=[];
  const director=createCharacterDirector(motion=>motions.push(motion));
  director.ingest({activity:{active:true,pose:'walking',motion:'walk'},status:'ready'});
  director.manual('sit');
  director.ingest({activity:{active:true,pose:'walking',motion:'walk'},status:'speaking'});
  director.ingest({activity:{active:false},status:'ready'});
  assert.deepEqual(motions,['walk']);
  assert.equal(director.snapshot().manualOverride,true);
  director.ingest({activity:{active:true,pose:'sitting',motion:'sit'},status:'ready'});
  assert.deepEqual(motions,['walk','sit']);
  assert.equal(director.snapshot().manualOverride,false);
});
