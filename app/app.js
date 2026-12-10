// Nébula : l'app lit window.NEBULA (écrit chaque soir par le bot) et affiche 6 onglets.
const D = window.NEBULA;
const $ = s => document.querySelector(s);
const pct = (x, signe = true) => x == null ? '—' : (signe && x > 0 ? '+' : '') + (x * 100).toFixed(1).replace('.', ',') + ' %';
const eur = x => x.toLocaleString('fr-FR', { minimumFractionDigits: 2, maximumFractionDigits: 2 }) + ' €';
const eur0 = x => Math.round(x).toLocaleString('fr-FR') + ' €';
const dateFr = s => new Date(s + 'T12:00:00').toLocaleDateString('fr-FR', { day: 'numeric', month: 'short', year: 'numeric' });
const num = x => x.toFixed(2).replace('.', ',');
const couleurSigne = x => x > 0 ? 'vert' : x < 0 ? 'rouge' : 'gris';
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const FAM = Object.fromEntries(D.familles.map(f => [f.nom, f]));
const NOMS = Object.fromEntries(D.univers.map(u => [u.symbole, u.nom]));
const STRAT = Object.fromEntries(D.strategies.map(s => [s.id, s]));
const REF = STRAT.reference;
const P = D.portefeuille;

const MENU = [['accueil', '🕳️', 'Accueil'], ['agents', '🤖', 'Agents'], ['strategies', '🧠', 'Stratégies'], ['backtests', '⏪', 'Backtests'], ['portefeuille', '💼', 'Portefeuille fictif'], ['apprendre', '📚', 'Apprendre & journal']];
let galaxie = null;

// ---------------------------------------------------------------- graphique
const GRAPHES = {};
function graphe(id, dates, series, opt = {}) {
  const w = 1000, h = opt.h || 260;
  const tout = series.flatMap(s => s.valeurs), mi = Math.min(...tout), ma = Math.max(...tout), marge = (ma - mi) * .08 || 1;
  const X = i => i / Math.max(1, dates.length - 1) * w, Y = v => h - (v - mi + marge) / (ma - mi + 2 * marge) * h;
  let s = `<svg viewBox="0 0 ${w} ${h}" preserveAspectRatio="none" style="display:block;width:100%;height:${h}px">`;
  for (let k = 1; k < 4; k++) s += `<line x1="0" x2="${w}" y1="${h * k / 4}" y2="${h * k / 4}" stroke="#1a1c28"/>`;
  if (opt.coupure) {
    const i = dates.findIndex(d => d >= opt.coupure);
    if (i > 0) { const x = X(i); s += `<rect x="${x}" y="0" width="${w - x}" height="${h}" fill="#4fc3f70d"/><line x1="${x}" x2="${x}" y1="0" y2="${h}" stroke="#4fc3f766" stroke-dasharray="4 4"/>`; }
  }
  series.forEach(se => {
    const pts = se.valeurs.map((v, i) => `${X(i).toFixed(1)},${Y(v).toFixed(1)}`).join(' ');
    if (se.remplir) s += `<polygon points="0,${h} ${pts} ${w},${h}" fill="${se.couleur}18"/>`;
    s += `<polyline points="${pts}" fill="none" stroke="${se.couleur}" stroke-width="${se.epaisseur || 2}" vector-effect="non-scaling-stroke" ${se.pointille ? 'stroke-dasharray="5 4"' : ''}/>`;
  });
  s += `<line class="curseur" x1="0" x2="0" y1="0" y2="${h}" stroke="#ffffff55" style="display:none" vector-effect="non-scaling-stroke"/></svg>`;
  GRAPHES[id] = { dates, series, X, w, format: opt.format || (v => v.toFixed(2)) };
  let etiquettes = '';
  if (opt.coupure) etiquettes = `<div class="ligne" style="font-size:11px;margin-top:6px"><span class="gris">ENTRAÎNEMENT · ${dates[0].slice(0, 4)} → ${String(+opt.coupure.slice(0, 4) - 1)}</span><span class="bleu">VÉRIFICATION · ${opt.coupure.slice(0, 4)} (jamais vue pendant le choix)</span></div>`;
  else etiquettes = `<div class="ligne gris" style="font-size:11px;margin-top:6px"><span>${dateFr(dates[0])}</span><span>${dateFr(dates[dates.length - 1])}</span></div>`;
  return `<div class="graphe" data-graphe="${id}">${s}<div class="bulle"></div></div>${etiquettes}`;
}
function activerGraphes() {
  document.querySelectorAll('[data-graphe]').forEach(el => {
    const G = GRAPHES[el.dataset.graphe], svg = el.querySelector('svg'), cur = el.querySelector('.curseur'), bulle = el.querySelector('.bulle');
    el.onmousemove = e => {
      const r = svg.getBoundingClientRect(), x = (e.clientX - r.left) / r.width;
      const i = Math.max(0, Math.min(G.dates.length - 1, Math.round(x * (G.dates.length - 1))));
      cur.setAttribute('x1', G.X(i)); cur.setAttribute('x2', G.X(i)); cur.style.display = '';
      bulle.style.display = 'block'; bulle.style.left = Math.min(e.clientX - r.left + 12, r.width - 190) + 'px'; bulle.style.top = '10px';
      bulle.innerHTML = `<b>${dateFr(G.dates[i])}</b>` + G.series.map(s => `<div><span class="pt" style="background:${s.couleur}"></span>${s.nom} : ${G.format(s.valeurs[i])}</div>`).join('');
    };
    el.onmouseleave = () => { cur.style.display = 'none'; bulle.style.display = 'none' };
  });
}
const legende = l => l.map(([c, t]) => `<span style="margin-left:16px;font-size:12px;color:#aaa"><span class="pt" style="background:${c}"></span>${t}</span>`).join('');

