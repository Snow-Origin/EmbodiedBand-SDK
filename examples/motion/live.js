'use strict';

const usbCopy = {
  zh: {
    usb:'连接手环', stop:'停止采集', close:'关闭', scan:'刷新串口', start:'开始采集',
    guide:'用数据线连接已开机的有线模式手环，关闭占用串口的 Viewer。按提示完成四个动作，每个 2.5 秒。采样仅在本机内存中保留。',
    launch:'实机需要本地 SDK。双击 examples/motion/Live.cmd，或在 SDK 根目录运行下面的命令，在新页面中连接。',
    continuous:'连续演示，每 10 秒开始新一轮', empty:'未发现串口', choose:'选择手环串口',
    waiting:'正在连接…', busy:'串口正在使用', stream:'采集失败或断流，请检查端口、有线模式及占用情况',
    live:'USB 实时', signal:'腕部信号', review:'实机回看', interrupted:'已停止 · 本轮未完成', gap:'缺口或拒收', rate:'偏离 2000 Hz',
    cues:['保持静止，手腕自然放松。','轻轻握拳，尽量保持手腕稳定。','松开手指，保持放松。','缓慢转动手腕，再转回来。'],
    info:'按设备时间分段，手部动画只提示动作。图中数值为原始码值。'
  },
  en: {
    usb:'Connect USB', stop:'Stop', close:'Close', scan:'Refresh', start:'Start capture',
    guide:'Connect a powered band in wired mode. Close the Viewer first. Follow four prompts, 2.5 s each. Samples stay in local memory.',
    launch:'Start the local SDK with examples/motion/Live.cmd or run this command from the SDK root. Connect in the new page.',
    continuous:'Repeat every 10 s, replacing the previous round', empty:'No serial ports', choose:'Select a USB port',
    waiting:'Connecting…', busy:'Port in use', stream:'Stream unavailable. Check USB mode, port and other clients.',
    live:'USB live', signal:'Wrist signals', review:'Band replay', interrupted:'Stopped · incomplete round', gap:'Gaps or rejects', rate:'Off 2000 Hz',
    cues:['Rest your wrist.','Grip gently and keep the wrist still.','Relax your fingers.','Rotate the wrist slowly and return.'],
    info:'Phases use device time. The hand shows prompts only. Values are raw counts.'
  }
};

function usbPlayer(data, refresh) {
  const enabled=document.body.dataset.usb==='enabled';
  const get=id=>document.getElementById(id);
  let controller, words, state='', warning=0;
  get('launch').hidden=enabled;
  get('choosePort').hidden=get('start').hidden=!enabled;
  get('close').onclick=()=>get('connect').close();
  get('port').onchange=()=>{ get('start').disabled=!get('port').value; };
  get('scan').onclick=async()=>{
    get('start').disabled=true;
    get('port').replaceChildren();
    try {
      const response=await fetch('ports',{cache:'no-store'});
      if (!response.ok) throw Error();
      const ports=await response.json();
      get('port').add(new Option(ports.length?words.choose:words.empty,''));
      for(const port of ports) get('port').add(new Option(port,port));
    } catch { get('port').add(new Option(words.stream,'')); }
  };
  function status() {
    const running=data.running;
    get('usb').textContent=running?words.stop:words.usb;
    get('usb').classList.toggle('recording',!!running);
    get('offline').hidden=!data.device || running;
    get('source').textContent=data.device?(running && !state?words.live:words.review):words.synthetic;
    get('emgRate').textContent='16 CH / '+(data.emgHz||'—')+' Hz';
    get('imuRate').textContent='IMU / '+(data.imuHz||'—')+' Hz';
    const off=data.device && data.emgHz && Math.abs(data.emgHz-2000)>40;
    const msg=[words[state], warning?words.gap+' '+warning:'',off?words.rate:''].filter(Boolean);
    get('quality').classList.toggle('warn',!!msg.length);
    get('quality').textContent=msg.join(' · ') || (data.device
      ? 'EMG '+data.emgHz+' Hz · IMU '+data.imuHz+' Hz · '+data.times.length+' / '+data.gyro.length
      : 'EMG 2000 Hz · IMU 200 Hz');
    get('method').textContent=data.device?words.info:words.method;
    get('labName').textContent=get('report').hidden?(running?words.signal:words.session):words.summary;
    if(running && data.device && !state && !get('report').hidden) {
      const phase=Math.floor((data.duration-1)/2500);
      get('labName').textContent=words.poses[phase]+' · '+((2500*(phase+1)-data.duration)/1000).toFixed(1)+' s';
    }
    for (const id of ['play','speed','reset','seek','inspect']) get(id).disabled=!!running;
    get('showcase').disabled=!!running;
  }
  function stop() { controller?.abort(); }
  get('usb').onclick=()=>{
    if(data.running) return stop();
    get('connect').showModal();
    if(enabled) get('scan').click();
  };
  get('offline').onclick=()=>{
    data.synthetic();
    data.device=false;
    state=''; warning=0;
    status();
    refresh(3250);
  };
  get('start').onclick=async()=>{
    const port=get('port').value;
    if(!port || !enabled || data.running) return;
    get('connect').close();
    controller=new AbortController();
    state='waiting'; warning=0;
    data.running=true;
    status();
    refresh(0);
    let started=false,done=false;
    try {
      const response=await fetch('stream',{method:'POST',headers:{'Content-Type':'application/json'},
        body:JSON.stringify({port,repeat:get('continuous').checked}),signal:controller.signal});
      if (!response.ok) throw Error(response.status===409?'busy':'stream');
      const reader=response.body.pipeThrough(new TextDecoderStream()).getReader();
      let buffer='';
      while(true) {
        const part=await reader.read();
        if(part.done) break;
        buffer+=part.value;
        const lines=buffer.split('\n');
        buffer=lines.pop();
        for (const line of lines) {
          const frame=JSON.parse(line);
          if (frame.error) throw Error('stream');
          if (frame.done) { done=true; break; }
          data.append(frame);
          started=data.device=true;
          state='';
          warning=frame.gaps+frame.rejected;
          status();
          refresh(data.duration-.01);
        }
        if(done) break;
      }
      if(!done) throw Error('stream');
    } catch(error) {
      state=controller.signal.aborted?(started && data.duration<10000?'interrupted':'')
        : (error.message==='busy'?'busy':'stream');
    } finally {
      controller.abort();
      data.running=false;
      status();
      refresh(started?data.duration-.01:0);
    }
  };
  window.addEventListener('pagehide',stop);
  return {enabled, status, translate(text) { words=text; status(); }};
}
