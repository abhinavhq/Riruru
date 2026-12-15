import test from 'node:test';
import assert from 'node:assert/strict';
import { connectSpeech } from '../speech.js';

test('interrupt cancels an in-flight old clip and resets external visemes', async()=>{
  const original={fetch:globalThis.fetch,setTimeout:globalThis.setTimeout,addEventListener:globalThis.addEventListener,AudioContext:globalThis.AudioContext};
  let resolveNext,played=0,interrupted=0;
  const voice={paused:true,addEventListener(){},pause(){this.paused=true;},async play(){played++;this.paused=false;}};
  const button={};
  try{
    globalThis.addEventListener=()=>{};
    globalThis.setTimeout=()=>0;
    globalThis.AudioContext=class{
      currentTime=0;sampleRate=48000;destination={};state='running';
      async resume(){}
      createAnalyser(){return{fftSize:1024,frequencyBinCount:512,connect(){},getFloatTimeDomainData(a){a.fill(0);},getByteFrequencyData(a){a.fill(0);}};}
      createMediaElementSource(){return{connect(){}};}
    };
    globalThis.fetch=async url=>url==='/next'?await new Promise(resolve=>resolveNext=resolve):{ok:true,json:async()=>({})};
    const speech=connectSpeech(voice,button,{greet(){},interrupt(){interrupted++;}},{state:'Listening'});
    await button.onclick();
    speech.lipSync({aa:.7});
    assert.equal(speech.sample().aa,.7);
    speech.stop();
    resolveNext({ok:true,json:async()=>({audio:'audio/old.wav',id:'old',visemes:[]})});
    await new Promise(resolve=>setImmediate(resolve));
    assert.equal(played,0,'A cancelled fetch must not start stale audio');
    assert.equal(speech.sample().level,0);
    assert.equal(speech.sample().aa,0);
    assert.equal(interrupted,1);
  }finally{Object.assign(globalThis,original);}
});