// ---------------------------------------------------------------- petits morceaux
const kpi = (l, v, p, cls = '') => `<div class="carte kpi"><div class="l">${l}</div><div class="v ${cls}">${v}</div><div class="p">${p}</div></div>`;
const badgeVerdict = s => `<span class="badge b-${s.couleur}">${esc(s.verdict)}</span>`;
const pointFam = f => `<span class="pt" style="background:${(FAM[f] || {}).couleur || '#FFB347'}"></span>`;
function fluxActivite(n) {
  if (!D.activite.length) return '<div class="vide">Rien pour l\'instant.</div>';
  return '<div class="flux">' + D.activite.slice(0, n).map(a => `<div class="ev">${pointFam(a.famille)}<div>${esc(a.texte)}<small>${dateFr(a.date)}${a.detail ? ' · ' + esc(a.detail) : ''}</small></div></div>`).join('') + '</div>';
}
const derniere = P.historique[P.historique.length - 1];
const perfRef = derniere.reference / D.reglages.capital - 1;
const pireChute = Math.min(...P.historique.map(h => h.chute));

// ---------------------------------------------------------------- onglets
const PAGES = {};

PAGES.accueil = () => {
  const h = new Date().getHours(), salut = h < 5 || h >= 18 ? 'Bonsoir' : 'Bonjour';
  const actifs = D.agents.filter(a => a.actif).length;
  const explic = D.agents.find(a => a.nom === 'Explicateur');
  return `<canvas class="galaxie" id="galaxie"></canvas>
  <div class="contenu" style="width:480px;pointer-events:none">
   <div style="pointer-events:auto">
    <h1 style="font-size:34px">${salut}, Lou.</h1>
    <p class="sous">Prix du ${dateFr(D.rapport_donnees.fin)} · ${esc(explic.sortie)}</p>
    <div class="grille" style="grid-template-columns:1fr 1fr;margin-bottom:14px">
     ${kpi('Capital fictif', eur0(P.valeur), `<span class="${couleurSigne(P.gain_pct)}">${pct(P.gain_pct)} depuis le ${dateFr(P.debut)}</span>`)}
     ${kpi('Référence (acheter et garder)', pct(perfRef), P.gain_pct >= perfRef ? `<span class="vert">Le bot fait mieux de ${pct(P.gain_pct - perfRef, false).replace(' %', ' pt')}</span>` : `<span class="rouge">Le bot fait moins bien de ${pct(perfRef - P.gain_pct, false).replace(' %', ' pt')}</span>`)}
     ${kpi('Agents actifs', `${actifs} / ${D.agents.length}`, `<span class="gris">${D.agents.length - actifs} à construire</span>`)}
     ${kpi('Pire chute', pct(pireChute), `<span class="gris">Arrêt automatique à ${pct(D.reglages.limite_perte)}</span>`, pireChute < 0 ? 'rouge' : '')}
    </div>
    <div class="carte"><div class="ligne"><h3>Dernières actions des agents</h3><a class="gris" style="font-size:12px" href="#portefeuille">tout voir →</a></div>${fluxActivite(6)}</div>
    <p class="gris" style="font-size:12px;margin-top:14px">🖱️ Glisse pour faire tourner la galaxie, molette pour zoomer, clic sur un point pour l'ouvrir.</p>
   </div>
  </div>
  <div class="controles"><button id="g-moins">−</button><button id="g-plus">+</button><button id="g-reset">⟲</button><button id="g-pause">❚❚</button></div>`;
};
function lancerGalaxie() {
  const noeuds = [{ id: 'cerveau', centre: true, label: 'Cerveau du bot', detail: 'Stratégie suivie : ' + D.cerveau.nom, lien: '#agents' }];
  const liens = [];
  D.agents.forEach(a => {
    noeuds.push({ id: 'a:' + a.nom, groupe: a.famille, label: a.nom, detail: a.actif ? a.sortie : 'À construire', eclat: a.actif ? 1 : .35, taille: 3, lien: '#agents/' + encodeURIComponent(a.nom) });
    liens.push(['a:' + a.nom, 'cerveau']);
  });
  D.familles.forEach(f => { const m = D.agents.filter(a => a.famille === f.nom); m.forEach((a, i) => i && liens.push(['a:' + m[i - 1].nom, 'a:' + a.nom])) });
  D.strategies.forEach(s => {
    noeuds.push({ id: 's:' + s.id, groupe: 'strat', label: s.nom, detail: s.verdict, eclat: s.verdict === 'Solide' || s.id === 'reference' ? 1 : .45, taille: s.id === D.cerveau.strategie ? 5 : 2.4, lien: '#backtests/' + s.id });
    liens.push(['a:Testeur de stratégies', 's:' + s.id]);
  });
  liens.push(['s:' + D.cerveau.strategie, 'cerveau', true]);
  D.univers.forEach(u => {
    noeuds.push({ id: 'u:' + u.symbole, groupe: 'actions', label: u.nom, detail: u.symbole + ' · signal du jour : ' + (D.signaux[u.symbole] || {}).tendance, taille: 3.4, lien: '#portefeuille' });
    liens.push(['a:Collecteur de prix', 'u:' + u.symbole]);
    ['Agent tendance', 'Agent rebond', 'Agent cassure'].forEach(a => liens.push(['a:' + a, 'u:' + u.symbole]));
  });
  const groupes = D.familles.map(f => ({ cle: f.nom, nom: 'Agents · ' + f.nom, couleur: f.couleur, unite: 'agents' }))
    .concat([{ cle: 'strat', nom: 'Stratégies', couleur: '#F06292', unite: 'testées' }, { cle: 'actions', nom: 'Actions suivies', couleur: '#ECEFF1', unite: 'actions' }]);
  galaxie = creerGalaxie($('#galaxie'), { groupes, noeuds, liens, decalageX: 380, onClic: n => location.hash = n.lien });
  $('#g-plus').onclick = () => galaxie.zoom(1.25); $('#g-moins').onclick = () => galaxie.zoom(.8);
  $('#g-reset').onclick = () => galaxie.reset(); $('#g-pause').onclick = e => { galaxie.pause(); e.target.textContent = e.target.textContent === '▶' ? '❚❚' : '▶' };
}

