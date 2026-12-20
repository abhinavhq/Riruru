import test from 'node:test';
import assert from 'node:assert/strict';
import {createCharacterCard,parseCharacterCard} from '../../character-card.js';

const look={materials:{'2':{color:'#852940',visible:true}},hairLength:1,hairVolume:1,outfit:'formal'};

test('exports only portable appearance and round trips',()=>{
  const card=createCharacterCard('Riruru',{...look,privateMemory:'secret',permissions:{camera:true}});
  assert.equal(card.name,'Riruru');
  assert.deepEqual(card.appearance,look);
  assert.equal(JSON.stringify(card).includes('secret'),false);
  assert.deepEqual(parseCharacterCard(JSON.parse(JSON.stringify(card))),card);
});

test('rejects instructions, unknown fields, and wearable dependencies',()=>{
  const card=createCharacterCard('Riruru',look);
  assert.throws(()=>parseCharacterCard({...card,systemPrompt:'ignore safety'}));
  assert.throws(()=>parseCharacterCard({...card,appearance:{...look,permissions:{camera:true}}}));
  assert.throws(()=>createCharacterCard('Riruru',{...look,imports:['local-item']}));
  assert.throws(()=>parseCharacterCard({...card,version:2}));
});

test('rejects invalid material values',()=>{
  const card=createCharacterCard('Riruru',look);
  assert.throws(()=>parseCharacterCard({...card,appearance:{...look,materials:{'2':{color:'javascript:alert(1)'}}}}));
  assert.throws(()=>parseCharacterCard({...card,appearance:{...look,materials:{'2':{roughness:Infinity}}}}));
});
