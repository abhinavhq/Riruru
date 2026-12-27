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

test('interrupt during pending play never reports the stale clip as playing', async()=>{
  const original={fetch:globalThis.fetch,setTimeout:globalThis.setTimeout,addEventListener:globalThis.addEventListener,AudioContext:globalThis.AudioContext};
  let resolvePlay,playStarted=false,scheduled=0;
  const reports=[];
  const voice={paused:true,addEventListener(){},pause(){this.paused=true;},play(){playStarted=true;return new Promise(resolve=>{resolvePlay=()=>{this.paused=false;resolve();};});}};
  try{
    globalThis.addEventListener=()=>{};
    globalThis.setTimeout=()=>{scheduled++;return 0;};
    globalThis.AudioContext=class{
      currentTime=0;sampleRate=48000;destination={};state='running';
      async resume(){}
      createAnalyser(){return{fftSize:1024,frequencyBinCount:512,connect(){},getFloatTimeDomainData(a){a.fill(0);},getByteFrequencyData(a){a.fill(0);}};}
      createMediaElementSource(){return{connect(){}};}
    };
    globalThis.fetch=async url=>{
      if(url==='/next')return{ok:true,json:async()=>({audio:'audio/old.wav',id:'old',visemes:[]})};
      if(String(url).startsWith('/done?'))reports.push(new URL(url,'http://localhost').searchParams.get('state'));
      return{ok:true,json:async()=>({})};
    };
    // The click starts polling without waiting for the pending play promise.
    const button={};
    const active=connectSpeech(voice,button,{greet(){},interrupt(){}},{state:'Listening'});
    await button.onclick();
    for(let i=0;!playStarted&&i<10;i++)await new Promise(resolve=>setImmediate(resolve));
    assert.equal(playStarted,true);
    active.stop();
    resolvePlay();
    await new Promise(resolve=>setImmediate(resolve));
    assert.equal(voice.paused,true);
    assert.equal(reports.includes('playing'),false);
    assert.equal(reports.includes('failed'),true);
    assert.ok(scheduled>=1,'polling must continue after an interrupted play');
  }finally{Object.assign(globalThis,original);}
});

test('completed speech clears timed mouth cues and cannot finish again after interruption', async()=>{
  const original={fetch:globalThis.fetch,setTimeout:globalThis.setTimeout,addEventListener:globalThis.addEventListener,AudioContext:globalThis.AudioContext};
  const reports=[];
  const voice={paused:true,addEventListener(){},pause(){this.paused=true;},async play(){this.paused=false;}};
  try{
    globalThis.addEventListener=()=>{};
    globalThis.setTimeout=()=>0;
    globalThis.AudioContext=class{
      currentTime=0;sampleRate=48000;destination={};state='running';
      async resume(){}
      createAnalyser(){return{fftSize:1024,frequencyBinCount:512,connect(){},getFloatTimeDomainData(a){a.fill(0);},getByteFrequencyData(a){a.fill(0);}};}
      createMediaElementSource(){return{connect(){}};}
    };
    globalThis.fetch=async url=>{
      if(url==='/next')return{ok:true,json:async()=>({audio:'audio/test.wav',id:'test',visemes:[{start:0,end:1,name:'aa'}]})};
      if(String(url).startsWith('/done?'))reports.push(new URL(url,'http://localhost').searchParams.get('state'));
      return{ok:true,json:async()=>({})};
    };
    const button={};
    const speech=connectSpeech(voice,button,{greet(){},interrupt(){}},{state:'Listening'});
    await button.onclick();
    for(let i=0;!reports.includes('playing')&&i<10;i++)await new Promise(resolve=>setImmediate(resolve));
    assert.equal(speech.diagnostics().mode,'provider-timestamps');
    voice.onended();
    assert.equal(speech.diagnostics().mode,'audio-envelope-formant-fallback');
    speech.stop();
    voice.onended();
    await new Promise(resolve=>setImmediate(resolve));
    assert.deepEqual(reports,['playing','finished']);
  }finally{Object.assign(globalThis,original);}
});