let filtreFamille = null;
PAGES.agents = param => {
  const choisi = D.agents.find(a => a.nom === decodeURIComponent(param || '')) || D.agents.find(a => a.nom === 'Agent tendance');
  const liste = D.agents.filter(a => !filtreFamille || a.famille === filtreFamille);
  const actifs = D.agents.filter(a => a.actif).length;
  let tableau = '';
  if (choisi.signal) {
    const fmt = { tendance: v => v === 'hausse' ? '<span class="vert">↗ hausse</span>' : '<span class="rouge">↘ baisse</span>', rsi: v => v, distance_plus_haut: v => pct(v), volatilite: v => pct(v, false), volume_ratio: v => 'x' + v }[choisi.signal];
    const extra = { rsi: 'rebond', volatilite: 'climat', distance_plus_haut: 'cassure' }[choisi.signal];
    tableau = `<table style="margin-top:12px"><tr><th>Action</th><th>Valeur</th>${extra ? '<th></th>' : ''}</tr>` + D.univers.map(u => { const x = D.signaux[u.symbole]; return `<tr><td>${esc(u.nom)}</td><td>${fmt(x[choisi.signal])}</td>${extra ? `<td class="gris">${extra === 'cassure' ? (x.cassure ? '<span class="vert">cassure !</span>' : 'sous le plus haut') : esc(x[extra])}</td>` : ''}</tr>` }).join('') + '</table>';
  }
  return `<div class="contenu"><h1>🤖 Agents</h1>
  <p class="sous">${actifs} agents travaillent chaque soir, ${D.agents.length - actifs} sont encore à construire. Chacun a une seule tâche. Le <b>Cerveau</b> écoute tout le monde et suit la stratégie <b class="or">${esc(D.cerveau.nom)}</b>.</p>
  <div class="puces"><span class="${!filtreFamille ? 'on' : ''}" data-fam="">Tous (${D.agents.length})</span>${D.familles.map(f => `<span class="${filtreFamille === f.nom ? 'on' : ''}" data-fam="${esc(f.nom)}"><span class="pt" style="background:${f.couleur}"></span>${esc(f.nom)}</span>`).join('')}</div>
  <div style="display:flex;gap:16px;align-items:flex-start">
   <div class="grille" style="grid-template-columns:repeat(auto-fill,minmax(200px,1fr));flex:1">
    ${liste.map(a => `<div class="carte agent ${a.actif ? '' : 'off'} ${a === choisi ? 'sel' : ''}" data-agent="${esc(a.nom)}" style="border-left:3px solid ${FAM[a.famille].couleur}">
      ${a.actif ? '<span class="badge b-vert">actif</span>' : '<span class="badge b-gris">à construire</span>'}
      <div class="nom">${esc(a.nom)}</div><div class="r">${esc(a.role)}</div><div class="s" style="color:${FAM[a.famille].couleur}">${esc(a.sortie)}</div></div>`).join('')}
   </div>
   <div class="carte" style="width:330px;position:sticky;top:0">
    <h3>${pointFam(choisi.famille)}${esc(choisi.famille)}</h3>
    <div style="font-size:19px;font-weight:600">${esc(choisi.nom)}</div>
    <p class="gris" style="line-height:1.5">${esc(choisi.role)}</p>
    <div class="info"><b>Ce qu'il dit aujourd'hui :</b><br>${esc(choisi.sortie)}</div>
    ${tableau}
    ${choisi.actif ? '' : '<p class="gris" style="font-size:12px;margin-top:12px">Cet agent n\'existe pas encore. On le construira plus tard, une fois les bases solides.</p>'}
   </div>
  </div></div>`;
};

