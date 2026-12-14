// Les leçons de l'onglet « Apprendre ». Tu peux en ajouter : copie un bloc et change le texte.
window.LECONS = [
{id:"bourse", titre:"Les bases de la bourse", html:`
<p><b>Une action</b>, c'est un petit morceau d'une entreprise. Si l'entreprise vaut plus cher, ton morceau aussi. Exemple : Apple (symbole <code>AAPL</code>).</p>
<p><b>Un ETF</b>, c'est un panier d'actions acheté en une fois. <code>SPY</code> contient les 500 plus grosses entreprises américaines. <code>CW8.PA</code> contient des milliers d'entreprises du monde entier. Moins risqué qu'une seule action : tout ne tombe pas en même temps.</p>
<p><b>Le prix</b> bouge selon l'offre et la demande, pendant les heures d'ouverture (Paris 9h-17h30, New York 15h30-22h heure française). Le bot utilise <b>un prix par jour</b> : le prix de clôture.</p>
<p><b>Pourquoi « acheter et garder » est dur à battre</b> : sur le long terme le S&P 500 a monté d'environ 10 % par an en moyenne, avec de grosses chutes en route (-34 % en 2020, -25 % en 2022). Un bot doit faire mieux, après frais, sinon il ne sert à rien.</p>
<p><b>En France</b> : le PEA (actions européennes, moins d'impôts après 5 ans) ou le compte-titres (tout, mais 30 % d'impôt sur les gains).</p>`},
{id:"backtest", titre:"Le backtest", html:`
<p><b>Idée</b> : rejouer le passé pour voir ce qu'une stratégie aurait gagné ou perdu, jour par jour, comme si on ne connaissait pas la suite.</p>
<p><b>Les 4 règles pour ne pas se mentir</b> (le bot les applique toutes) :</p>
<ol><li><b>Ne jamais utiliser le futur</b> : on décide avec le prix de clôture d'aujourd'hui, on agit demain.</li>
<li><b>Compter les coûts</b> : 0,15 % à chaque achat ou vente.</li>
<li><b>Séparer entraînement et vérification</b> : on choisit sur une période, on juge sur une autre.</li>
<li><b>Comparer à une référence</b> : acheter et garder le même panier.</li></ol>
<p><b>Limite</b> : un backtest dit ce qui <i>aurait</i> marché. Le passé ne garantit rien. C'est pour ça qu'il y a ensuite le portefeuille fictif.</p>`},
{id:"frais", titre:"Les frais", html:`
<p><b>Frais</b> : le courtier prend un pourcentage à chaque ordre (environ 0,1 %). <b>Glissement</b> : le prix obtenu est un peu moins bon que le prix affiché (environ 0,05 %).</p>
<p>Ça paraît peu, mais <b>100 allers-retours × 2 ordres × 0,15 % ≈ -30 %</b> de capital, juste en frais.</p>
<p>Une stratégie qui trade beaucoup doit gagner beaucoup pour simplement rembourser ses frais. C'est une des raisons principales pour lesquelles la plupart des bots perdent. Regarde la colonne « Ordres » dans Stratégies.</p>`},
{id:"surapprentissage", titre:"Le surapprentissage ⭐", html:`
<p><b>Le piège n°1 des bots de trading.</b></p>
<p>Si on teste 1 000 stratégies sur le passé, certaines auront gagné <b>par hasard</b>. Comme sur 1 000 personnes qui lancent une pièce 10 fois : quelques-unes feront 10 « pile » d'affilée. Elles n'ont aucun talent.</p>
<p>Un bot qui « garde les stratégies gagnantes » sélectionne donc en partie… les plus chanceuses. Elles ont appris le passé par cœur et échouent ensuite.</p>
<p><b>Comment Nébula se protège</b> :</p>
<ul><li>Le Cerveau choisit avec les années d'<b>entraînement</b> seulement.</li>
<li>Le <b>Juge anti-chance</b> vérifie ensuite sur l'an dernier, que personne n'a regardé pendant le choix.</li>
<li>Une stratégie doit battre la référence <b>aux deux</b> pour être « Solide ».</li>
<li>Puis 3 mois minimum en argent fictif, sur des jours que personne ne connaissait.</li></ul>
<p>Même comme ça, ce n'est pas une garantie. Une stratégie « Solide » peut encore avoir eu de la chance.</p>`},
{id:"indicateurs", titre:"Les indicateurs", html:`
<ul><li><b>Rendement</b> : gain ou perte total en %.</li>
<li><b>Pire chute</b> (drawdown) : la plus grosse baisse depuis un sommet. -50 % = ton capital a été divisé par 2 à un moment. Toujours la regarder : une stratégie à +50 % qui passe par -60 % est intenable en vrai.</li>
<li><b>Sharpe</b> : le gain rapporté aux secousses. Au-dessus de 1, c'est correct. Au-dessus de 3 en backtest, c'est suspect. Le Juge anti-chance l'utilise pour comparer.</li>
<li><b>Nombre d'ordres</b> : plus il y en a, plus les frais mangent le gain.</li></ul>`},
{id:"paper", titre:"Le portefeuille fictif", html:`
<p>Le bot trade sur le marché <b>actuel</b>, en direct, mais avec 10 000 € qui n'existent pas. Contrairement au backtest, personne ne connaît la suite : impossible de tricher, même sans le vouloir.</p>
<p>Chaque soir de semaine, GitHub lance le bot : il récupère les prix, refait les tests, et le Trader fictif passe ses ordres.</p>
<p><b>Durée</b> : 3 mois minimum, idéalement 6. <b>Ce qu'on vérifie</b> : les résultats en direct ressemblent-ils au backtest ? S'ils sont bien pires, c'était du surapprentissage.</p>`},
{id:"labo", titre:"Le Labo crypto : un bot qui s'améliore seul", html:`
<p>Le Labo fonctionne comme une <b>sélection naturelle</b> de stratégies :</p>
<ol><li>Il invente 40 stratégies au hasard (tendance, RSI, cassure, retour à la moyenne, MACD), avec ou sans stop de perte.</li>
<li>Il les note sur <b>BTC et ETH, 2020-2023</b> (l'entraînement) : hausse, krach de 2022, reprise. Une stratégie doit marcher sur les deux.</li>
<li>Il garde les meilleures, les <b>mélange</b> entre elles et les <b>modifie un peu</b> : c'est une nouvelle génération.</li>
<li>Il recommence, des centaines de fois par heure. À chaque passage, il repart de ses meilleures trouvailles.</li></ol>
<p><b>Le danger</b> : à force d'essayer des milliers de stratégies sur les mêmes données, il finit par les apprendre par cœur. D'où 3 périodes séparées :</p>
<ul><li><b>Entraînement</b> (2020-2023, BTC et ETH) : la seule période que l'évolution voit.</li>
<li><b>Validation</b> (2024) : le Juge choisit le champion ici.</li>
<li><b>Examen final</b> (2025) : ne sert jamais à choisir. Il dit seulement si ça tient vraiment.</li></ul>
<p>Le <b>Testeur de robustesse</b> bouge aussi les réglages du champion de 15 %. Si la note s'effondre, c'était un coup de chance sur un réglage précis.</p>`},
{id:"risques", titre:"Risques et réalité", html:`
<p><b>Les chiffres honnêtes</b> : la majorité des traders particuliers perdent de l'argent (70 à 80 % de comptes perdants affichés par les courtiers sur les CFD). La plupart des bots vendus en ligne perdent ou sont des arnaques : si un bot gagnait vraiment, son créateur ne le vendrait pas 50 € sur Telegram.</p>
<p><b>Les pièges</b> : surapprentissage, frais, changement de marché, bugs, et la psychologie (couper au mauvais moment).</p>
<p><b>Avant l'argent réel</b> : une somme que tu peux perdre à 100 %, une limite de perte fixée à l'avance, et un accès sans droit de retrait.</p>
<p><b>Côté business</b> : vendre des signaux ou gérer l'argent des autres est réglementé (AMF). Réaliste : documenter ton parcours honnêtement (contenu éducatif, vrais chiffres). La transparence est rare dans ce milieu, donc elle a de la valeur.</p>`},
];

window.FAQ = [
["Pourquoi le bot n'achète pas tout le temps ?", "Il suit la stratégie choisie par le Cerveau. Quand elle dit « reste en cash », le bot garde l'argent de côté, même si le marché monte."],
["C'est quoi la « référence » ?", "C'est ce que tu aurais obtenu en achetant les 6 actions le premier jour et en ne touchant plus à rien. Si le bot ne fait pas mieux, il ne sert à rien."],
["Pourquoi le Cerveau a changé de stratégie ?", "Chaque soir, le Testeur refait tous les calculs avec les nouveaux prix. Si le classement du Juge anti-chance change, le Cerveau suit."],
["Le bot peut-il perdre de l'argent réel ?", "Non. Il n'est relié à aucun courtier et ne connaît aucun mot de passe. Tout est fictif."],
["Que se passe-t-il à -20 % ?", "Le Gardien des pertes vend tout et arrête le bot. Il ne repart pas tout seul : c'est à toi de comprendre ce qui s'est passé."],
];
