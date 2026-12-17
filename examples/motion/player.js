'use strict';
const copy = {
  zh: {
    showcase: '力感知回放', replay: '动作示例', compare: '指标对比', synthetic: '合成演示', illustration: '动作示意 · 非姿态识别',
    recording: '官网录制回放', contact: '接触', free: '未接触', pointForce: '单测点力',
    tasks: ['抓取与搬运', '旋拧与按压', '压与推', '转动与倾倒', '插合与分离'],
    fingers: ['拇指', '食指', '中指', '无名指', '小指'],
    hint: '悬停指尖联动查看，点击视图放大',
    views: ['双目 RGB', '腕部肌电', '五指接触与 1D 力', '指尖 4D 力感知', '五指 3D 力', '手表面 4D 力感知'],
    details: ['', 'EMG', '单指力 0–14 N', '474 个传感器原始测点', '1 N = 10 mm', 'MANO 手表面测力点'],
    repeat: '循环当前任务', back: '上一帧', forward: '下一帧', enlarge: '放大', collapse: '返回总览',
    mediaError: '无法加载官网录制片段。请用支持 WebM 的浏览器打开完整示例或单文件版本。',
    poses: ['静止', '轻握', '放松', '缓慢转腕'],
    captions: ['保持手腕静止，观察肌电和角速度的基线。', '手指收拢，肌电增强，手腕保持稳定。', '松开手指，肌电回落至静止水平。', '手腕往返转动，角速度出现两个峰值。'],
    emg: '肌电 RMS', gyro: '角速度 RMS', units: 'RMS · 原始码值',
    session: '腕部信号回放', raw: '多通道肌电', activity: '通道强度', channel: '选择肌电通道', closeup: '局部波形', toggle: '点击图例切换对比动作',
    rotation: '阶段角速度模长', summary: '动作信号对比', heat: '肌电强度 · 100 ms', profile: '各通道肌电分布', align: '动作起点对齐',
    method: '每阶段 2.5 秒，含 5,000 个肌电样本和 500 个 IMU 样本。肌电逐通道去均值，角速度取三轴模长。点击动作可回放，悬停热力图可查看窗口值。',
    note: '点击波形或圆环选择通道，拖动时间轴定位', seek: '回放位置', play: '播放', pause: '暂停',
    reset: '从头播放', speed: '播放速度', full: '全屏', exit: '退出全屏', lang: 'Switch to English'
  },
  en: {
    showcase: 'Force replay', replay: 'Motion demo', compare: 'Compare', synthetic: 'Synthetic demo', illustration: 'Illustration only · No pose inference',
    recording: 'Website replay', contact: 'Contact', free: 'No contact', pointForce: 'Point force',
    tasks: ['Grasp & move', 'Twist & press', 'Press & push', 'Turn & pour', 'Plug & unplug'],
    fingers: ['Thumb', 'Index', 'Middle', 'Ring', 'Little'],
    hint: 'Hover a fingertip to trace it. Click a view to enlarge.',
    views: ['Stereo RGB', 'Wrist EMG', 'Finger contact & 1D force', '4D fingertip forces', '3D finger forces', '4D hand surface forces'],
    details: ['', 'EMG', '0–14 N per finger', '474 sensor points', '1 N = 10 mm', 'MANO'],
    repeat: 'Loop current task', back: 'Previous frame', forward: 'Next frame', enlarge: 'Enlarge', collapse: 'Overview',
    mediaError: 'Open the full example or standalone file in a browser that supports WebM.',
    poses: ['Rest', 'Grip', 'Relax', 'Rotate'],
    captions: ['Keep the wrist still to establish a baseline.', 'Curl the fingers. EMG rises while the wrist stays still.', 'Release the grip. EMG returns to baseline.', 'Turn the wrist and back. Gyro speed peaks twice.'],
    emg: 'EMG RMS', gyro: 'Gyro RMS', units: 'RMS · Raw counts',
    session: 'Wrist signals', raw: 'Multichannel EMG', activity: 'Channel activity', channel: 'Select channel', closeup: 'Detail', toggle: 'Toggle this movement',
    rotation: 'Gyro magnitude', summary: 'Movement comparison', heat: 'EMG activity · 100 ms', profile: 'EMG by channel', align: 'Aligned by onset',
    method: 'Each 2.5 s phase includes 5,000 EMG and 500 IMU samples. EMG is centered by channel. Gyro uses vector magnitude. Select a phase to replay or hover over the heatmap to inspect a window.',
    note: 'Select a trace or sector to inspect a channel. Drag the timeline to seek.', seek: 'Playback position', play: 'Play', pause: 'Pause',
    reset: 'Restart playback', speed: 'Playback speed', full: 'Full screen', exit: 'Exit full screen', lang: '切换为中文'
  }
};
const $ = selector => document.querySelector(selector);
for(const locale of ['zh','en']) Object.assign(copy[locale], usbCopy[locale]);
const force = forcePlayer($('#force'));
const hand = handRenderer($('#hand'));
const seek = $('#seek');
const samples = motionSamples(demo);
const total = 10000;
const phaseMs = total / demo.phases.length;
const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
let language = document.documentElement.lang === 'en' ? 'en' : 'zh';
let playing = false, position = 3250, previous = 0, frame = 0, active = -1;
const buttons = demo.phases.map((_, index) => {
  const button = document.createElement('button');
  button.onclick = () => {
    playback(false);
    showReport(false);
    jump((index + .5) * phaseMs);
  };
  $('.phases').append(button);
  return button;
});
function label(id, text) {
  $(id).title = text;
  $(id).setAttribute('aria-label', text);
}
function timestamp(ms) {
  return (ms/1000).toFixed(2).padStart(5,'0') + ' s';
}
const lab = signalLab(samples, i => buttons[i].click(), ms => {
  if (!samples.running) { playback(false); jump(ms); }
});
const usb = usbPlayer(samples, ms => {
  playback(false);
  active=-1;
  position=ms;
  lab.update(ms);
  render();
});
function metric(value) {
  if(value==null) return '—';
  return value.toFixed(value>=1000?1:3);
}
function render() {
  const i = Math.min(3, Math.floor(position/phaseMs));
  const text = copy[language];
  if (i !== active) {
    active = i;
    $('#pose').textContent = text.poses[i];
    $('#caption').textContent = (samples.device?text.cues:text.captions)[i];
    $('#emg').textContent = metric(samples.phases[i].emg_rms);
    $('#gyro').textContent = metric(samples.phases[i].gyro_rms);
    buttons.forEach((button, j) => button.setAttribute('aria-pressed', j===i));
  }
  buttons.forEach((button,j)=>{ button.disabled=!!samples.running || !samples.phases[j].samples.emg; });
  seek.max=samples.duration;
  seek.value = position;
  seek.setAttribute('aria-valuetext', text.poses[i] + ' ' + timestamp(position));
  $('#cursor').style.left = (position/total*100)+'%';
  $('#now').textContent = timestamp(position);
  $('#duration').textContent = timestamp(samples.running?total:samples.duration);
  if(samples.running && samples.device && position>0) {
    $('#pose').textContent = text.poses[i]+' · '+((phaseMs*(i+1)-position)/1000).toFixed(1)+' s';
    $('.note').textContent = text.info;
  } else $('.note').textContent = text.note;
  if (!$('#scene').hidden && !$('#motion').hidden) {
    hand.draw(position/phaseMs);
    lab.animate(position);
  }
}
function tick(now) {
  if (previous && now-previous >= 1000/36) {
    position = (position + (now-previous)*Number($('#speed').value)) % samples.duration;
    previous = now;
    render();
  } else if (!previous) previous = now;
  frame = requestAnimationFrame(tick);
}
function playback(run) {
  cancelAnimationFrame(frame);
  playing = run;
  previous = 0;
  $('#symbol').setAttribute('d', run ? 'M5 4h5v16H5zM14 4h5v16h-5z' : 'M6 3l15 9-15 9z');
  label('#play', run ? copy[language].pause : copy[language].play);
  if (run) frame = requestAnimationFrame(tick);
}
function jump(ms) {
  previous = 0;
  position = Math.min(samples.duration-.01, Math.max(ms, 0));
  render();
}
function resize() {
  if ($('#motion').hidden) return;
  hand.resize();
  lab.resize();
  render();
}
function showReport(report) {
  force.pause();
  $('#force').hidden = true;
  $('#motion').hidden = false;
  $('#showcase').setAttribute('aria-pressed',false);
  $('#scene').hidden = report;
  $('#report').hidden = !report;
  $('#compare').setAttribute('aria-pressed', report);
  $('#replay').setAttribute('aria-pressed', !report);
  $('.controls').hidden = report;
  usb.status();
  if (report) playback(false);
  resize();
}
function fullscreenLabel() {
  const text = copy[language];
  label('#full', document.fullscreenElement ? text.exit : text.full);
}
function translate() {
  const text = copy[language];
  document.documentElement.lang = language === 'en' ? 'en' : 'zh-CN';
  document.querySelectorAll('[data-text]').forEach(el => el.textContent = text[el.dataset.text]);
  $('#lang').textContent = language === 'en' ? '中文' : 'EN';
  for (const key of ['seek', 'reset', 'speed', 'lang']) label('#'+key, text[key]);
  buttons.forEach((button, i) => button.innerHTML = '<b>0'+(i+1)+'</b>'+text.poses[i]);
  active = -1;
  fullscreenLabel();
  lab.translate(text);
  usb.translate(text);
  force.translate(text);
  playback(playing);
  resize();
}
seek.max = total;
seek.oninput = () => { playback(false); jump(Number(seek.value)); };
seek.onpointerdown = () => playback(false);
$('#duration').textContent = timestamp(total);
$('#play').onclick = () => { showReport(false); playback(!playing); };
$('#reset').onclick = () => { showReport(false); jump(0); playback(true); };
$('#compare').onclick = () => showReport(true);
$('#replay').onclick = () => { showReport(false); playback(!reduced && !samples.running && !samples.device); };
$('#showcase').onclick = () => {
  if (!$('#force').hidden) return;
  playback(false);
  $('#motion').hidden = true;
  $('#force').hidden = false;
  for (const button of document.querySelectorAll('nav button')) {
    button.setAttribute('aria-pressed', button.id==='showcase');
  }
  force.draw();
  if (!reduced) force.play();
};
$('#lang').onclick = () => { language = language==='zh' ? 'en' : 'zh'; translate(); };
$('#full').hidden = !document.fullscreenEnabled;
$('#full').onclick = () => document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen();
document.onfullscreenchange = fullscreenLabel;
document.onvisibilitychange = () => { previous = 0; };
document.onkeydown = event => {
  if (event.altKey || event.ctrlKey || event.metaKey || event.target.matches('select')) return;
  if (event.target.matches('button') && event.code === 'Space') return;
  if (event.target.matches('input') && event.code !== 'Space') return;
  if (!$('#force').hidden) return force.keydown(event);
  if (samples.running || $('#connect').open) return;
  if (!$('#report').hidden) return;
  if (event.code === 'Space') { event.preventDefault(); $('#play').click(); }
  if (event.key === 'ArrowLeft' || event.key === 'ArrowRight') {
    event.preventDefault();
    playback(false);
    jump(position + (event.key==='ArrowLeft' ? -100 : 100));
  }
};
translate();
if (usb.enabled) showReport(false);
else if (!reduced) force.play();
const observer = new ResizeObserver(resize);
for (const canvas of document.querySelectorAll('#motion canvas')) observer.observe(canvas.parentElement);