PAGES.strategies = () => {
  const liste = [REF].concat(D.strategies.filter(s => s.id !== 'reference').sort((a, b) => b.entrainement.sharpe - a.entrainement.sharpe));
  const n = D.strategies.length - 1, solides = D.strategies.filter(s => s.verdict === 'Solide').length, surapp = D.strategies.filter(s => s.verdict === 'Surapprentissage').length;
  const [d1, f1] = D.periodes.entrainement, [d2] = D.periodes.verification;
  return `<div class="contenu"><h1>🧠 Stratégies</h1>
  <p class="sous">Le Testeur essaie ${n} stratégies sur 6 actions. Le Cerveau choisit avec les années <b>${d1.slice(0, 4)}-${f1.slice(0, 4)}</b> (entraînement), puis le Juge anti-chance vérifie sur <b class="bleu">${d2.slice(0, 4)}</b>, une année qu'il n'a pas regardée pour choisir.</p>
  <div class="grille" style="grid-template-columns:repeat(4,1fr);margin-bottom:14px">
   ${kpi('Stratégies testées', n, '<span class="gris">frais compris</span>')}
   ${kpi('Jugées solides', solides, '<span class="gris">battent la référence aux deux périodes</span>', 'vert')}
   ${kpi('Surapprentissage', surapp, '<span class="gris">gagnaient seulement à l\'entraînement</span>', 'rouge')}
   ${kpi('Suivie par le Cerveau', '<span style="font-size:17px">' + esc(D.cerveau.nom) + '</span>', '<span class="gris">' + esc(D.cerveau.pourquoi) + '</span>', 'or')}
  </div>
  <div class="avert" style="margin-bottom:14px">⚠️ On compare le <b>Sharpe</b> (le gain rapporté aux secousses) à celui de « acheter et garder ». Une stratégie qui bat la référence à l'entraînement mais pas à la vérification a juste <b>eu de la chance</b>. Clique sur une ligne pour voir son backtest.</div>
  <div class="carte"><table><tr><th>Stratégie</th><th>Famille</th><th>Entraînement</th><th>Sharpe</th><th class="bleu">Vérification</th><th class="bleu">Sharpe</th><th>Ordres</th><th>Pire chute</th><th>Verdict</th></tr>
  ${liste.map(s => `<tr class="clic" data-lien="#backtests/${s.id}"><td><b>${s.id === D.cerveau.strategie ? '⭐ ' : ''}${esc(s.nom)}</b></td><td class="gris">${esc(s.famille)}</td>
   <td class="${couleurSigne(s.entrainement.rendement)}">${pct(s.entrainement.rendement)}</td><td>${num(s.entrainement.sharpe)}</td>
   <td class="${couleurSigne(s.verification.rendement)}"><b>${pct(s.verification.rendement)}</b></td><td><b>${num(s.verification.sharpe)}</b></td>
   <td>${s.verification.ordres}</td><td class="rouge">${pct(s.verification.pire_chute)}</td><td>${badgeVerdict(s)}</td></tr>`).join('')}
  </table></div></div>`;
};

