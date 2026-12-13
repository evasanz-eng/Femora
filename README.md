# Femora

### Inspiration
La marató de TV3 d'enguany està dedicada a les malalties neurodegeneratives i neuromuscular. Des de Vall d'Hebron ens han proposat crear una eina per identificar malalties neuromusculars a partir d'imatges de ressonància magnètica.

### What it does
Femora és un model que procura fer exactament això: reconèixer les estructures i generar descripcions informatives pels professionals de la salut que el facin servir.

### How we built it
Com que no teníem prou mostres per fer un model predictiu a través d'aprentatge estadístic, vam decidir utilitzar un enfoc diferent: visió de computadors. Les imatges són preprocessades, segmentades en teixits i es comparen amb els estàndards reals de cada malaltia.

### Challenges we ran into
Només teníem una mostra per cada malaltia, cosa que creava un gran biaix al entrenar un model amb les imatges. Molt aviat vam haver de canviar de rumb. Tampoc vam trobar treballs semblants fets amb imatges de nens, i vam haver d'adaptar models fets per adults. Per aquest motiu, alguns exemples poden fallar.

### Accomplishments that we're proud of
Tot i les limitacions, hem tirat endavant amb la nostra idea i hem obtingut uns resultats molt satisfactoris. Estem molt orgullosos del projecte que presentem.

### What we learned
Hem après que hi ha moltes aproximacions per resoldre un mateix problema, i que a vegades reconèixer que t'has equivocat és el primer pas cap a la solució que funciona.

### What's next for Femora
Esperem que sigui una eina amb futur, i que encara que sigui el primer intent, sigui el primer de molts per avançar en el diagnòstic de malalties neuromusculars. També hem tingut una mica de confusió linguística, una àrea de millora és que tot estigui disponible en català. :)
