// La galaxie : un trou noir (le Cerveau) et un point par agent, stratégie ou action.
// creerGalaxie(canvas, {groupes, noeuds, liens, decalageX, onClic}) -> fonction d'arrêt
window.creerGalaxie = function (cv, opt) {
  const ctx = cv.getContext('2d');
  let W, H, DPR, vivant = true;
  function taille() { const r = cv.getBoundingClientRect(); DPR = Math.min(devicePixelRatio || 1, 2); W = r.width; H = r.height; cv.width = W * DPR; cv.height = H * DPR; ctx.setTransform(DPR, 0, 0, DPR, 0, 0); }
  addEventListener('resize', taille); taille();

  let g = 7; const rnd = () => { g = (g * 16807) % 2147483647; return (g - 1) / 2147483646 };
  const gauss = () => { const u = rnd() || 1e-9, v = rnd(); return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * v) };

  const groupes = {}; const nG = opt.groupes.length;
  opt.groupes.forEach((gr, i) => {
    const a = i / nG * Math.PI * 2, r = 360 + (i % 3) * 80, h = (i % 2 ? 1 : -1) * (40 + (i % 4) * 60);
    groupes[gr.cle] = { ...gr, x: Math.cos(a) * r, y: h, z: Math.sin(a) * r, n: 0 };
  });
  const pts = opt.noeuds.map(n => {
    if (n.centre) return { ...n, x: 0, y: 0, z: 0, gr: { couleur: '#FFB347' } };
    const gr = groupes[n.groupe]; gr.n++;
    return { ...n, gr, x: gr.x + gauss() * 55, y: gr.y + gauss() * 40, z: gr.z + gauss() * 55 };
  });
  const parId = {}; pts.forEach(p => parId[p.id] = p);
  const liens = (opt.liens || []).map(([a, b, fort]) => [parId[a], parId[b], fort]).filter(l => l[0] && l[1]);

  const poussiere = [];
  Object.values(groupes).forEach(gr => { for (let i = 0; i < 380; i++) poussiere.push({ x: gr.x + gauss() * 85, y: gr.y + gauss() * 60, z: gr.z + gauss() * 85, b: rnd() * .7 + .2, c: rnd() < .5 ? gr.couleur : '#fff' }) });
  for (let i = 0; i < 2600; i++) { const a = rnd() * Math.PI * 2, r = 90 + Math.pow(rnd(), 1.6) * 560; poussiere.push({ x: Math.cos(a) * r, y: gauss() * (8 + r * .05), z: Math.sin(a) * r, b: rnd() * .45 + .05, c: '#fff' }) }
  const fond = []; for (let i = 0; i < 500; i++) fond.push({ x: rnd(), y: rnd(), b: rnd() * .5 });
  const filantes = [];

  let rotY = .4, rotX = .32, zoom = .9, auto = true;
  const dx = () => (opt.decalageX || 0);
  const proj = p => {
    const cy = Math.cos(rotY), sy = Math.sin(rotY), cx = Math.cos(rotX), sx = Math.sin(rotX);
    let x = p.x * cy - p.z * sy, z = p.x * sy + p.z * cy; const y = p.y * cx - z * sx; z = p.y * sx + z * cx;
    const f = 1400 / (1400 + z) * zoom * Math.min(W - dx(), H) / 1000;
    return { sx: dx() + (W - dx()) / 2 + x * f, sy: H / 2 + y * f, f, z };
  };

  function trouNoir() {
    const c = proj({ x: 0, y: 0, z: 0 }), r = 40 * c.f * 1.4;
    const halo = ctx.createRadialGradient(c.sx, c.sy, r * .8, c.sx, c.sy, r * 5);
    halo.addColorStop(0, 'rgba(255,190,120,.35)'); halo.addColorStop(.4, 'rgba(255,150,80,.08)'); halo.addColorStop(1, 'rgba(0,0,0,0)');
    ctx.fillStyle = halo; ctx.beginPath(); ctx.arc(c.sx, c.sy, r * 5, 0, 7); ctx.fill();
    const incl = Math.max(.06, Math.abs(Math.sin(rotX)) * .45);
    const disque = haut => {
      ctx.save(); ctx.beginPath(); ctx.rect(c.sx - r * 6, haut ? c.sy - r * 6 : c.sy, r * 12, r * 6); ctx.clip();
      for (let k = 0; k < 3; k++) {
        const gr = ctx.createLinearGradient(c.sx - r * 4.5, 0, c.sx + r * 4.5, 0);
        gr.addColorStop(0, 'rgba(255,140,60,0)'); gr.addColorStop(.3, 'rgba(255,190,120,.55)'); gr.addColorStop(.5, 'rgba(255,245,225,.95)'); gr.addColorStop(.7, 'rgba(255,190,120,.55)'); gr.addColorStop(1, 'rgba(255,140,60,0)');
        ctx.strokeStyle = gr; ctx.lineWidth = (3 - k) * r * .07 + 1; ctx.globalAlpha = .45 + k * .2;
        ctx.beginPath(); ctx.ellipse(c.sx, c.sy, r * (1.5 + k * .7), r * (1.5 + k * .7) * incl, 0, 0, 7); ctx.stroke();
      }
      if (!haut) {
        const fl = ctx.createRadialGradient(c.sx, c.sy, 0, c.sx, c.sy, r * 4.2);
        fl.addColorStop(0, 'rgba(255,250,235,.9)'); fl.addColorStop(.35, 'rgba(255,190,110,.35)'); fl.addColorStop(1, 'rgba(255,140,60,0)');
        ctx.fillStyle = fl; ctx.beginPath(); ctx.ellipse(c.sx, c.sy + r * .05, r * 4.2, r * .16 + r * incl * .4, 0, 0, 7); ctx.fill();
      }
      ctx.restore(); ctx.globalAlpha = 1;
    };
    disque(true);
    const arc = ctx.createLinearGradient(c.sx - r * 1.4, 0, c.sx + r * 1.4, 0);
    arc.addColorStop(0, 'rgba(255,170,90,.2)'); arc.addColorStop(.5, 'rgba(255,235,200,.9)'); arc.addColorStop(1, 'rgba(255,170,90,.2)');
    ctx.strokeStyle = arc; ctx.lineWidth = r * .22; ctx.beginPath(); ctx.ellipse(c.sx, c.sy, r * 1.3, r * 1.3, 0, Math.PI, 2 * Math.PI); ctx.stroke();
    ctx.lineWidth = r * .12; ctx.globalAlpha = .6; ctx.beginPath(); ctx.ellipse(c.sx, c.sy, r * 1.3, r * 1.25, 0, 0, Math.PI); ctx.stroke(); ctx.globalAlpha = 1;
    ctx.fillStyle = '#000'; ctx.beginPath(); ctx.arc(c.sx, c.sy, r, 0, 7); ctx.fill();
    ctx.strokeStyle = 'rgba(255,220,180,.85)'; ctx.lineWidth = 1.5; ctx.beginPath(); ctx.arc(c.sx, c.sy, r * 1.04, 0, 7); ctx.stroke();
    disque(false);
    ctx.textAlign = 'center'; ctx.fillStyle = 'rgba(255,255,255,.08)'; ctx.beginPath(); ctx.roundRect(c.sx - 62, c.sy + 60 * c.f + 8, 124, 24, 12); ctx.fill();
    ctx.fillStyle = '#ddd'; ctx.font = '12px -apple-system,Segoe UI,sans-serif'; ctx.fillText('Cerveau du bot', c.sx, c.sy + 60 * c.f + 24);
  }

  let survol = null, t = 0;
  function dessiner() {
    if (!vivant) return;
    t++; if (auto) rotY += .0012;
    ctx.fillStyle = '#05060a'; ctx.fillRect(0, 0, W, H);
    fond.forEach(s => { ctx.fillStyle = `rgba(255,255,255,${s.b * (.7 + .3 * Math.sin(t * .02 + s.x * 50))})`; ctx.fillRect(s.x * W, s.y * H, 1, 1) });
    if (rnd() < .006) filantes.push({ x: rnd() * W, y: rnd() * H * .5, vx: -3 - rnd() * 3, vy: 2 + rnd() * 2, v: 1 });
    for (let i = filantes.length - 1; i >= 0; i--) { const s = filantes[i]; ctx.strokeStyle = `rgba(255,255,255,${s.v * .6})`; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(s.x, s.y); ctx.lineTo(s.x - s.vx * 14, s.y - s.vy * 14); ctx.stroke(); s.x += s.vx; s.y += s.vy; s.v -= .012; if (s.v <= 0) filantes.splice(i, 1) }
    poussiere.forEach(p => { const q = proj(p); if (q.f <= 0) return; ctx.globalAlpha = p.b * Math.min(1, q.f); ctx.fillStyle = p.c; ctx.fillRect(q.sx, q.sy, 1.5 * q.f, 1.5 * q.f) });
    ctx.globalAlpha = 1;
    pts.forEach(p => p.q = proj(p));
    liens.forEach(([a, b, fort]) => {
      const actif = survol && (a === survol || b === survol);
      ctx.lineWidth = fort ? 1.4 : .6;
      ctx.strokeStyle = actif ? 'rgba(255,200,140,.85)' : fort ? 'rgba(255,190,110,.45)' : (a.centre || b.centre) ? 'rgba(255,200,140,.06)' : 'rgba(255,255,255,.09)';
      ctx.beginPath(); ctx.moveTo(a.q.sx, a.q.sy); ctx.lineTo(b.q.sx, b.q.sy); ctx.stroke();
    });
    const point = p => {
      const r = (p.taille || 2.6) * p.q.f * (p === survol ? 1.8 : 1);
      const gr = ctx.createRadialGradient(p.q.sx, p.q.sy, 0, p.q.sx, p.q.sy, r * 4); gr.addColorStop(0, p.gr.couleur); gr.addColorStop(1, 'rgba(0,0,0,0)');
      ctx.fillStyle = gr; ctx.globalAlpha = .55 * (p.eclat ?? 1); ctx.beginPath(); ctx.arc(p.q.sx, p.q.sy, r * 4, 0, 7); ctx.fill();
      ctx.globalAlpha = p.eclat ?? 1; ctx.fillStyle = '#fff'; ctx.beginPath(); ctx.arc(p.q.sx, p.q.sy, r * .7, 0, 7); ctx.fill(); ctx.globalAlpha = 1;
    };
    const vis = pts.filter(p => !p.centre);
    vis.filter(p => p.q.z > 0).sort((a, b) => b.q.z - a.q.z).forEach(point);
    trouNoir();
    vis.filter(p => p.q.z <= 0).sort((a, b) => b.q.z - a.q.z).forEach(point);
    ctx.textAlign = 'center';
    Object.values(groupes).forEach(gr => {
      if (!gr.n) return; const q = proj({ x: gr.x, y: gr.y - 85, z: gr.z });
      ctx.globalAlpha = Math.min(1, q.f * 1.1); ctx.fillStyle = '#eee'; ctx.font = `600 ${Math.max(11, 13 * q.f)}px -apple-system,Segoe UI,sans-serif`; ctx.fillText(gr.nom, q.sx, q.sy);
      ctx.fillStyle = '#888'; ctx.font = `${Math.max(9, 11 * q.f)}px -apple-system,Segoe UI,sans-serif`; ctx.fillText(gr.n + ' ' + (gr.unite || 'points'), q.sx, q.sy + 15);
    });
    ctx.globalAlpha = 1;
    requestAnimationFrame(dessiner);
  }

  const info = document.getElementById('galaxie-info');
  let glisse = null, bouge = false;
  cv.onmousedown = e => { glisse = { x: e.clientX, y: e.clientY, ry: rotY, rx: rotX }; bouge = false };
  const up = () => glisse = null;
  const move = e => {
    if (!vivant) return;
    const r = cv.getBoundingClientRect(), mx = e.clientX - r.left, my = e.clientY - r.top;
    if (glisse) { const ddx = e.clientX - glisse.x, ddy = e.clientY - glisse.y; if (Math.abs(ddx) + Math.abs(ddy) > 3) bouge = true; rotY = glisse.ry + ddx * .005; rotX = Math.max(-1.3, Math.min(1.3, glisse.rx + ddy * .005)) }
    survol = null; let best = 14;
    pts.forEach(p => { if (!p.q) return; const d = Math.hypot(p.q.sx - mx, p.q.sy - my); if (d < (p.centre ? 40 * p.q.f : best)) { best = d; survol = p } });
    if (survol && e.target === cv) { info.style.display = 'block'; info.style.left = e.clientX + 14 + 'px'; info.style.top = e.clientY + 10 + 'px'; info.innerHTML = survol.label + '<small>' + (survol.detail || '') + '</small>'; cv.style.cursor = 'pointer' }
    else { info.style.display = 'none'; cv.style.cursor = '' }
  };
  addEventListener('mouseup', up); addEventListener('mousemove', move);
  cv.onclick = () => { if (!bouge && survol && opt.onClic) { info.style.display = 'none'; opt.onClic(survol) } };
  cv.onwheel = e => { e.preventDefault(); zoom = Math.max(.4, Math.min(4, zoom * Math.exp(-e.deltaY * .001))) };
  dessiner();
  return {
    zoom: k => zoom = Math.max(.4, Math.min(4, zoom * k)),
    reset: () => { zoom = .9; rotX = .32; rotY = .4 },
    pause: () => auto = !auto,
    arreter: () => { vivant = false; removeEventListener('mouseup', up); removeEventListener('mousemove', move); removeEventListener('resize', taille); info.style.display = 'none' },
  };
};