PAGES.backtests = param => {
  const s = STRAT[param] || STRAT[D.cerveau.strategie];
  const c = s.courbe, ref = REF.courbe;
  const annees = Object.keys(s.par_annee);
  const v = s.verification, rv = REF.verification;
  return `<div class="contenu">
  <div class="ligne" style="align-items:flex-start"><div><h1>⏪ ${esc(s.nom)} ${s.id === D.cerveau.strategie ? '<span class="badge b-or" style="vertical-align:middle">suivie par le Cerveau</span>' : ''}</h1>
   <p class="sous">${esc(s.explication)}<br>Panier de 6 actions à parts égales · frais ${(D.reglages.frais * 100).toFixed(2).replace('.', ',')} % par ordre · capital de départ 1 → courbe en multiple du capital</p></div>
   <select id="choix-strat">${[REF].concat(D.strategies.filter(x => x.id !== 'reference')).map(x => `<option value="${x.id}" ${x === s ? 'selected' : ''}>${x.id === D.cerveau.strategie ? '⭐ ' : ''}${esc(x.nom)}</option>`).join('')}</select></div>
  <div class="carte" style="margin-bottom:14px"><div class="ligne"><h3>Évolution du capital</h3><div>${legende([['#ffb347', esc(s.nom)], ['#4fc3f7', 'Acheter et garder']])}</div></div>
   ${graphe('bt', c.dates, [{ nom: 'Acheter et garder', valeurs: ref.valeurs, couleur: '#4fc3f7', epaisseur: 1.5, pointille: true }, { nom: s.nom, valeurs: c.valeurs, couleur: '#ffb347', remplir: true, epaisseur: 2.2 }], { coupure: D.periodes.verification[0], format: x => 'x' + x.toFixed(2) })}</div>
  <div class="grille" style="grid-template-columns:repeat(5,1fr);margin-bottom:14px">
   ${kpi('Rendement (vérif.)', pct(v.rendement), `<span class="gris">référence : ${pct(rv.rendement)}</span>`, couleurSigne(v.rendement))}
   ${kpi('Pire chute (vérif.)', pct(v.pire_chute), `<span class="gris">référence : ${pct(rv.pire_chute)}</span>`, 'rouge')}
   ${kpi('Sharpe (vérif.)', num(v.sharpe), `<span class="gris">référence : ${num(rv.sharpe)}</span>`)}
   ${kpi('Ordres (vérif.)', v.ordres, `<span class="gris">≈ ${eur0(v.ordres * D.reglages.frais * D.reglages.capital / 6)} de frais sur 10 000 €</span>`)}
   ${kpi('Verdict du Juge', badgeVerdict(s), s.annees_gagnees != null ? `<span class="gris">bat la référence ${s.annees_gagnees} année(s) sur ${annees.length}</span>` : '<span class="gris">c\'est la référence</span>')}
  </div>
  <div style="display:flex;gap:14px;align-items:flex-start">
   <div class="carte" style="width:360px"><h3>Année par année (Testeur multi-années)</h3><table><tr><th>Année</th><th>Stratégie</th><th>Référence</th><th></th></tr>
    ${annees.map(a => `<tr><td>${a}${a === D.periodes.verification[0].slice(0, 4) ? ' <span class="badge b-bleu">vérif.</span>' : ''}</td><td class="${couleurSigne(s.par_annee[a])}">${pct(s.par_annee[a])}</td><td class="gris">${pct(REF.par_annee[a])}</td><td>${s.id === 'reference' ? '' : s.par_annee[a] > REF.par_annee[a] ? '✅' : '❌'}</td></tr>`).join('')}</table></div>
   <div class="carte" style="flex:1"><h3>Derniers ordres simulés (année de vérification)</h3>
    ${s.ordres_recents.length ? `<table><tr><th>Date</th><th>Action</th><th>Ordre</th><th>Prix (€)</th><th>Résultat</th></tr>${s.ordres_recents.map(o => `<tr><td>${dateFr(o.date)}</td><td>${esc(NOMS[o.symbole])}</td><td class="${o.ordre === 'ACHAT' ? 'vert' : 'rouge'}">${o.ordre}</td><td>${o.prix.toFixed(2)}</td><td class="${o.resultat == null ? 'gris' : couleurSigne(o.resultat)}">${o.resultat == null ? '—' : pct(o.resultat)}</td></tr>`).join('')}</table>` : '<div class="vide">Aucun ordre cette année-là.</div>'}</div>
  </div></div>`;
};

