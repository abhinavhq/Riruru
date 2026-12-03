/** Draw the actual decoded samples and allow pointer seeking. */
export async function drawWaveform(canvas, blob, player) {
  const context = new AudioContext();
  let buffer;
  try { buffer = await context.decodeAudioData(await blob.arrayBuffer()); }
  finally { await context.close(); }
  const samples = buffer.getChannelData(0), ctx = canvas.getContext('2d');
  canvas.width=512; canvas.height=52;
  const step=Math.max(1,Math.ceil(samples.length/canvas.width));
  ctx.fillStyle='#281c24';ctx.fillRect(0,0,canvas.width,canvas.height);
  ctx.strokeStyle='#df9bb4';ctx.beginPath();
  for(let x=0;x<canvas.width;x++){
    let low=0,high=0;
    for(let i=x*step;i<Math.min(samples.length,(x+1)*step);i++){
      low=Math.min(low,samples[i]);high=Math.max(high,samples[i]);
    }
    ctx.moveTo(x,26-high*25);ctx.lineTo(x,26-low*25+1);
  }
  ctx.stroke();canvas.hidden=false;
  canvas.onclick=e=>{
    const rect=canvas.getBoundingClientRect();
    if(Number.isFinite(player.duration))player.currentTime=player.duration*Math.max(0,Math.min(1,(e.clientX-rect.left)/rect.width));
  };
}
