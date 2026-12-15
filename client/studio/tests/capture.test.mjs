import test from 'node:test';
import assert from 'node:assert/strict';
import { captureSession } from '../../capture-session.js';

test('capture starts only explicitly and a cancelled pending lease cannot reactivate it',async()=>{
  const saved={fetch:globalThis.fetch,setInterval:globalThis.setInterval,clearInterval:globalThis.clearInterval};
  let resolveStart,calls=[];
  try{
    globalThis.setInterval=()=>1;globalThis.clearInterval=()=>{};
    globalThis.fetch=async(path,init)=>{
      const body=JSON.parse(init.body);calls.push(body);
      if(body.action==='start')return await new Promise(resolve=>resolveStart=resolve);
      return {ok:true,json:async()=>({stopped:true})};
    };
    const capture=captureSession();assert.equal(calls.length,0);assert.equal(capture.token,null);
    const pending=capture.start('camera');
    await new Promise(resolve=>setImmediate(resolve));
    await capture.stop();
    resolveStart({ok:true,json:async()=>({token:'cancelled-token'})});
    await assert.rejects(pending,/cancelled/);
    assert.equal(capture.token,null);
    assert(calls.some(c=>c.action==='stop'&&c.token==='cancelled-token'));
  }finally{Object.assign(globalThis,saved);}
});