PAGES.portefeuille = () => {
  const hist = P.historique, jours = hist.length, chute = derniere.chute;
  const plusGros = Math.max(0, ...P.positions.map(p => p.poids));
  return `<div class="contenu">
  <div class="ligne" style="align-items:flex-start"><div><h1>💼 Portefeuille fictif</h1>
   <p class="sous">Le bot trade sur le marché actuel avec ${eur0(D.reglages.capital)} qui n'existent pas. Démarré le ${dateFr(P.debut)} · jour de bourse ${jours} sur 63 minimum (3 mois).</p></div>
   ${P.statut === 'actif' ? '<span class="badge b-vert" style="font-size:13px;padding:6px 14px">● Argent fictif · aucun risque</span>' : '<span class="badge b-rouge" style="font-size:13px;padding:6px 14px">⏹ Arrêté par le Gardien des pertes</span>'}</div>
  <div style="display:flex;gap:14px;margin-bottom:14px;align-items:stretch">
   <div class="carte" style="flex:1"><div class="ligne"><div><div class="gris" style="font-size:12px">Valeur totale</div><div style="font-size:30px;font-weight:600">${eur(P.valeur)} <span class="${couleurSigne(P.gain_pct)}" style="font-size:15px">${pct(P.gain_pct)}</span></div></div><div>${legende([['#ffb347', 'Mon bot'], ['#4fc3f7', 'Acheter et garder']])}</div></div>
    ${jours > 1 ? graphe('pf', hist.map(x => x.date), [{ nom: 'Acheter et garder', valeurs: hist.map(x => x.reference), couleur: '#4fc3f7', epaisseur: 1.5, pointille: true }, { nom: 'Mon bot', valeurs: hist.map(x => x.valeur), couleur: '#ffb347', remplir: true }], { h: 220, format: eur }) : '<div class="vide" style="padding:60px">Premier jour : la courbe apparaîtra dès demain soir.</div>'}</div>
   <div class="carte" style="width:320px"><h3>Garde-fous</h3>
    <div class="ligne"><span>Chute depuis le sommet</span><b class="${chute < 0 ? 'rouge' : ''}">${pct(chute)}</b></div>
    <div class="barre" style="margin:8px 0 4px"><i style="width:${Math.min(100, chute / D.reglages.limite_perte * 100)}%;background:linear-gradient(90deg,#7bd88f,#ffb347,#ff7a7a)"></i></div>
    <div class="gris" style="font-size:12px;margin-bottom:16px">Gardien des pertes : arrêt automatique à ${pct(D.reglages.limite_perte)}</div>
    <div class="ligne"><span>Plus grosse position</span><b>${pct(plusGros, false)}</b></div>
    <div class="barre" style="margin:8px 0 4px"><i style="width:${plusGros / D.reglages.max_position * 100}%;background:#ffb347"></i></div>
    <div class="gris" style="font-size:12px;margin-bottom:16px">Calculateur de mise : ${pct(D.reglages.max_position, false)} maximum par action</div>
    <div class="ligne"><span>Cash disponible</span><b>${eur(P.cash)}</b></div>
    <div class="info" style="margin-top:14px;font-size:12px">⏹ Pour tout arrêter : sur GitHub, onglet <b>Actions</b> → « Bot du soir » → <b>Disable workflow</b>.</div></div>
  </div>
  <div style="display:flex;gap:14px;align-items:flex-start;margin-bottom:14px">
   <div class="carte" style="flex:1"><h3>Positions</h3>${P.positions.length ? `<table><tr><th>Action</th><th>Quantité</th><th>Prix d'achat</th><th>Prix actuel</th><th>Valeur</th><th>Poids</th><th>Gain</th></tr>
    ${P.positions.map(p => `<tr><td><b>${esc(p.symbole)}</b> <span class="gris">${esc(NOMS[p.symbole])}</span></td><td>${p.quantite.toLocaleString('fr-FR')}</td><td>${p.prix_achat.toFixed(2)}</td><td>${p.prix_actuel.toFixed(2)}</td><td>${eur(p.valeur)}</td><td>${pct(p.poids, false)}</td><td class="${couleurSigne(p.gain)}">${pct(p.gain)}</td></tr>`).join('')}</table>` : '<div class="vide">Aucune position : tout est en cash.</div>'}
    <p class="gris" style="font-size:12px">Prix en euros. Le bot peut acheter des morceaux d'action (fractions), ce que proposent certains courtiers.</p></div>
   <div class="carte" style="width:320px"><h3>Comptable</h3><table>
    <tr><td class="gris">Gain brut</td><td class="${couleurSigne(P.gain)}">${eur(P.gain)}</td></tr>
    <tr><td class="gris">Frais payés</td><td>${eur(P.frais_total)}</td></tr>
    <tr><td class="gris">Impôt estimé (30 %)</td><td>${eur(P.impot_estime)}</td></tr>
    <tr><td><b>Gain net</b></td><td class="${couleurSigne(P.gain_net)}"><b>${eur(P.gain_net)}</b></td></tr></table></div>
  </div>
  <div class="carte"><h3>Ordres fictifs (avec l'explication)</h3>${P.ordres.length ? `<table><tr><th>Date</th><th>Action</th><th>Ordre</th><th>Montant</th><th>Frais</th><th>Agent</th><th>Pourquoi</th></tr>
   ${P.ordres.map(o => `<tr><td style="white-space:nowrap">${dateFr(o.date)}</td><td>${esc(o.symbole)}</td><td class="${o.ordre === 'ACHAT' ? 'vert' : 'rouge'}">${o.ordre}</td><td>${eur(o.montant)}</td><td class="gris" style="white-space:nowrap">${eur(o.frais)}</td><td style="white-space:nowrap">${esc(o.agent)}</td><td class="gris" style="font-size:12px">${esc(o.raison)}</td></tr>`).join('')}</table>` : '<div class="vide">Aucun ordre pour l\'instant.</div>'}</div>
  </div>`;
};

