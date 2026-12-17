// Parametric point cloud. The scripted pose illustrates a prompt, never a decoded pose.
function handRenderer(canvas) {
  const ctx = canvas.getContext('2d');
  const {sin, cos, PI, max, min, sqrt} = Math;
  let width, height, unit, lastGrip, lastTurn;
  function resize() {
    lastGrip = lastTurn = undefined;
    width = canvas.clientWidth;
    height = canvas.clientHeight;
    const ratio = min(2, devicePixelRatio);
    canvas.width = width * ratio;
    canvas.height = height * ratio;
    unit = min(width / 750, height / 430);
    ctx.setTransform(unit * ratio, 0, 0, unit * ratio, width * ratio * .4, height * ratio * .65);
    ctx.rotate(-.47);
  }
  const ring = Array.from({length: 112}, (_, i) => [cos(i*PI/56), sin(i*PI/56)]);
  const fingers = [
    // knuckle, spread, three phalanges, radius
    [155, -55, -.14, [78, 47, 37], 18],
    [163, -17, -.02, [83, 51, 40], 19],
    [158, 22, .11, [76, 47, 37], 18],
    [146, 57, .26, [59, 36, 30], 15],
  ];
  function draw(progress) {
    if (!width || !height) return;
    const phase = Math.floor(progress), t = progress - phase;
    const bend = phase === 1 ? min(1, t * 4, (1-t)*4) : 0;
    const grip = .5 - .5*cos(PI*bend);
    const turn = phase === 3 ? (1-cos(2*PI*t))*.77 : 0;
    if (grip === lastGrip && turn === lastTurn) return;
    lastGrip = grip;
    lastTurn = turn;
    ctx.clearRect(-1200,-1200,2400,2400);
    const roll = -.32 + turn - grip*.24;
    const c = cos(roll), s = sin(roll);
    const haze = ctx.createRadialGradient(60,0,0,60,0,343);
    haze.addColorStop(0, 'rgba(21,84,97,.33)');
    haze.addColorStop(1, 'rgba(7,18,32,0)');
    ctx.fillStyle = haze;
    ctx.fillRect(-300,-350,710,700);
    ctx.fillStyle = '#93dffb';
    for (let i=1; i<450; i++) {
      const x = 390*sin(i*134.5), y = 235*sin(23.78*i + .12*(grip+turn));
      ctx.globalAlpha = (.2 + .15*cos(i)) * max(0, 1 - (x/390)**2 - (y/235)**2);
      ctx.fillRect(x, y, 1.6, 1.6);
    }
    // Fade the far surface and brighten the silhouette of each cross section.
    function point(x,y,z,normal,fade=1) {
      const depth = y*s + z*c;
      const edge = 1 - Math.abs(normal);
      const size = (1.12 + .86*edge + depth*.004) * min(1.6, max(1, .88/unit));
      ctx.globalAlpha = min(1, fade * (normal < -.16 ? .13 : .55 + .49*edge));
      ctx.fillRect(x + depth*.14, y*c - z*s, size, size);
    }
    ctx.fillStyle = '#92e8fb';
    for (let x=-310; x<0; x+=3) {
      if (x > -106 && x < -25) continue;
      const r = 55 - x*.12;
      for (const [a,b] of ring) point(x,r*a,r*b*.85,a*s+b*c,min(1, (x+310)/215));
    }
    ctx.fillStyle = '#bbf3ff';
    for (let x=0; x<=170; x+=2.6) {
      const f = x/170;
      const w = 55 + 22*sin(f*1.94) - 6*max(0,(f-.88)/.12);
      const d = 45 - 22*f + 4*sin(PI*f);
      for (const [a,b] of ring) {
        point(x - 12*f**5*a*a, w*a, d*b*(1+.48*a*a), a*s+b*c);
      }
    }
    // Bend each joint about its local axis and round the end of each fingertip.
    function finger(x,y,z,spread,lengths,radius,angles,thumb=false) {
      const dx = cos(spread), dy = sin(spread);
      for (let j=0; j<lengths.length; j++) {
        const ca = cos(angles[j]), sa = sin(angles[j]), len = lengths[j];
        const last = j === lengths.length-1;
        // Interpolate the section normals across joints to avoid gaps during flexion.
        const start = j ? (angles[j-1]+angles[j])/2 : angles[j];
        const end = last ? angles[j] : (angles[j]+angles[j+1])/2;
        for (let i=0; i<len; i+=2.45) {
          const angle = angles[j] + (start-angles[j])*max(0,1-i/radius)
                        + (end-angles[j])*max(0,1-(len-i)/radius);
          const sn = sin(angle), cn = cos(angle);
          const cap = last ? max(0,1+(i-len)/radius) : 0;
          const r = radius*(1-.065*(j+i/len)+.035*cos(2*PI*i/len))*sqrt(1-cap*cap);
          ctx.fillStyle = last && i>len*.43 ? '#efffff' : '#b0edff';
          for (let k=0; k<112; k+=3) {
            const [a,b] = ring[k];
            const along = i*ca + b*r*sn;
            point(x + dx*along - dy*a*r, y + dy*along + dx*a*r, z - i*sa + b*r*cn,
                  (a*dx+b*sn*dy)*s + b*cn*c, thumb ? min(1,(j*50+i)/32) : 1-.42*grip*min(1,j));
          }
        }
        x += dx*ca*len; y += dy*ca*len; z -= sa*len;
      }
    }
    fingers.forEach(([x,y,spread,len,r], i) => {
      const curl = .035*i + grip*(1+.03*i);
      finger(x, y, 0, spread*(1-grip), len, r, [.06+.97*curl, .16+2.19*curl, .25+2.95*curl]);
    });
    finger(36,-45,-8,-.91 + 1.12*grip,[58,52,41],23,[.1+.55*grip,.21+.46*grip,.28+.75*grip],true);
    // A segmented cuff around the forearm. Each electrode follows the wrist roll.
    ctx.globalAlpha = 1;
    function bandPoint(x, angle, r) {
      return [x + .14*r*sin(angle), r*cos(angle)];
    }
    function panel(x1,x2,a,b,r,fill,stroke) {
      ctx.beginPath();
      for (let i=0; i<=12; i++) ctx.lineTo(...bandPoint(x1,a+(b-a)*i/12,r));
      for (let i=12; i>=0; i--) ctx.lineTo(...bandPoint(x2,a+(b-a)*i/12,r));
      ctx.closePath();
      ctx.fillStyle = fill; ctx.fill();
      ctx.strokeStyle = stroke; ctx.stroke();
    }
    ctx.lineWidth = 1;
    panel(-110,-21,0,PI,74,'#080e16','#5c8a99');
    for (let i=-4; i<14; i++) {
      const a = max(0, i*PI/8 + roll + .018);
      const b = min(PI, (i+1)*PI/8 + roll - .018);
      if (a+.05>=b) continue;
      const light = sin((a+b)/2);
      panel(-106,-25,a,b,74,'hsl(207 30% '+(9+light*12)+'%)','#436070');
      for (let x=-99; x<-32; x+=5) panel(x,x+1,a,b,74,'#0c151c','#ffffff08');
      ctx.shadowColor = '#38ffd9'; ctx.shadowBlur = (6+grip*12)*unit;
      panel(-49,-41,a+.025,b-.025,74,'#64f8db','#bcfff1');
      ctx.shadowBlur = 0;
    }
    ctx.lineWidth = .9;
    for (const x of [-110,-21]) {
      ctx.strokeStyle = '#99e8ec';
      ctx.beginPath();
      for (let i=0; i<=80; i++) ctx.lineTo(...bandPoint(x,i*PI/80,74));
      ctx.stroke();
    }
    ctx.globalAlpha = .48;
    ctx.strokeStyle = turn ? '#ffa478' : '#64e9d2';
    ctx.setLineDash([3,6]);
    ctx.beginPath(); ctx.ellipse(-65,0,21,106,0,0,2*PI); ctx.stroke();
    ctx.setLineDash([]);
    ctx.globalAlpha = 1;
  }
  return {resize, draw};
}
