'use strict';

// The public S01 film has a fixed 1920 × 1080 layout from 00:24 through 00:48.
// Copy all six regions from one decoded frame. No SDK force inference is involved.
function forcePlayer(root) {
  const get = selector => root.querySelector(selector);
  const film = get('#film'), seek = get('#filmSeek'), run = get('#run');
  const fps = 30, frames = 720;
  const starts = [0, 180, 300, 420, 570];
  const regions = [
    ['rgb', '', 26, 86, 796, 296],
    ['signal', '', 26, 441, 796, 206],
    ['magnitude', 'V1', 28, 710, 792, 340],
    ['map', 'V4', 850, 124, 1044, 292],
    ['vectors', 'V2', 850, 522, 458, 495],
    ['surface', 'V3', 1328, 522, 566, 530]
  ];
  // Pixel coordinates of the five fixed finger labels in each recorded view.
  const fingers = {
    magnitude: [33,97,162,227,292].map(y => [4,y-29,784,59]),
    map: [86,302,526,742,968].map(x => [x-76,5,152,274]),
    vectors: [85,157,229,301,373].map(x => [x-34,82,68,397]),
    surface: [[487,384],[346,143],[237,121],[148,167],[58,270]].map(([x,y]) => [x-44,y-58,88,116])
  };
  let text, chapter = 0, repeat = false, zoom = null, handle = 0, finger = -1;
  const chapters = starts.map((start,i) => {
    const button = document.createElement('button');
    button.innerHTML = '<span></span><time></time>';
    button.querySelector('time').textContent = clock(start);
    button.onclick = () => {
      jump(start);
      play();
    };
    get('#chapters').append(button);
    if (i) {
      const mark = document.createElement('i');
      mark.style.left = start/frames*100 + '%';
      get('.marks').append(mark);
    }
    return button;
  });
  const panels = regions.map(([id, tag, x, y, w, h],i) => {
    const button = document.createElement('button');
    button.className = 'panel ' + id;
    button.innerHTML = '<span class="panelTitle"><b>'+tag+'</b><span></span><small></small></span>'
      + '<canvas aria-hidden="true"></canvas><i></i>';
    const canvas = button.querySelector('canvas');
    canvas.width = w;
    canvas.height = h;
    const context = canvas.getContext('2d', {alpha:false});
    button.onclick = () => focusView(zoom === i ? null : i);
    if (fingers[id]) {
      canvas.onpointermove = event => {
        if (zoom !== null || event.pointerType === 'touch') return;
        const scale = Math.min(canvas.clientWidth/w, canvas.clientHeight/h);
        const px = (event.offsetX - canvas.clientWidth/2) / scale + w/2;
        const py = (event.offsetY - canvas.clientHeight/2) / scale + h/2;
        const row = Math.min(4, Math.floor(event.offsetY/canvas.clientHeight*5));
        const index = id === 'magnitude' ? row
          : id === 'surface' ? fingers.surface.findIndex(([x,y,w,h]) => px>=x && px<x+w && py>=y && py<y+h)
          : fingers[id].findIndex(([x,,width]) => Math.abs(px-x-width/2)<width*.68);
        selectFinger(index);
      };
      canvas.onpointerleave = () => selectFinger(-1);
    }
    get('#panels').append(button);
    return {button, draw() {
      context.drawImage(film,x,y,w,h,0,0,w,h);
      if (finger<0 || !fingers[id]) return;
      context.beginPath();
      context.roundRect(...fingers[id][finger], 12);
      context.fillStyle = '#9ddfff15';
      context.fill();
      context.strokeStyle = '#b9ecff';
      context.lineWidth = 2;
      context.stroke();
    }};
  });

  function selectFinger(index) {
    if (finger === index) return;
    finger = index;
    get('#finger').textContent = finger<0 ? text.hint : text.fingers[finger];
    draw();
  }
  function clock(frame) {
    return '00:' + String(Math.floor(frame/fps)).padStart(2,'0');
  }
  function focusView(index) {
    zoom = index;
    finger = -1;
    get('#finger').textContent = zoom === null ? text.hint : text.collapse + ' · Esc';
    get('#panels').classList.toggle('focused', zoom !== null);
    panels.forEach(({button},i) => {
      button.hidden = zoom !== null && zoom !== i;
      button.setAttribute('aria-expanded', zoom === i);
      button.title = (zoom === i ? text.collapse : text.enlarge) + ' · ' + text.views[i];
      button.setAttribute('aria-label',button.title);
    });
    draw();
  }
  function draw() {
    if (film.readyState < 2 || root.hidden) return;
    if (zoom === null) panels.forEach(panel => panel.draw());
    else panels[zoom].draw();
  }
  function showPosition(frame) {
    seek.value = frame;
    seek.style.setProperty('--progress', frame/(frames-1)*100 + '%');
    get('#elapsed').textContent = clock(frame) + '.' + String(Math.floor(frame%fps*100/fps)).padStart(2,'0');
    const index = starts.filter(start => frame>=start).length-1;
    if (index !== chapter) {
      chapter = index;
      highlight();
    }
  }
  function highlight() {
    chapters.forEach((button,i) => button.setAttribute('aria-pressed', chapter===i));
    get('#task').textContent = text.tasks[chapter];
    const list = get('#chapters');
    if (list.scrollWidth > list.clientWidth) {
      const current = chapters[chapter];
      list.scrollLeft = current.offsetLeft - (list.clientWidth - current.clientWidth)/2;
    }
  }
  function jump(frame) {
    const target = Math.max(0, Math.min(frames-1, frame));
    // Seek just inside the requested frame to absorb WebM timestamp rounding.
    film.currentTime = (target + .1)/fps;
    showPosition(target);
  }
  function step(delta) {
    film.pause();
    jump(Number(seek.value) + delta);
  }
  function update() {
    if (film.paused || root.hidden) return;
    if (!film.seeking) {
      const current = Math.floor(film.currentTime*fps + .01);
      if (repeat && current >= (starts[chapter+1] ?? frames)) jump(starts[chapter]);
      else if (current !== Number(seek.value)) {
        showPosition(Math.min(frames-1,current));
        draw();
      }
    }
    handle = requestAnimationFrame(update);
  }
  function play() {
    film.play().catch(() => {
      if (film.error) get('#mediaError').hidden = false;
      controls();
    });
  }
  function controls() {
    run.title = film.paused ? text.play : text.pause;
    run.setAttribute('aria-label', run.title);
    run.querySelector('path').setAttribute('d', film.paused ? 'M6 3l15 9-15 9z' : 'M5 4h5v16H5zM14 4h5v16h-5z');
  }
  film.onplay = () => {
    cancelAnimationFrame(handle);
    controls();
    update();
  };
  film.onpause = () => { cancelAnimationFrame(handle); controls(); };
  film.onended = () => {
    if (!root.hidden) {
      jump(repeat ? starts[chapter] : 0);
      play();
    }
  };
  film.onseeked = film.onloadeddata = draw;
  film.onerror = () => { get('#mediaError').hidden = false; };
  run.onclick = () => film.paused ? play() : film.pause();
  get('#back').onclick = () => step(-1);
  get('#forward').onclick = () => step(1);
  get('#filmRate').onchange = event => { film.playbackRate = Number(event.target.value); };
  get('#repeat').onclick = () => {
    repeat = !repeat;
    get('#repeat').setAttribute('aria-pressed',repeat);
  };
  seek.onpointerdown = () => film.pause();
  seek.oninput = () => { film.pause(); jump(Number(seek.value)); };

  function translate(words) {
    text = words;
    chapters.forEach((button,i) => button.querySelector('span').textContent = text.tasks[i]);
    panels.forEach(({button},i) => {
      button.querySelector('.panelTitle span').textContent = text.views[i];
      button.querySelector('small').textContent = text.details[i];
    });
    for (const [id,key] of [['filmSeek','seek'], ['filmRate','speed'], ['back','back'], ['forward','forward']]) {
      const control = get('#'+id);
      control.title = text[key];
      control.setAttribute('aria-label',text[key]);
    }
    highlight();
    controls();
    focusView(zoom);
  }
  function keydown(event) {
    if (event.code === 'Space') { event.preventDefault(); run.click(); }
    if (event.key === 'Escape') focusView(null);
    if (event.key === 'ArrowLeft' || event.key === 'ArrowRight') {
      event.preventDefault();
      step(event.key==='ArrowLeft' ? -1 : 1);
    }
  }
  showPosition(0);
  if (film.error) film.onerror();
  if (film.readyState>=2) draw();
  return {translate, play, pause: () => film.pause(), draw, keydown};
}