const lu = () => JSON.parse(localStorage.getItem('nebula-lecons') || '{}');
const journal = () => JSON.parse(localStorage.getItem('nebula-journal') || 'null') || [
  { date: '2026-12-10', titre: 'J\'ai compris le piège', texte: 'Sur des prix inventés au hasard, le bot trouvait quand même des stratégies à +40 %. Un bon résultat ne prouve rien tout seul : il faut vérifier sur une période jamais vue.', tags: 'surapprentissage' },
  { date: '2026-12-10', titre: 'Pourquoi les actions plutôt que les memecoins', texte: 'Plus liquides, moins d\'arnaques, et des décennies de données pour tester.', tags: 'marché' },
];
PAGES.apprendre = () => {
  const L = lu(), faites = window.LECONS.filter(l => L[l.id]).length;
  const jours = P.historique.length;
  const etapes = [['Comprendre', faites === window.LECONS.length ? 'ok' : 'cours', `${faites}/${window.LECONS.length} leçons`],
  ['Un bot qui teste des stratégies', 'ok', `${D.strategies.length - 1} stratégies`], ['Backtest sur le passé', 'ok', 'entraînement + vérification'],
  ['Argent fictif (3 mois minimum)', jours >= 63 ? 'ok' : 'cours', `jour ${jours} / 63`], ['Petit capital réel', 'non', 'pas avant la fin de l\'étape 3'], ['Et ensuite ?', 'non', '']];
  return `<div class="contenu"><h1>📚 Apprendre & journal</h1><p class="sous">Comprendre avant de gagner. Coche « J'ai compris » à la fin de chaque leçon.</p>
  <div style="display:flex;gap:14px;align-items:flex-start">
   <div style="width:440px;display:flex;flex-direction:column;gap:14px">
    <div class="carte"><h3>Feuille de route</h3>${etapes.map((e, i) => `<div class="ligne" style="padding:7px 0"><span>${e[1] === 'ok' ? '✅' : e[1] === 'cours' ? '🔵' : '⚪'} Étape ${i} · ${e[0]}</span><span class="gris" style="font-size:12px">${e[2]}</span></div>`).join('')}</div>
    <div class="carte"><h3>Leçons · ${faites} / ${window.LECONS.length}</h3><div class="barre" style="margin-bottom:8px"><i style="width:${faites / window.LECONS.length * 100}%;background:#7bd88f"></i></div>
     ${window.LECONS.map(l => `<details class="lecon"><summary><span>${L[l.id] ? '✅' : '⚪'} ${l.titre}</span><span class="gris">▾</span></summary><div class="corps">${l.html}<label style="display:block;margin-top:10px;cursor:pointer"><input type="checkbox" data-lecon="${l.id}" ${L[l.id] ? 'checked' : ''}> J'ai compris</label></div></details>`).join('')}</div>
   </div>
   <div style="flex:1;display:flex;flex-direction:column;gap:14px">
    <div class="carte"><div class="ligne"><h3>Mon journal</h3><button class="btn2" id="export">⬇ Exporter pour Obsidian (.md)</button></div>
     <div style="display:flex;flex-direction:column;gap:8px;margin-bottom:10px"><input id="j-titre" placeholder="Titre (ex. Ce que j'ai compris aujourd'hui)"><textarea id="j-texte" rows="3" placeholder="Écris avec tes mots…"></textarea><div class="ligne"><input id="j-tags" placeholder="mots-clés (ex. frais, risque)" style="flex:1"><button class="btn" id="j-ajouter">+ Ajouter</button></div></div>
     ${journal().map((j, i) => `<div style="padding:12px 0;border-top:1px solid #1a1c28"><div class="ligne"><span class="gris" style="font-size:12px">${dateFr(j.date)}</span><span class="gris" style="cursor:pointer;font-size:12px" data-suppr="${i}">supprimer</span></div><div style="font-weight:600;font-size:15px;margin:4px 0">${esc(j.titre)}</div><div style="color:#b8bac6;line-height:1.5;white-space:pre-wrap">${esc(j.texte)}</div>${j.tags ? `<div style="margin-top:6px">${j.tags.split(',').map(t => `<span class="badge b-or">#${esc(t.trim())}</span>`).join(' ')}</div>` : ''}</div>`).join('')}
     <p class="gris" style="font-size:11px">Le journal est enregistré dans ton navigateur, sur cet ordinateur. Pense à l'exporter de temps en temps.</p></div>
    <div class="carte" style="background:#BA68C812;border-color:#BA68C855"><h3>💬 Questions fréquentes (Explicateur)</h3>
     ${window.FAQ.map(([q, r]) => `<details class="lecon"><summary><span>${q}</span><span class="gris">▾</span></summary><div class="corps">${r}</div></details>`).join('')}</div>
   </div></div></div>`;
};

// ---------------------------------------------------------------- navigation
function afficher() {
  const [onglet, param] = (location.hash.slice(1) || 'accueil').split('/');
  const t = PAGES[onglet] ? onglet : 'accueil';
  if (galaxie) { galaxie.arreter(); galaxie = null }
  $('#nav').innerHTML = '<div class="logo"><i></i>Nébula</div>' + MENU.map(m => `<a href="#${m[0]}" class="${m[0] === t ? 'on' : ''}">${m[1]} ${m[2]}</a>`).join('') +
    `<div class="bas">Mode : <b>● argent fictif</b><br>Prix du ${dateFr(D.rapport_donnees.fin)}<br>Calculé le ${new Date(D.genere_le).toLocaleString('fr-FR', { dateStyle: 'short', timeStyle: 'short' })}</div>`;
  $('#main').innerHTML = (D.mode === 'demo' ? '<div class="bandeau">MODE DÉMO · prix inventés, en attendant le premier vrai calcul</div>' : '') + PAGES[t](param);
  if (t === 'accueil') lancerGalaxie();
  activerGraphes();
  document.querySelectorAll('[data-lien]').forEach(el => el.onclick = () => location.hash = el.dataset.lien);
  document.querySelectorAll('[data-agent]').forEach(el => el.onclick = () => location.hash = '#agents/' + encodeURIComponent(el.dataset.agent));
  document.querySelectorAll('[data-fam]').forEach(el => el.onclick = () => { filtreFamille = el.dataset.fam || null; afficher() });
  const sel = $('#choix-strat'); if (sel) sel.onchange = () => location.hash = '#backtests/' + sel.value;
  document.querySelectorAll('[data-lecon]').forEach(el => el.onchange = () => { const L = lu(); L[el.dataset.lecon] = el.checked; localStorage.setItem('nebula-lecons', JSON.stringify(L)); afficher() });
  const aj = $('#j-ajouter'); if (aj) aj.onclick = () => {
    const titre = $('#j-titre').value.trim(), texte = $('#j-texte').value.trim(); if (!titre && !texte) return;
    const j = journal(); j.unshift({ date: new Date().toISOString().slice(0, 10), titre: titre || 'Sans titre', texte, tags: $('#j-tags').value.trim() });
    localStorage.setItem('nebula-journal', JSON.stringify(j)); afficher();
  };
  document.querySelectorAll('[data-suppr]').forEach(el => el.onclick = () => { const j = journal(); j.splice(+el.dataset.suppr, 1); localStorage.setItem('nebula-journal', JSON.stringify(j)); afficher() });
  const ex = $('#export'); if (ex) ex.onclick = () => {
    const md = journal().map(j => `## ${j.date} · ${j.titre}\n\n${j.texte}\n\n${j.tags ? j.tags.split(',').map(t => '#' + t.trim().replace(/\s+/g, '-')).join(' ') : ''}\n`).join('\n');
    const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob(['# Journal Nébula\n\n' + md], { type: 'text/markdown' })); a.download = 'Journal Nébula.md'; a.click();
  };
}
addEventListener('hashchange', afficher);
afficher();
