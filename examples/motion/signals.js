'use strict';

// The horizontal axis always uses elapsed milliseconds, never sample indices.
function signalLab(data, selectPhase, seekTime) {
  const get = selector => document.querySelector(selector);
  const {emg, times, windows, envelope} = data;
  const phaseSize = 2500;
  const colors = ['#78aaff','#5fe4c6','#c1a0ff','#ffab77'];
  const mint = colors[1], orange = colors[3], gray = '#95a4b3';
  const visible = new Set([0,1,2,3]);
  function lowerBound(array, value) {
    let a=0,b=array.length;
    while (a<b) {
      const mid=(a+b)>>1;
      if(array[mid]<value) a=mid+1;
      else b=mid;
    }
    return a;
  }
  function format(value) {
    return Number.isFinite(value) ? value.toFixed(3) : '—';
  }
  const ch = i => 'CH '+String(i+1).padStart(2,'0');
  let channel = 1, time = 0, block = 37, labels;
  const selector = get('#channel');
  emg.forEach((_,i) => selector.add(new Option(ch(i),i)));
  selector.onchange = () => choose(Number(selector.value));
  function choose(value) {
    channel = value;
    selector.value = value;
    get('#traceName').textContent = ch(channel)+' · '+labels.closeup;
    get('#comparisonTitle').textContent = ch(channel)+' · '+labels.align;
    resize();
  }
  function plot(canvas) {
    const w = canvas.clientWidth, h = canvas.clientHeight;
    const scale = Math.min(2,devicePixelRatio);
    const ctx = canvas.getContext('2d');
    if (canvas.width!==Math.round(w*scale) || canvas.height!==Math.round(h*scale)) {
      canvas.width = w*scale;
      canvas.height = h*scale;
    }
    ctx.setTransform(scale,0,0,scale,0,0);
    ctx.clearRect(0,0,w,h);
    ctx.font = '11px Consolas, monospace';
    ctx.textBaseline = 'middle';
    function label(text,x,y,color=gray,align='left') {
      ctx.fillStyle=color;
      ctx.textAlign=align;
      ctx.fillText(text,x,y);
    }
    function line(points,color,weight=1,base=null) {
      if (!points.length) return;
      ctx.beginPath();
      for (const [x,y] of points) ctx.lineTo(x,y);
      ctx.lineWidth=weight;
      ctx.strokeStyle=color;
      ctx.stroke();
      if (base!==null) {
        ctx.lineTo(points.at(-1)[0],base);
        ctx.lineTo(points[0][0],base);
        ctx.fillStyle=color+'1c';
        ctx.fill();
      }
    }
    function grid(left=0, bottom=h, cols=5, rows=4) {
      ctx.fillStyle='#ffffff0f';
      for(let i=0;i<cols;i++) ctx.fillRect(left+(w-left)*i/cols,0,1,bottom);
      for(let i=1;i<=rows;i++) ctx.fillRect(left,bottom*i/rows,w-left,1);
    }
    return {w,h,ctx,label,line,grid};
  }
  function traces(ms) {
    const {w,h,ctx,label,line,grid}=plot(get('#raw'));
    const dy=(h-20)/16, left=30;
    const start=Math.max(0,Math.min(data.duration-1000,ms-500));
    const from=lowerBound(times,start),to=lowerBound(times,start+1000);
    // Center each trace for display; keep raw signed ADC counts for the detail plot.
    const means=emg.map(row=>{
      let sum=0;
      for(let j=from;j<to;j++) sum+=row[j];
      return sum/Math.max(1,to-from);
    });
    let peak=1;
    emg.forEach((row,i)=>{
      for(let j=from;j<to;j++) peak=Math.max(peak,Math.abs(row[j]-means[i]));
    });
    grid(left,h-20,4,16);
    ctx.fillStyle='#65f5da14';
    ctx.fillRect(0,channel*dy,w,dy);
    emg.forEach((row,i) => {
      const y=(i+.5)*dy;
      const selected=i===channel;
      const color=selected?'#e7ffff':'hsl('+(166+i*3.4)+' 78% 68%)';
      label(ch(i).slice(-2),5,y,selected?mint:gray);
      ctx.beginPath();
      for(let j=from;j<to;j++) {
        const x=left+(w-left)*(times[j]-start)/1000;
        const v=y-(row[j]-means[i])*dy*.5/peak;
        if (j>from && times[j]-times[j-1]>2) ctx.moveTo(x,v);
        else ctx.lineTo(x,v);
      }
      ctx.strokeStyle=color;
      ctx.lineWidth=selected?1.3:.85;
      ctx.stroke();
    });
    const x=left+(w-left)*(ms-start)/1000;
    line([[x,0],[x,h-18]],'#ffffffa8');
    for (let i=0;i<=4;i++) label(((start+i*250)/1000).toFixed(2)+'s',
      left+(w-left)*i/4,h-8,gray,i===4?'right':i?'center':'left');
  }
  function wheel(row) {
    const {w,h,ctx,label}=plot(get('#ring'));
    const r=Math.min(w,h)*.39;
    ctx.translate(w/2,h/2);
    const step=Math.PI/8;
    row.forEach((v,i) => {
      const a=i*step-Math.PI/2, active=i===channel;
      const level=Math.round(v/data.limit*14);
      for(let j=0;j<14;j++) {
        ctx.beginPath();
        ctx.arc(0,0,r*(.44+.041*j),a-step*.42,a+step*.42);
        ctx.lineWidth=Math.max(1,r*.033);
        ctx.strokeStyle=j<level?(active?'#e4fffd':'hsl('+(211-j*4.2)+' 80% 63%)'):'#26313b';
        ctx.stroke();
      }
      label(ch(i).slice(-2),Math.cos(a)*r*1.15,Math.sin(a)*r*1.15,active?'white':gray,'center');
    });
    label(ch(channel),0,-10,mint,'center');
    ctx.font=Math.max(13,r*.19)+'px Consolas, monospace';
    label(row[channel].toFixed(1),0,9,'white','center');
  }
  function snippet(ms) {
    const {w,h,line,grid,label}=plot(get('#trace'));
    const start=Math.max(0,Math.min(data.duration-100,ms-50));
    const from=lowerBound(times,start),to=lowerBound(times,start+100);
    const row=emg[channel].slice(from,to);
    if(!row.length) return;
    const lo=Math.min(...row), hi=Math.max(...row);
    const left=58;
    grid(left);
    label(hi,0,9);
    label(lo,0,h-10);
    line(row.map((v,i)=>[left+(w-left)*(times[from+i]-start)/100,
      h*.5-(v-(hi+lo)*.5)/Math.max(1,hi-lo)*h*.88]),mint,1.25);
  }
  function rotation(ms) {
    const {w,h,line,label,grid}=plot(get('#rotation'));
    const start=Math.min(3,Math.floor(ms/phaseSize))*phaseSize;
    const from=lowerBound(data.gyroTimes,start),to=lowerBound(data.gyroTimes,start+phaseSize);
    const slice=data.gyro.slice(from,to);
    const max=Math.max(1,...slice);
    grid(42,h-14);
    label(Math.ceil(max),1,8);
    label('0',3,h-14);
    const x=42+(w-42)*(ms-start)/phaseSize;
    line(slice.map((v,i)=>[42+(w-42)*(data.gyroTimes[from+i]-start)/phaseSize,h-14-(h-23)*v/max]),orange,1.4,h-14);
    line([[x,0],[x,h-12]],'#ffffff99');
  }
  function series(start,end,draw) {
    const from=lowerBound(data.gyroTimes,start),to=lowerBound(data.gyroTimes,end);
    draw(envelope.slice(start/100,end/100),i=>(i+.5)*100/(end-start),data.limit,mint);
    draw(data.gyro.slice(from,to),i=>(data.gyroTimes[from+i]-start)/(end-start),data.gyroMax,orange);
  }
  function overview() {
    const {w,h,ctx,grid,line}=plot(get('#waves'));
    grid(0,h,20,2);
    for(let i=1;i<4;i++) { ctx.fillStyle='#ffffff20'; ctx.fillRect(w*i/4,0,1,h); }
    series(0,10000,(row,x,max,color)=>{
      line(row.map((v,i)=>[x(i)*w,h-5-(h-10)*v/max]),color,1.6,h-5);
    });
  }
  function animate(ms) {
    time=ms;
    if(get('#scene').hidden || get('#motion').hidden) return;
    if (!windows.length) return;
    traces(ms);
    wheel(windows[Math.min(windows.length-1,Math.floor(ms/100))]);
    snippet(ms);
    rotation(ms);
  }
  get('#raw').onclick=e=>{
    const i=Math.floor(e.offsetY/(e.target.clientHeight-20)*16);
    if (i<16) choose(i);
  };
  function radial(e) {
    const a=Math.atan2(e.offsetY-e.target.clientHeight/2,e.offsetX-e.target.clientWidth/2);
    choose((Math.round(a*8/Math.PI)+20)%16);
  }
  get('#ring').onclick=get('#profile').onclick=radial;
  get('#rotation').onclick=e=>{
    const offset=Math.max(0,(e.offsetX-42)/(e.target.clientWidth-42));
    seekTime((Math.min(3,Math.floor(time/phaseSize))+offset)*phaseSize);
  };

  // Comparison uses a common scale across all four phases, separately for each signal.
  const cards=data.phases.map((_,i)=>{
    const card=document.createElement('button');
    card.style.setProperty('--tone',colors[i]);
    card.innerHTML='<div class="cardHead"><b></b><small></small><span>↗</span></div>'
      +'<div class="metrics"><div class="emg">EMG RMS<strong></strong></div>'
      +'<div class="gyro">GYRO RMS<strong></strong></div></div>'
      +'<div class="chart"><canvas></canvas></div>';
    card.querySelector('small').textContent=(i*2.5).toFixed(1)+' – '+((i+1)*2.5).toFixed(1)+' s';
    card.onclick=()=>selectPhase(i);
    get('#cards').append(card);
    return card;
  });
  function drawCards() {
    cards.forEach((card,i)=>{
      const {w,h,line,grid}=plot(card.querySelector('canvas'));
      grid(0,h,5,2);
      const phase=data.phases[i];
      card.disabled=!phase.samples.emg || data.running;
      card.querySelector('.emg strong').textContent=format(phase.emg_rms);
      card.querySelector('.gyro strong').textContent=format(phase.gyro_rms);
      series(i*phaseSize,(i+1)*phaseSize,(row,x,max,color)=>{
        line(row.map((v,j)=>[w*x(j),h-3-v/max*(h-6)]),color,1.6,h-3);
      });
    });
  }
  const heat=get('#heat');
  const palette=['#15213a','#21355a','#245090','#2075b9','#168fae','#12b0b1','#29caa6','#88e9a0','#e7e98f','#ffb66d','#ff7659'];
  function matrix() {
    const {w,h,ctx,label}=plot(heat);
    const dx=(w-32)/100,dy=(h-23)/16;
    windows.forEach((row,i)=>row.forEach((v,j)=>{
      ctx.fillStyle=palette[Math.min(10,Math.floor(Math.sqrt(v/data.limit)*11))];
      ctx.fillRect(32+i*dx,j*dy,Math.max(1,dx-.7),dy-1);
    }));
    emg.forEach((_,i)=>{
      if(dy>=10 || i%2===0) label(ch(i).slice(-2),6,(i+.5)*dy,i===channel?'white':gray);
    });
    labels.poses.forEach((pose,i)=>{
      const x=32+(w-32)*i/4;
      ctx.fillStyle='#10141a';
      ctx.fillRect(x-1.5,0,3,h-23);
      label(pose,x+(w-32)/8,h-9,colors[i],'center');
    });
    if (!windows.length) { get('#inspect').textContent='—'; return; }
    block=Math.min(block,windows.length-1);
    ctx.strokeStyle='#ffffffa0';
    ctx.strokeRect(32,channel*dy,w-33,dy);
    ctx.strokeStyle='white';
    ctx.strokeRect(32+dx*block,.5,dx,h-24);
    get('#inspect').textContent=ch(channel)+'   /   '+(block*.1).toFixed(1)+' – '+((block+1)*.1).toFixed(1)+' s   /   '+windows[block][channel].toFixed(2)+' RMS   ↗';
  }
  function readCell(e) {
    const i=Math.floor((e.offsetX-32)/(heat.clientWidth-32)*100);
    const j=Math.floor(e.offsetY/(heat.clientHeight-23)*16);
    if (i<0 || i>=windows.length || j<0 || j>=16) return;
    if (i===block && j===channel) return;
    block=i;
    choose(j);
  }
  heat.onpointermove=e=>{ if(e.pointerType==='mouse') readCell(e); };
  heat.onclick=readCell;
  get('#inspect').onclick=()=>{
    if (data.running || !windows.length) return;
    selectPhase(Math.floor(block/25));
    seekTime(100*block+50);
  };
  function profile() {
    const {w,h,ctx,label,line}=plot(get('#profile'));
    const r=Math.min(w,h)*.408;
    const max=Math.ceil(Math.max(1,...Array.from(visible,i=>Math.max(...(data.phaseRows[i] || [0])))));
    get('#radarScale').textContent='0 – '+max+' RMS';
    ctx.translate(w/2,h/2);
    const xy=(i,d)=>[Math.sin(i*Math.PI/8)*d,-Math.cos(i*Math.PI/8)*d];
    for (let j=1;j<6;j++) line(Array.from({length:17},(_,i)=>xy(i,r*j/5)),'#30414f');
    emg.forEach((_,i)=>{
      line([[0,0],xy(i,r)],i===channel?'white':'#2c3944');
      label(ch(i).slice(-2),...xy(i,r+13),i===channel?'white':gray,'center');
    });
    for(const i of [1,3,0,2]) {
      if(!visible.has(i) || !data.phaseRows[i]) continue;
      const pts=data.phaseRows[i].map((v,j)=>xy(j,v/max*r));
      line([...pts,pts[0]],colors[i],1.7);
      ctx.fillStyle=colors[i]+'1d';
      ctx.fill();
      ctx.fillStyle=colors[i];
      pts.forEach(([x,y],j)=>{ ctx.beginPath(); ctx.arc(x,y,j===channel?4:2,0,Math.PI*2); ctx.fill(); });
    }
  }
  function overlay() {
    const {w,h,line,label,grid}=plot(get('#overlay'));
    const plotH=h-20;
    const max=Math.ceil(Math.max(1,...windows.map((row,i)=>visible.has(Math.floor(i/25))?row[channel]:0))*1.05);
    grid(30,plotH,5,3);
    for(let i=0;i<=3;i++) label(+(max*i/3).toFixed(1),2,Math.max(7,plotH*(1-i/3)));
    for(let i=0;i<=5;i++) label((i*.5).toFixed(1)+'s',30+(w-32)*i/5,h-7,gray,i===5?'right':'center');
    data.phaseRows.forEach((_,i)=>{
      if(!visible.has(i)) return;
      const row=windows.slice(25*i,25*i+25);
      line(row.map((v,j)=>[30+(w-30)*(j+.5)/25,plotH*(1-v[channel]/max)]),colors[i],1.7);
    });
    const x=30+(w-30)*(block%25+.5)/25;
    line([[x,0],[x,plotH]],'#ffffff80');
  }
  function resize() {
    if (get('#motion').hidden) return;
    if (!get('#scene').hidden) { overview(); animate(time); }
    else {
      get('#ceiling').textContent=data.limit;
      drawCards(); matrix(); profile(); overlay();
      get('#legend').querySelectorAll('button').forEach((key,i)=>{
        key.textContent=labels.poses[i]+' · '+(data.phaseRows[i]?.[channel].toFixed(2) ?? '—');
        key.setAttribute('aria-pressed',visible.has(i));
      });
    }
  }
  function translate(text) {
    labels=text;
    get('#inspect').title=text.replay;
    selector.setAttribute('aria-label',text.channel);

    get('#legend').replaceChildren();
    cards.forEach((card,i)=>{
      card.querySelector('b').textContent=text.poses[i];
      card.title=text.poses[i]+' · '+text.replay;
      const key=document.createElement('button');
      key.style.setProperty('--tone',colors[i]);
      key.title=text.toggle;
      key.onclick=()=>{
        if (!visible.has(i)) visible.add(i);
        else if(visible.size>1) visible.delete(i);
        else cards.forEach((_,j)=>visible.add(j));
        resize();
      };
      get('#legend').append(key);
    });
    choose(channel);
  }
  function update(ms) {
    time=ms;
    if (data.running) block=Math.max(0,windows.length-1);
    resize();
  }
  return {animate,resize,translate,update};
}
