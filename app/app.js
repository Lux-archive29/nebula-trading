// Nébula : l'app lit window.NEBULA (écrit chaque soir par le bot) et affiche 6 onglets.
const D = window.NEBULA;
const $ = s => document.querySelector(s);
const pct = (x, signe = true) => x == null ? '—' : (signe && x > 0 ? '+' : '') + (x * 100).toFixed(1).replace('.', ',') + ' %';
const eur = x => x.toLocaleString('fr-FR', { minimumFractionDigits: 2, maximumFractionDigits: 2 }) + ' €';
const eur0 = x => Math.round(x).toLocaleString('fr-FR') + ' €';
const dateFr = s => new Date(s.length > 10 ? s : s + 'T12:00:00').toLocaleDateString('fr-FR', { day: 'numeric', month: 'short', year: 'numeric' });
const heureFr = s => new Date(s).toLocaleString('fr-FR', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' });
const usd = x => Math.round(x).toLocaleString('fr-FR') + ' $';
const B = window.NEBULA_BTC || null;
if (B) {
  D.familles.push({ nom: 'Labo BTC', couleur: '#FF9F43', description: 'Ils inventent, testent et améliorent des stratégies BTC jour et nuit.' });
  const ch = B.champion, pfB = B.portefeuille;
  [['Collecteur crypto', 'Télécharge les bougies d\'une heure du BTC et de l\'ETH depuis 2019 (API publiques, sans compte).', `Dernier prix ${usd(B.prix.dernier)} (${(B.prix.variation_24h * 100).toFixed(1).replace('.', ',')} % sur 24 h)`],
   ['Générateur de stratégies', 'Invente des stratégies au hasard dans 11 techniques et les note sur BTC et ETH, 2020-2023.', `${B.compteurs.testees.toLocaleString('fr-FR')} stratégies essayées`],
   ['Éleveur', 'Mélange et modifie un peu les meilleures stratégies pour en créer de nouvelles, génération après génération.', `${B.compteurs.generations.toLocaleString('fr-FR')} générations`],
   ['Juge de validation', 'Choisit le champion sur 2024, une année que l\'évolution ne voit pas.', ch ? `Champion : ${ch.nom}` : 'Pas encore de champion'],
   ['Examinateur 2025', 'Fait passer l\'examen final sur 2025. Ne sert jamais à choisir : il dit seulement la vérité.', ch && ch.stats.examen ? `Champion à l'examen : ${(ch.stats.examen.rendement * 100).toFixed(1).replace('.', ',')} %` : '—'],
   ['Testeur de robustesse', 'Bouge les réglages du champion de 15 % pour voir s\'il tient encore.', ch && ch.robustesse && ch.robustesse.ratio != null ? `Garde ${Math.round(ch.robustesse.ratio * 100)} % de sa note` : '—'],
   ['Trader BTC fictif', 'Applique le champion en direct, toutes les heures, avec 10 000 $ fictifs.', `${usd(pfB.valeur)} · ${pfB.btc > 0 ? 'en BTC' : 'en cash'}`],
   ['Rapporteur', 'Écrit le compte rendu : ce qui marche très bien, ce qui marche, ce qu\'il faut améliorer.', `${B.rapport.tres_bien.length} très bien · ${B.rapport.ameliorer.length} à améliorer`],
  ].forEach(([nom, role, sortie]) => D.agents.push({ nom, famille: 'Labo BTC', actif: true, role, sortie, signal: null }));
}
const num = x => x.toFixed(2).replace('.', ',');
const couleurSigne = x => x > 0 ? 'vert' : x < 0 ? 'rouge' : 'gris';
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const FAM = Object.fromEntries(D.familles.map(f => [f.nom, f]));
const NOMS = Object.fromEntries(D.univers.map(u => [u.symbole, u.nom]));
const STRAT = Object.fromEntries(D.strategies.map(s => [s.id, s]));
const REF = STRAT.reference;
const P = D.portefeuille;

const MENU = [['accueil', '🕳️', 'Accueil'], ['agents', '🤖', 'Agents'], ['§', 'BTC · Labo 24 h/24'], ['compte', '📋', 'Compte rendu'], ['labo', '🧬', 'Labo BTC'], ['entrainement', '🥋', 'Entraînement du champion'], ['btc', '🏁', 'Écurie en direct'],
  ['§', 'Actions'], ['strategies', '🧠', 'Stratégies'], ['backtests', '⏪', 'Backtests'], ['portefeuille', '💼', 'Portefeuille actions'], ['§', ''], ['apprendre', '📚', 'Apprendre & journal']];
let galaxie = null;

// ---------------------------------------------------------------- graphique
const GRAPHES = {};
function graphe(id, dates, series, opt = {}) {
  const w = 1000, h = opt.h || 260;
  const tout = series.flatMap(s => s.valeurs), mi = Math.min(...tout), ma = Math.max(...tout), marge = (ma - mi) * .08 || 1;
  const X = i => i / Math.max(1, dates.length - 1) * w, Y = v => h - (v - mi + marge) / (ma - mi + 2 * marge) * h;
  let s = `<svg viewBox="0 0 ${w} ${h}" preserveAspectRatio="none" style="display:block;width:100%;height:${h}px">`;
  for (let k = 1; k < 4; k++) s += `<line x1="0" x2="${w}" y1="${h * k / 4}" y2="${h * k / 4}" stroke="#1a1c28"/>`;
  (opt.zones || []).forEach(z => {
    const i = dates.findIndex(d => d >= z.debut), j = dates.findIndex(d => d > z.fin);
    if (i < 0) return; const x1 = X(i), x2 = j < 0 ? w : X(j);
    s += `<rect x="${x1}" y="0" width="${x2 - x1}" height="${h}" fill="${z.couleur}"/>`;
  });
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
  else if (opt.zones) etiquettes = `<div style="font-size:11px;margin-top:6px;display:flex;gap:16px;flex-wrap:wrap"><span class="gris">${dateFr(dates[0])} → ${dateFr(dates[dates.length - 1])}</span>${opt.zones.map(z => `<span><span class="pt" style="background:${z.couleur.replace(/[0-9a-f]{2}$/i, '')}"></span>${z.nom}</span>`).join('')}</div>`;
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
  const tous = D.activite.map(a => ({ ...a, cle: a.date + 'T23:59' })).concat(B ? B.activite.map(a => ({ famille: 'Labo BTC', texte: a.texte, detail: a.detail, date: a.t, cle: a.t })) : [])
    .sort((a, b) => b.cle.localeCompare(a.cle));
  if (!tous.length) return '<div class="vide">Rien pour l\'instant.</div>';
  return '<div class="flux">' + tous.slice(0, n).map(a => `<div class="ev">${pointFam(a.famille)}<div>${esc(a.texte)}<small>${a.date.length > 10 ? heureFr(a.date) : dateFr(a.date)}${a.detail ? ' · ' + esc(a.detail.length > 140 ? a.detail.slice(0, 140) + '…' : a.detail) : ''}</small></div></div>`).join('') + '</div>';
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
     ${kpi('Actions fictives', eur0(P.valeur), `<span class="${couleurSigne(P.gain_pct)}">${pct(P.gain_pct)} depuis le ${dateFr(P.debut)}</span>`)}
     ${kpi('Actions : référence', pct(perfRef), P.gain_pct >= perfRef ? `<span class="vert">Le bot fait mieux de ${pct(P.gain_pct - perfRef, false).replace(' %', ' pt')}</span>` : `<span class="rouge">Le bot fait moins bien de ${pct(perfRef - P.gain_pct, false).replace(' %', ' pt')}</span>`)}
     ${B ? kpi('BTC fictif (en direct)', usd(B.portefeuille.valeur), `<span class="${couleurSigne(B.portefeuille.valeur - 10000)}">${pct(B.portefeuille.valeur / 10000 - 1)}</span> <span class="gris">· BTC seul : ${pct(B.portefeuille.reference / 10000 - 1)}</span>`) : ''}
     ${B ? kpi('Labo BTC', B.compteurs.generations.toLocaleString('fr-FR') + ' gén.', `<span class="gris">${B.compteurs.testees.toLocaleString('fr-FR')} stratégies essayées</span>`) : ''}
     ${kpi('Agents actifs', `${actifs} / ${D.agents.length}`, `<span class="gris">${D.agents.length - actifs} à construire</span>`)}
     ${kpi('Pire chute (actions)', pct(pireChute), `<span class="gris">Arrêt automatique à ${pct(D.reglages.limite_perte)}</span>`, pireChute < 0 ? 'rouge' : '')}
    </div>
    <div class="carte"><div class="ligne"><h3>Dernières actions des agents</h3><a class="gris" style="font-size:12px" href="#compte">compte rendu →</a></div>${fluxActivite(6)}</div>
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
  if (B) {
    B.temple.forEach(h => { noeuds.push({ id: 'b:' + h.id, groupe: 'temple', label: h.nom, detail: 'Validation : Sharpe ' + (h.stats.validation ? h.stats.validation.sharpe : '—'), taille: B.champion && h.id === B.champion.id ? 5 : 2.6, lien: '#labo' }); liens.push(['a:Éleveur', 'b:' + h.id]) });
    if (B.champion) liens.push(['b:' + B.champion.id, 'cerveau', true]);
  }
  const groupes = D.familles.map(f => ({ cle: f.nom, nom: 'Agents · ' + f.nom, couleur: f.couleur, unite: 'agents' }))
    .concat([{ cle: 'strat', nom: 'Stratégies', couleur: '#F06292', unite: 'testées' }, { cle: 'actions', nom: 'Actions suivies', couleur: '#ECEFF1', unite: 'actions' }, { cle: 'temple', nom: 'Temple BTC', couleur: '#FF9F43', unite: 'stratégies' }]);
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

// ---------------------------------------------------------------- BTC
const ZONES = () => [
  { debut: B.periodes.entrainement[0], fin: B.periodes.entrainement[1].slice(0, 10), couleur: '#ffffff08', nom: 'Entraînement (2020-2023)' },
  { debut: B.periodes.validation[0], fin: B.periodes.validation[1].slice(0, 10), couleur: '#4fc3f714', nom: 'Validation (2024)' },
  { debut: B.periodes.examen[0], fin: B.periodes.examen[1].slice(0, 10), couleur: '#ffb34712', nom: 'Examen final 2025 (jamais vu)' },
];
const pasEncore = () => '<div class="contenu"><h1>₿ Labo BTC</h1><div class="info">Le Labo BTC n\'a pas encore tourné. Le premier passage arrive dans moins d\'une heure.</div></div>';
const ligneStats = (nom, st, ref, cls = '') => !st ? '' : `<tr><td class="${cls}">${nom}</td><td class="${couleurSigne(st.rendement)}"><b>${pct(st.rendement)}</b></td><td class="gris">${ref ? pct(ref.rendement) : '—'}</td><td>${num(st.sharpe)}</td><td class="gris">${ref ? num(ref.sharpe) : '—'}</td><td class="rouge">${pct(st.pire_chute)}</td><td>${st.trades}</td><td>${Math.round(st.exposition * 100)} %</td></tr>`;
const tableStats = (stats, bh, titre = '') => `<table><tr><th>${titre || 'Période'}</th><th>Rendement</th><th>En gardant</th><th>Sharpe</th><th>En gardant</th><th>Pire chute</th><th>Allers-retours</th><th>Investi</th></tr>
  ${ligneStats('Entraînement · 2020-2023', stats.entrainement, bh.entrainement)}${ligneStats('Validation · 2024', stats.validation, bh.validation, 'bleu')}${ligneStats('Examen final · 2025', stats.examen, bh.examen, 'or')}${ligneStats('2026 (en cours)', stats.recent, bh.recent, 'gris')}</table>`;

PAGES.compte = () => {
  if (!B) return pasEncore();
  const R = B.rapport, ch = B.champion;
  const bloc = (titre, couleur, items, vide) => `<div class="carte" style="border-top:3px solid ${couleur}"><h3>${titre}</h3>${items.length ? items.map(i => `<div style="padding:9px 0;border-bottom:1px solid #1a1c28">${i.nom ? `<b>${esc(i.nom)}</b><br>` : ''}<span style="color:#b8bac6;line-height:1.5">${esc(i.texte || i)}</span></div>`).join('') : `<div class="vide">${vide}</div>`}</div>`;
  return `<div class="contenu"><h1>📋 Compte rendu du Labo BTC</h1>
  <p class="sous">Écrit automatiquement à chaque passage du Labo (toutes les heures). Dernière mise à jour : ${heureFr(B.genere_le)}. ${B.compteurs.passages} passage(s) depuis le début.</p>
  <div class="grille" style="grid-template-columns:repeat(4,1fr);margin-bottom:14px">
   ${kpi('Stratégies essayées', B.compteurs.testees.toLocaleString('fr-FR'), `<span class="gris">${B.compteurs.generations.toLocaleString('fr-FR')} générations</span>`)}
   ${ch ? kpi('Champion · validation 2024', pct(ch.stats.validation.rendement), `<span class="gris">en gardant : ${pct(B.buy_hold.validation.rendement)}</span>`, couleurSigne(ch.stats.validation.rendement)) : ''}
   ${ch && ch.stats.examen ? kpi('Champion · examen 2025', pct(ch.stats.examen.rendement), `<span class="gris">en gardant : ${pct(B.buy_hold.examen.rendement)}</span>`, couleurSigne(ch.stats.examen.rendement)) : ''}
   ${kpi('BTC fictif en direct', usd(B.portefeuille.valeur), `<span class="${couleurSigne(B.portefeuille.valeur - 10000)}">${pct(B.portefeuille.valeur / 10000 - 1)}</span> <span class="gris">depuis le ${dateFr(B.portefeuille.debut)}</span>`)}
  </div>
  <div class="carte" style="margin-bottom:14px"><h3>En résumé</h3>${R.resume.map(r => `<p style="margin:6px 0;line-height:1.5">${esc(r)}</p>`).join('')}</div>
  <div class="grille" style="grid-template-columns:1fr 1fr 1fr;margin-bottom:14px;align-items:start">
   ${bloc('🏆 Ce qui marche très bien', '#7bd88f', R.tres_bien, 'Rien encore ne gagne partout, y compris à l\'examen 2025. C\'est normal au début.')}
   ${bloc('👍 Ce qui marche', '#4fc3f7', R.marche, 'Pas encore de stratégie qui gagne en entraînement et en validation.')}
   ${bloc('🔧 À améliorer', '#ffb347', R.ameliorer.map(t => ({ texte: t })), 'Rien à signaler.')}
  </div>
  <div class="carte" style="margin-bottom:14px"><h3>Quelles familles de stratégies marchent sur BTC et ETH ?</h3><table><tr><th>Famille</th><th>Idée</th><th>Au temple</th><th>Note moyenne en validation</th><th>Meilleure</th></tr>
   ${R.familles.map(f => `<tr><td><b>${esc(f.nom)}</b></td><td class="gris" style="font-size:12px">${esc(f.idee)}</td><td>${f.nb}</td><td>${f.val_moyenne == null ? '—' : `<div style="display:flex;align-items:center;gap:8px"><div class="barre" style="width:120px"><i style="width:${Math.max(3, Math.min(100, (f.val_moyenne + 1) / 4 * 100))}%;background:${f.val_moyenne > 0 ? '#7bd88f' : '#ff7a7a'}"></i></div>${num(f.val_moyenne)}</div>`}</td><td style="font-size:12px">${esc(f.meilleur || '—')}</td></tr>`).join('')}</table></div>
  <div class="avert">⚠️ « Très bien » regarde aussi l'examen 2025 pour faire le bilan, mais l'examen ne sert <b>jamais</b> à choisir le champion. Même une stratégie « très bien » peut perdre demain : le passé ne garantit rien.</div>
  ${B.anciennes_versions && B.anciennes_versions.length ? `<div class="info" style="margin-top:14px">📜 Historique : la version 1 du Labo s'entraînait seulement sur BTC janvier-août 2024. Son champion gagnait +70 % à l'entraînement mais perdait à l'examen 2025 : il avait appris 2024 par cœur. Depuis la version 2, il s'entraîne sur BTC et ETH, 2020-2023.</div>` : ''}
  </div>`;
};

PAGES.labo = () => {
  if (!B) return pasEncore();
  const ch = B.champion, pr = B.progression;
  const rob = ch && ch.robustesse;
  return `<div class="contenu"><h1>🧬 Labo BTC</h1>
  <p class="sous">Toutes les heures, le Labo fait tourner des générations : il garde les meilleures stratégies, les mélange, les modifie un peu, ajoute quelques inconnues, et recommence. Il s'entraîne sur <b>BTC et ETH, 2020-2023</b> (hausse, krach de 2022, reprise). Une stratégie doit marcher sur les deux. Le Juge choisit le champion sur <b class="bleu">2024</b>, l'examen final se passe sur <b class="or">2025</b>.</p>
  ${pr.length > 1 ? `<div class="carte" style="margin-bottom:14px"><div class="ligne"><h3>Progression de l'entraînement</h3><div>${legende([['#7bd88f', 'Meilleure note à l\'entraînement'], ['#4fc3f7', 'Note du champion en validation']])}</div></div>
   ${graphe('prog', pr.map(p => p.t), [{ nom: 'Entraînement', valeurs: pr.map(p => p.meilleur_entrainement ?? 0), couleur: '#7bd88f' }, { nom: 'Champion (validation)', valeurs: pr.map(p => p.champion_validation ?? 0), couleur: '#4fc3f7' }], { h: 160, format: num })}
   <p class="gris" style="font-size:12px">Si la courbe verte monte et que la bleue ne suit pas, le Labo apprend 2024 par cœur : c'est le surapprentissage.</p></div>` : ''}
  ${ch ? `<div class="carte" style="margin-bottom:14px"><div class="ligne" style="align-items:flex-start"><div><h3>🏆 Champion actuel</h3><div style="font-size:20px;font-weight:600">${esc(ch.nom)}</div><p class="gris" style="line-height:1.5;margin:6px 0 12px">${esc(ch.explication)}</p></div>
    ${rob && rob.ratio != null ? `<div class="carte" style="width:260px;flex-shrink:0"><div class="gris" style="font-size:12px">Robustesse</div><div style="font-size:24px;font-weight:600" class="${rob.ratio >= .8 ? 'vert' : rob.ratio >= .5 ? 'or' : 'rouge'}">${Math.round(rob.ratio * 100)} %</div><div class="gris" style="font-size:12px">de sa note quand on bouge ses réglages de 15 %</div></div>` : ''}</div>
    ${graphe('champ', ch.courbe.dates, [{ nom: 'Garder BTC + ETH', valeurs: ch.courbe.reference, couleur: '#4fc3f7', epaisseur: 1.5, pointille: true }, { nom: 'Champion', valeurs: ch.courbe.strategie, couleur: '#ffb347', remplir: true }], { zones: ZONES(), format: x => 'x' + x.toFixed(2) })}
    <div style="margin-top:12px">${tableStats(ch.stats, B.buy_hold, 'Panier 50/50')}</div>
    ${ch.stats.actifs ? `<div class="grille" style="grid-template-columns:1fr 1fr;margin-top:14px">${Object.keys(ch.stats.actifs).map(a => `<div><h3>${a} seul</h3>${tableStats(ch.stats.actifs[a], B.buy_hold.actifs[a], a)}</div>`).join('')}</div>` : ''}</div>` : ''}
  <div class="carte"><h3>Temple de la renommée · les meilleures à l'entraînement</h3><table><tr><th>#</th><th>Stratégie</th><th>Famille</th><th>Entraînement</th><th class="bleu">Validation</th><th class="or">Examen 2025</th><th>Sharpe valid.</th><th>Allers-retours</th></tr>
   ${B.temple.map((h, i) => `<tr><td class="gris">${i + 1}</td><td>${ch && h.id === ch.id ? '🏆 ' : ''}<b>${esc(h.nom)}</b></td><td class="gris">${esc(B.familles[h.famille].nom)}</td>
    <td class="${couleurSigne(h.stats.entrainement.rendement)}">${pct(h.stats.entrainement.rendement)}</td><td class="${couleurSigne(h.stats.validation.rendement)}">${pct(h.stats.validation.rendement)}</td>
    <td class="${h.stats.examen ? couleurSigne(h.stats.examen.rendement) : 'gris'}">${h.stats.examen ? pct(h.stats.examen.rendement) : '—'}</td><td>${num(h.stats.validation.sharpe)}</td><td>${h.stats.entrainement.trades}</td></tr>`).join('')}
   <tr><td></td><td class="gris">Référence : garder BTC + ETH</td><td></td><td class="gris">${pct(B.buy_hold.entrainement.rendement)}</td><td class="gris">${pct(B.buy_hold.validation.rendement)}</td><td class="gris">${pct(B.buy_hold.examen.rendement)}</td><td class="gris">${num(B.buy_hold.validation.sharpe)}</td><td></td></tr></table></div>
  </div>`;
};

function carteConseil(K, E) {
  if (!K) return '';
  const bot = E.bots.find(b => b.type === 'conseil');
  const rd = s => s ? `<span class="${couleurSigne(s.rendement)}">${pct(s.rendement)}</span> <span class="gris" style="font-size:11px">chute ${pct(s.pire_chute)}</span>` : '—';
  const ligneDe = k => K.lignes.find(l => l.cle === k) || {};
  return `<div class="carte" style="margin-bottom:14px"><div class="ligne"><h3>🧑‍🏫 Le conseil des agents (méthodes d'ex-traders)</h3><a class="bleu" style="font-size:12px" href="https://claude.ai/artifact/6wAB7uSyhzV7X9XYc4rU3G" target="_blank" rel="noopener">la recherche ↗</a></div>
   <p class="gris" style="margin-top:0;line-height:1.5">Les grands traders gagnaient surtout grâce à leurs règles de défense, que la fatigue et le stress leur faisaient oublier. Le champion ne se fatigue jamais : six agents lui appliquent ces règles à chaque heure. <b>Le champion propose, les agents disposent</b> : droit d'entrer, taille, sortie. Leurs réglages sont ceux des pros, figés (on ne les règle pas sur le passé).</p>
   <div class="grille" style="grid-template-columns:repeat(auto-fill,minmax(300px,1fr));margin-bottom:14px">${Object.entries(K.agents).map(([k, a]) => { const l = ligneDe(k); return `<div class="carte" style="background:#0d0e15"><div class="ligne"><b>${esc(a.nom)}</b>${l.verdict_2024 === 'activé' ? '<span class="badge b-vert">activé (2024)</span>' : '<span class="badge b-gris">pas activé</span>'}</div>
     <div class="gris" style="font-size:12px;margin:4px 0">${esc(a.type)} · inspiré de ${esc(a.inspire)}</div><p style="font-size:13px;line-height:1.5;margin:6px 0">${esc(a.regle)}</p>
     <div class="gris" style="font-size:12px">Hors échantillon (2025-26) : ${l.confirme_hors == null ? '—' : l.confirme_hors ? '<span class="vert">améliore le champion</span>' : '<span class="rouge">n\'améliore pas</span>'} · t = ${l.t_hors == null ? '—' : num(l.t_hors)} (preuve à ${num(K.barre_t)})</div></div>`; }).join('')}</div>
   <h4 style="margin:6px 0">Banc d'essai : le champion avec et sans chaque agent (BTC + ETH, frais compris)</h4>
   <div style="overflow-x:auto"><table style="font-size:13px"><tr><th>Version</th><th>2024 (choix)</th><th>Examen 2025</th><th>2026</th><th>Témoin hasard 2025 avec cet agent</th><th>Décision sur 2024</th></tr>
   ${K.lignes.map(l => `<tr><td><b>${esc(l.nom)}</b></td><td>${rd(l.stats.validation)}</td><td>${rd(l.stats.examen)}</td><td>${rd(l.stats.recent)}</td><td>${rd(l.hasard.examen)} <span class="gris" style="font-size:11px">(seul ${pct(l.hasard_seul.examen.rendement)})</span></td><td>${l.verdict_2024 === 'activé' ? '<span class="vert">activé</span>' : l.verdict_2024 === 'pas activé' ? '<span class="gris">pas activé</span>' : '<span class="gris">' + esc(l.verdict_2024) + '</span>'}</td></tr>`).join('')}</table></div>
   <p class="gris" style="font-size:12px">Règle : un agent de défense est activé s'il réduit nettement la chute en 2024 sans abîmer le Sharpe ; un agent de sélection, s'il améliore le Sharpe 2024. L'examen 2025 et 2026 dit ensuite la vérité. S'il améliore aussi le témoin au hasard, c'est un vrai outil de gestion du risque, utile pour n'importe quelle stratégie.</p>
   ${bot ? `<h4 style="margin:14px 0 6px">Dernières décisions du conseil (bot « ${esc(bot.nom)} », en direct)</h4>${bot.decisions && bot.decisions.length ? `<table style="font-size:12px"><tr><th>Quand</th><th>Décision</th><th>Pourquoi</th></tr>${bot.decisions.map(d => `<tr><td style="white-space:nowrap">${heureFr(d.t)}</td><td class="${d.quoi === 'entrée' ? 'vert' : d.quoi === 'veto' ? 'rouge' : 'or'}">${esc(d.quoi)}</td><td>${esc(d.raison)}</td></tr>`).join('')}</table>` : '<div class="vide">Aucune décision sur les 30 derniers jours : le champion n\'a rien proposé.</div>'}` : ''}
  </div>`;
}

PAGES.btc = () => {
  if (!B) return pasEncore();
  const E = B.ecurie;
  if (!E) return '<div class="contenu"><h1>🏁 Écurie en direct</h1><div class="info">L\'écurie démarre au prochain passage du Labo (dans moins d\'une heure).</div></div>';
  const R = E.regles, S = E.signal, C = B.contexte || {};
  const COUL = ['#ffb347', '#b388ff', '#7bd88f', '#ff7aa8', '#4dd0e1', '#ffd54f', '#a1887f', '#90a4ae'];
  const couleur = (b, i) => b.type === 'garder' ? '#4fc3f7' : b.type === 'hasard' ? '#8a8c9c' : b.type === 'conseil' ? '#ffffff' : COUL[i % COUL.length];
  const sensTxt = s => s > 0 ? '<span class="vert">Acheté</span>' : s < 0 ? '<span class="rouge">Parie à la baisse</span>' : '<span class="gris">En attente</span>';
  const niv = p => `<span class="badge ${['', 'b-gris', 'b-bleu', 'b-vert', 'b-vert'][p.niveau]}" title="${esc(p.niveau_nom)}">Niveau ${p.niveau}</span>`;
  const ref = E.bots.find(b => b.type === 'garder') || E.bots[0];
  const dates = ref.courbe.map(x => x[0]);
  const series = E.bots.map((b, i) => { const m = Object.fromEntries(b.courbe); let last = 10000; return { nom: b.nom, couleur: couleur(b, i), epaisseur: b.type === 'strategie' || b.type === 'conseil' ? 2 : 1.3, pointille: b.type === 'garder' || b.type === 'hasard', valeurs: dates.map(d => (last = m[d] ?? last)) }; });
  const ordreCls = S.ordre === 'ACHAT' ? 'vert' : S.ordre === 'ATTENTE' ? 'or' : 'rouge';
  return `<div class="contenu"><div class="ligne" style="align-items:flex-start"><div><h1>🏁 Écurie en direct</h1>
   <p class="sous">Plusieurs bots tradent le vrai cours du BTC toutes les heures, chacun avec ${usd(R.capital)} fictifs. Chacun doit <b>prouver</b> son avantage, trade après trade, contre deux témoins : « Garder » et « Hasard ».</p></div>
   <span class="badge b-vert" style="font-size:13px;padding:6px 14px">● Argent fictif · aucun risque</span></div>
  <div class="grille" style="grid-template-columns:2fr 1fr 1fr;margin-bottom:14px">
   <div class="carte" style="border-color:#3a3320"><div class="l gris" style="font-size:12px;text-transform:uppercase;letter-spacing:.08em">Ordre de l'écosystème, maintenant</div>
    <div class="${ordreCls}" style="font-size:34px;font-weight:700;margin:6px 0">${S.ordre}</div>
    <div class="gris" style="font-size:13px">Vote des bots actifs, pondéré par leur niveau de preuve (score ${num(S.score)}, de −1 à +1). BTC à ${usd(B.prix.dernier)}.</div>
    ${S.avertissement ? `<div class="info" style="margin-top:10px">⚠️ ${esc(S.avertissement)}</div>` : ''}</div>
   ${C.fg ? kpi('Peur ou euphorie (crypto)', `${C.fg.valeur} / 100`, `<span class="gris">${esc(C.fg.mot)} · Fear & Greed du ${dateFr(C.fg.date)}</span>`, C.fg.valeur < 45 ? 'rouge' : C.fg.valeur > 55 ? 'vert' : '') : kpi('Peur ou euphorie (crypto)', '—', '<span class="gris">source indisponible</span>')}
   ${C.tension ? kpi('Tension dans l\'actualité mondiale', num(C.tension.valeur), `<span class="gris">${esc(C.tension.mot)} · guerre, sanctions, droits de douane (GDELT, ${dateFr(C.tension.date)})</span>`, C.tension.valeur > 1 ? 'rouge' : '') : kpi('Tension dans l\'actualité mondiale', '—', '<span class="gris">source indisponible</span>')}
  </div>
  <div class="carte" style="margin-bottom:14px"><div class="ligne"><h3>Valeur de chaque bot</h3><div>${legende(E.bots.map((b, i) => [couleur(b, i), b.type === 'strategie' ? b.nom.split(' · ')[0] : b.type === 'conseil' ? '+ conseil des agents' : b.nom]))}</div></div>
   ${dates.length > 1 ? graphe('ecurie', dates, series, { h: 240, format: usd }) : '<div class="vide" style="padding:50px">Les courbes apparaissent après le 2e passage (dans une heure).</div>'}</div>
  <div class="carte" style="margin-bottom:14px"><h3>📒 Carnet de preuves</h3>
   <p class="gris" style="margin-top:0;line-height:1.5">On ne juge pas un bot à son taux de réussite, mais à son <b>gain moyen par trade après frais</b> et à sa statistique <b>t</b> (au-dessus de 3 = le hasard n'explique plus le résultat). La mise ne monte qu'avec le niveau de preuve.</p>
   <div style="overflow-x:auto"><table style="font-size:13px"><tr><th>Bot</th><th>Position</th><th>Valeur</th><th>Trades</th><th>Gain moyen / trade</th><th>t</th><th>Trades encore nécessaires</th><th>Réussite (prudente)</th><th>Valeur à 24 h</th><th>Niveau</th><th>Mise</th><th>Pire chute 1 fois sur 20</th></tr>
   ${E.bots.map((b, i) => { const p = b.preuves, mc = b.monte_carlo; return `<tr><td><span class="pt" style="background:${couleur(b, i)}"></span><b>${esc(b.nom)}</b>${b.statut !== 'actif' ? ` <span class="badge b-rouge">${esc(b.statut)}</span>` : ''}</td>
    <td>${sensTxt(b.sens)}${b.position.latent != null ? ` <span class="${couleurSigne(b.position.latent)}">${pct(b.position.latent)}</span>` : ''}</td>
    <td>${usd(b.valeur)} <span class="${couleurSigne(p.perf)}">${pct(p.perf)}</span></td><td>${p.n}</td>
    <td class="${couleurSigne(p.gain_moyen)}">${p.n ? pct(p.gain_moyen) : '—'}</td><td>${p.n > 1 ? num(p.t) : '—'}</td>
    <td class="gris">${b.type === 'garder' ? '—' : p.trades_necessaires ? p.trades_necessaires.toLocaleString('fr-FR') : p.n >= 2 ? 'aucun avantage visible' : 'pas encore de trade'}</td>
    <td class="gris">${p.n ? Math.round(p.reussite_prudente * 100) + ' %' : '—'}</td><td class="${couleurSigne(p.clv24 || 0)}">${p.clv24 == null ? '—' : pct(p.clv24)}</td>
    <td>${b.type === 'strategie' || b.type === 'conseil' ? niv(p) : '<span class="gris">témoin</span>'}</td><td>${b.type === 'garder' ? '100 %' : b.type === 'conseil' ? '<span title="taille fixée par le Gardien du risque">1 % de risque</span>' : Math.round(p.mise * 100) + ' %'}</td>
    <td class="rouge" title="${mc ? esc('Monte-Carlo sur ' + mc.base + ' : 1 fois sur 20, la chute dépasse ce chiffre sur ' + mc.trades + ' trades') : ''}">${mc ? pct(mc.pire_chute_1_sur_20) : '—'}</td></tr>`; }).join('')}</table></div>
   <p class="gris" style="font-size:12px;margin-bottom:0">Niveaux : 1 = taux de réussite seulement · 2 = profit après au moins 10 trades · 3 = avantage prouvé (t > 3 sur au moins 30 trades) · 4 = niveau 3 + bat les deux témoins + valeur à 24 h positive. « Réussite prudente » : le taux de réussite ramené vers 50 % tant qu'il y a peu de trades. « Valeur à 24 h » : en moyenne, de combien le prix est allé dans le bon sens 24 h après l'entrée.</p></div>
  ${carteConseil(B.conseil, E)}
  <div class="grille" style="grid-template-columns:repeat(auto-fill,minmax(440px,1fr));margin-bottom:14px">${E.bots.map((b, i) => `<div class="carte"><div class="ligne"><b><span class="pt" style="background:${couleur(b, i)}"></span>${esc(b.nom)}</b>${b.type === 'strategie' || b.type === 'conseil' ? niv(b.preuves) : '<span class="badge b-gris">témoin</span>'}</div>
    <p style="font-size:13px;line-height:1.5;color:#b8bac6">${esc(b.explication)}</p>
    <p class="gris" style="font-size:12px">${b.origine ? esc(b.origine) + ' · ' : ''}dans l'écurie depuis le ${dateFr(b.debut)} · ${sensTxt(b.sens)}${b.position.depuis ? ' depuis le ' + heureFr(b.position.depuis) + ' à ' + usd(b.position.prix_entree) : ''}</p>
    ${b.monte_carlo ? `<p class="gris" style="font-size:12px">Monte-Carlo (${esc(b.monte_carlo.base)}, mise ${Math.round(b.monte_carlo.mise * 100)} %, ${b.monte_carlo.trades} trades) : scénario médian <span class="${couleurSigne(b.monte_carlo.median)}">${pct(b.monte_carlo.median)}</span>, 1 fois sur 20 pire que <span class="rouge">${pct(b.monte_carlo.p5)}</span>, chance de finir en perte ${Math.round(b.monte_carlo.chance_perte * 100)} %.</p>` : ''}
    ${b.trades.length ? `<table style="font-size:12px"><tr><th>Entrée</th><th>Sens</th><th>Mise</th><th>Sortie</th><th>Résultat net</th><th>À 24 h</th></tr>${b.trades.slice(0, 6).map(t => `<tr><td>${heureFr(t.t_entree)}<div class="gris">${usd(t.prix_entree)}</div></td><td>${t.sens > 0 ? '<span class="vert">achat</span>' : '<span class="rouge">baisse</span>'}</td><td>${usd(t.mise)}</td><td>${t.t_sortie ? heureFr(t.t_sortie) + `<div class="gris">${esc(t.raison_sortie)}</div>` : '<span class="gris">en cours</span>'}</td><td class="${t.resultat == null ? 'gris' : couleurSigne(t.resultat)}">${t.resultat == null ? '—' : pct(t.resultat)}</td><td class="${couleurSigne(t.clv24 || 0)}">${t.clv24 == null ? '—' : pct(t.clv24)}</td></tr>`).join('')}</table>` : '<div class="vide">Aucun trade pour l\'instant.</div>'}</div>`).join('')}</div>
  <div class="carte" style="margin-bottom:14px"><h3>Derniers ordres de l'écurie</h3>${E.ordres.length ? `<table style="font-size:13px"><tr><th>Quand</th><th>Bot</th><th>Ordre</th><th>Prix</th><th>Montant</th><th>Résultat net</th></tr>
   ${E.ordres.slice(0, 25).map(o => `<tr><td style="white-space:nowrap">${heureFr(o.t)}</td><td>${esc(o.bot)}</td><td class="${o.ordre === 'ACHAT' || o.ordre.startsWith('RACHAT') ? 'vert' : 'rouge'}">${esc(o.ordre)}</td><td>${usd(o.prix)}</td><td>${usd(o.montant)}</td><td class="${o.resultat == null ? 'gris' : couleurSigne(o.resultat)}">${o.resultat == null ? '—' : pct(o.resultat)}</td></tr>`).join('')}</table>` : '<div class="vide">Aucun ordre pour l\'instant.</div>'}</div>
  <div class="carte"><h3>📜 Le manuel du bot (règles écrites à l'avance, au calme)</h3>
   <ol style="line-height:1.7;font-size:14px;margin:0;padding-left:20px">
    <li><b>Argent fictif uniquement.</b> Pas d'argent réel tant qu'aucun bot n'a atteint le niveau 4 pendant plusieurs mois. Jamais d'effet de levier, jamais d'argent dont on a besoin.</li>
    <li><b>Mise prudente.</b> ${Math.round(R.mise_depart * 100)} % du capital par trade tant que rien n'est prouvé. Au niveau 3, un quart de Kelly calculé sur les trades en direct, plafonné à ${Math.round(R.mise_max * 100)} %.</li>
    <li><b>Coupe-circuit.</b> Un bot qui perd ${Math.round(-R.coupe_circuit * 100)} % s'arrête tout seul et passe « à analyser ». On ne le modifie pas dans la panique.</li>
    <li><b>Parier à la baisse : avec un stop.</b> Chaque pari à la baisse a un stop (${Math.round(R.stop_baisse * 100)} % par défaut) et paie un coût d'emprunt de ${(R.emprunt_8h * 100).toFixed(2).replace('.', ',')} % toutes les 8 h. Frais : ${(R.frais * 100).toFixed(2).replace('.', ',')} % par ordre.</li>
    <li><b>Pas de fiche, pas de trade.</b> Chaque bot affiche pourquoi il devrait marcher (son explication) et la preuve qu'il marche (son carnet). Il est retiré s'il reste sans avantage visible après le nombre de trades prévu.</li>
    <li><b>Beaucoup d'essais trompent.</b> Le Labo a testé ${B.ecurie.barre_hasard.tests.toLocaleString('fr-FR')} stratégies. À ce niveau, le hasard seul peut fabriquer un champion avec t ≈ ${num(B.ecurie.barre_hasard.t_hasard)} sur ses données d'entraînement. Seul le trading en direct, sur des cours que personne n'a vus, peut trancher.</li>
    <li><b>Un nouveau champion n'entre dans l'écurie</b> que s'il est solide en 2024 sur BTC <b>et</b> ETH et qu'il résiste quand on bouge ses réglages (un plateau, pas un pic).</li>
   </ol></div>
  </div>`;
};

// ---------------------------------------------------------------- entraînement du champion
const jourAn = d => new Date(d).toLocaleDateString('fr-FR', { day: 'numeric', month: 'short', year: 'numeric' });
function grapheTrade(dates, prix, trades, opt = {}) {
  const w = 1000, h = opt.h || 200, mi = Math.min(...prix), ma = Math.max(...prix), m = (ma - mi) * .08 || 1;
  const X = i => i / Math.max(1, prix.length - 1) * w, Y = v => h - (v - mi + m) / (ma - mi + 2 * m) * h;
  const Xp = i => (i / Math.max(1, prix.length - 1) * 100).toFixed(2) + '%', Yp = v => (Y(v) / h * 100).toFixed(2) + '%';
  let s = `<svg viewBox="0 0 ${w} ${h}" preserveAspectRatio="none" style="display:block;width:100%;height:${h}px">`;
  for (let k = 1; k < 4; k++) s += `<line x1="0" x2="${w}" y1="${h * k / 4}" y2="${h * k / 4}" stroke="#1a1c28"/>`;
  trades.forEach(t => { const x1 = X(t.entree), x2 = X(t.sortie ?? prix.length - 1); s += `<rect x="${x1}" y="0" width="${Math.max(1, x2 - x1)}" height="${h}" fill="${t.resultat >= 0 ? '#7bd88f1c' : '#ff7a7a1c'}"/>` });
  s += `<polyline points="${prix.map((v, i) => `${X(i).toFixed(1)},${Y(v).toFixed(1)}`).join(' ')}" fill="none" stroke="#e8e8ee" stroke-width="1.4" vector-effect="non-scaling-stroke"/></svg>`;
  let marques = '';
  (opt.phases || []).forEach(p => marques += `<div style="position:absolute;left:${Xp(p.debut)};top:2px;font-size:10px;color:#6c6e7e;border-left:1px dashed #333;padding-left:4px;height:100%">${esc(p.nom)}</div>`);
  trades.forEach(t => {
    marques += `<div title="Achat" style="position:absolute;left:${Xp(t.entree)};top:${Yp(prix[t.entree])};transform:translate(-50%,-50%);width:11px;height:11px;border-radius:50%;background:#7bd88f;border:2px solid #05060a"></div>`;
    if (t.sortie != null) marques += `<div title="Vente" style="position:absolute;left:${Xp(t.sortie)};top:${Yp(prix[t.sortie])};transform:translate(-50%,-50%);width:11px;height:11px;border-radius:2px;background:#ff7a7a;border:2px solid #05060a"></div>`;
  });
  return `<div style="position:relative">${s}${marques}</div><div class="ligne gris" style="font-size:11px;margin-top:4px"><span>${opt.debut || ''}</span><span><span class="pt" style="background:#7bd88f"></span>achat <span class="pt" style="background:#ff7a7a;border-radius:2px;margin-left:10px"></span>vente</span><span>${opt.fin || ''}</span></div>`;
}

function carteAntigravity(A) {
  if (!A) return '';
  const r = x => x == null ? '—' : `<span class="${couleurSigne(x)}">${pct(x)}</span>`;
  const badge = st => st === 'branchée' || st === 'testée' ? '<span class="badge b-vert">' + st + '</span>' : '<span class="badge b-rouge">' + st + '</span>';
  const vide = !A.techniques.length && !A.propositions.length;
  return `<div class="carte" style="margin-bottom:14px"><div class="ligne"><h3>🛰️ Renforts Antigravity</h3><span class="gris" style="font-size:12px">dossier antigravity/ du dépôt</span></div>
   <p class="gris" style="margin-top:0;line-height:1.5">Antigravity cherche des idées pour booster le champion et les dépose dans le dépôt. Le Labo les contrôle (pas de triche, pas de regard vers le futur) puis leur fait passer <b>exactement le même examen</b> : entraînement 2020-2023, choix sur 2024, examen 2025.</p>
   ${vide ? '<div class="vide">Antigravity n\'a encore rien envoyé. Dès qu\'un fichier arrive dans antigravity/techniques/ ou antigravity/propositions/, il apparaît ici au passage suivant.</div>' : ''}
   ${A.techniques.length ? `<h4 style="margin:12px 0 6px">Nouvelles techniques</h4><table><tr><th>Technique</th><th>État</th><th>Au temple</th><th>Meilleure version (entraînement · 2024 · examen 2025)</th></tr>${A.techniques.map(t => `<tr><td><b>${esc(t.nom)}</b>${t.est_champion ? ' 🏆' : ''}<div class="gris" style="font-size:12px">${esc(t.idee || '')}${t.source ? ` · <a class="bleu" href="${esc(t.source)}" target="_blank" rel="noopener">source ↗</a>` : ''}</div></td><td>${badge(t.statut)}${t.raison ? `<div class="gris" style="font-size:12px">${esc(t.raison)}</div>` : ''}</td><td>${t.nb_temple ?? '—'}</td><td>${t.meilleur ? `${r(t.meilleur.rendements.entrainement)} · ${r(t.meilleur.rendements.validation)} · ${r(t.meilleur.rendements.examen)}` : '—'}</td></tr>`).join('')}</table>` : ''}
   ${A.propositions.length ? `<h4 style="margin:16px 0 6px">Réglages proposés</h4><table><tr><th>Proposition</th><th>Point faible visé</th><th>Entraînement</th><th>2024</th><th>Examen 2025</th><th>Bat le champion en 2024 ?</th></tr>${A.propositions.map(p => `<tr><td><b>${esc(p.titre)}</b><div class="gris" style="font-size:12px">${esc(p.nom || p.raison || '')}</div><div style="font-size:12px;color:#b8bac6">${esc(p.pourquoi || '')}</div></td><td style="font-size:12px">${esc(p.point_faible || '')}</td>${p.rendements ? `<td>${r(p.rendements.entrainement)}</td><td>${r(p.rendements.validation)}</td><td>${r(p.rendements.examen)}</td><td>${p.bat_champion ? '<span class="vert">Oui</span>' : '<span class="rouge">Non</span>'}</td>` : `<td colspan="4">${badge(p.statut)}</td>`}</tr>`).join('')}</table>` : ''}
  </div>`;
}

PAGES.entrainement = () => {
  if (!B || !B.entrainement_champion) return pasEncore();
  const E = B.entrainement_champion, T = E.terrain, S = E.stats_reels, ch = B.champion;
  const statut = b => !b.nb_temple ? '<span class="badge b-gris">pas encore retenue</span>' : b.meilleur && b.meilleur.score_val > 0.5 ? '<span class="badge b-vert">prometteuse</span>' : b.meilleur && b.meilleur.score_val > 0 ? '<span class="badge b-bleu">en test</span>' : '<span class="badge b-rouge">ne marche pas encore</span>';
  return `<div class="contenu"><h1>🥋 Entraînement du champion</h1>
  <p class="sous">Le champion <b class="or">${esc(ch.nom)}</b> s'entraîne ici. Il ne voit jamais ces pages pour décider : elles servent à <b>toi</b>, pour comprendre comment il trade. En parallèle, il continue de trader le BTC en direct (onglet ₿).</p>
  <div class="carte" style="margin-bottom:14px"><div class="ligne"><h3>🎮 Terrain d'entraînement : un marché totalement inventé</h3><span class="gris" style="font-size:12px">nouveau terrain chaque jour</span></div>
   <p class="gris" style="margin-top:0;line-height:1.5">Un faux marché avec des phases de hausse, de krach, de stagnation… Le champion y applique exactement ses règles. Zones vertes = trades gagnants, zones rouges = trades perdants.</p>
   ${grapheTrade(T.dates, T.prix, T.trades, { phases: T.phases, h: 240, debut: 'Jour 1', fin: 'Jour ' + Math.round(T.prix.length * 4 / 24) })}
   <div class="grille" style="grid-template-columns:repeat(4,1fr);margin-top:14px">
    ${kpi('Trades', T.nb, `<span class="gris">${T.gagnants} gagnants · ${T.nb - T.gagnants} perdants</span>`)}
    ${kpi('Résultat du champion', pct(T.gain), '<span class="gris">frais compris</span>', couleurSigne(T.gain))}
    ${kpi('Si on avait juste gardé', pct(T.garder), '<span class="gris">sur le même faux marché</span>', couleurSigne(T.garder))}
    ${kpi('Verdict', T.gain > T.garder ? '<span class="vert" style="font-size:18px">Mieux que garder</span>' : '<span class="rouge" style="font-size:18px">Moins bien que garder</span>', '<span class="gris">sur ce terrain-là seulement</span>')}
   </div></div>
  <div class="carte" style="margin-bottom:14px"><h3>📈 Ses vrais trades sur le BTC (2025-2026, jamais vus pendant l'entraînement)</h3>
   ${S.nb ? `<p class="gris" style="margin-top:0">${S.nb} trades · ${S.gagnants} gagnants · résultat moyen ${pct(S.moyenne)} · meilleur ${pct(S.meilleur)} · pire ${pct(S.pire)} · durée moyenne ${Math.round(S.duree_moyenne_h / 24 * 10) / 10} jours</p>
   <div class="grille" style="grid-template-columns:repeat(auto-fill,minmax(420px,1fr))">${E.reels.map(t => `<div class="carte" style="background:#0d0e15">
     <div class="ligne"><b class="${couleurSigne(t.resultat)}" style="font-size:18px">${pct(t.resultat)}</b><span class="gris" style="font-size:12px">${jourAn(t.date_entree)} → ${t.date_sortie ? jourAn(t.date_sortie) : 'en cours'}</span></div>
     ${grapheTrade(t.dates, t.prix, [{ entree: t.entree, sortie: t.sortie, resultat: t.resultat }], { h: 140 })}
     <table style="font-size:12px;margin-top:6px"><tr><td class="gris">Achat</td><td>${usd(t.prix_entree)}</td><td class="gris">Vente</td><td>${usd(t.prix_sortie)}</td></tr>
     <tr><td class="gris">Durée</td><td>${t.duree_h < 48 ? t.duree_h + ' h' : Math.round(t.duree_h / 24) + ' jours'}</td><td class="gris">Pourquoi la vente</td><td>${esc(t.sortie_raison)}</td></tr></table></div>`).join('')}</div>
   <div class="info" style="margin-top:12px"><b>Pourquoi il achète :</b> ${esc(E.entree_raison)}</div>` : '<div class="vide">Le champion n\'a encore fait aucun trade sur 2025-2026.</div>'}</div>
  ${carteAntigravity(B.antigravity)}
  <div class="carte"><h3>📚 Bibliothèque de techniques (trouvées sur le web, testées par le Labo)</h3>
   <p class="gris" style="margin-top:0;line-height:1.5">Chaque technique devient une « famille » que le Labo peut tester, mélanger et ajuster. Elles passent toutes le même contrôle : entraînement 2020-2023, choix sur 2024, examen 2025. Une technique célèbre n'est pas forcément rentable sur la crypto.</p>
   <div class="grille" style="grid-template-columns:repeat(auto-fill,minmax(340px,1fr))">${B.bibliotheque.map(b => `<div class="carte" style="background:#0d0e15">
    <div class="ligne"><b>${esc(b.nom)}</b>${statut(b)}</div>
    <p style="font-size:13px;line-height:1.5;margin:8px 0"><b class="gris">Règles :</b> ${esc(b.regles)}</p>
    <p style="font-size:13px;line-height:1.5;margin:8px 0;color:#b8bac6"><b class="gris">Exemple :</b> ${esc(b.exemple)}</p>
    <div class="ligne" style="font-size:12px"><span class="gris">${b.nb_temple ? `${b.nb_temple} au temple · meilleure : ${esc(b.meilleur.nom)} (examen ${b.meilleur.examen == null ? '—' : pct(b.meilleur.examen)})` : 'Aucune version au temple pour l\'instant'}</span><a href="${b.source}" target="_blank" rel="noopener" class="bleu">source ↗</a></div></div>`).join('')}</div></div>
  </div>`;
};

// ---------------------------------------------------------------- navigation
function afficher() {
  const [onglet, param] = (location.hash.slice(1) || 'accueil').split('/');
  const t = PAGES[onglet] ? onglet : 'accueil';
  if (galaxie) { galaxie.arreter(); galaxie = null }
  $('#nav').innerHTML = '<div class="logo"><i></i>Nébula</div>' + MENU.map(m => m[0] === '§' ? `<div style="font-size:11px;color:#5c5e6e;text-transform:uppercase;letter-spacing:.6px;margin:14px 12px 4px">${m[1]}</div>` : `<a href="#${m[0]}" class="${m[0] === t ? 'on' : ''}">${m[1]} ${m[2]}</a>`).join('') +
    `<div class="bas">Mode : <b>● argent fictif</b><br>Actions : ${dateFr(D.rapport_donnees.fin)}${B ? '<br>Labo BTC : ' + heureFr(B.genere_le) : ''}</div>`;
  $('#main').innerHTML = (D.mode === 'demo' || (B && B.mode === 'demo') ? '<div class="bandeau">MODE DÉMO · prix inventés, en attendant le premier vrai calcul</div>' : '') + PAGES[t](param);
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
