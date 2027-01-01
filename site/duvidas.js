/* "De quem é esse problema?": perguntas e respostas do Zoinho, o mascote, na página Cargos.
   Sem IA e sem envio de dados: a pessoa escolhe ou digita, e a resposta sai desta lista.
   Cada resposta tem base numa lei (texto lido em legis.senado.leg.br em 01/01/2027) e precisa de revisão humana antes de ir ao ar.
   quem: 'pref' | 'gov' | 'pres'. Quando depende, use `casos`: [como reconhecer, quem]. Vários responsáveis ao mesmo tempo: `todos: true`.
   canal: telefone ou serviço; `sp` só vale para quem está em São Paulo (cidade em pref, estado em gov). */
window.DUVIDAS=(()=>{
const N='https://legis.senado.leg.br/norma/';
const CF=a=>[`Constituição, art. ${a}`,N+'579494/publicacao/16434817'],
LDB=a=>[`Lei de Diretrizes e Bases da Educação, art. ${a}`,N+'551270/publicacao/34619663'],
SUS=a=>[`Lei do SUS, art. ${a}`,N+'549956/publicacao/34619933'],
CTB=a=>[`Código de Trânsito Brasileiro, art. ${a}`,N+'551379/publicacao/34619690'],
SAN=a=>[`Lei do Saneamento, art. ${a}`,N+'572597/publicacao/34620981'];
const C156={sp:{pref:'Na cidade de São Paulo, ligue 156.'}},SAUDE='Ouvidoria do SUS: ligue 136.';
return [
{id:'escola',ic:'educacao',t:'Na escola',itens:[
{id:'creche',ic:'creche',t:'Falta vaga na creche ou na pré-escola',quem:'pref',x:'Creche e pré-escola são tarefa da cidade.',lei:LDB(11),canal:C156,k:'educacao infantil bebe filho'},
{id:'fundamental',ic:'crianca',t:'Problema numa escola do 1º ao 9º ano',casos:[['O nome começa com “Escola Municipal”','pref'],['O nome começa com “Escola Estadual”','gov']],x:'A cidade e o estado dividem essas escolas. O nome na fachada ajuda a saber.',lei:CF(211),k:'professor merenda obra goteira telhado banheiro fundamental'},
{id:'medio',ic:'medio',t:'Problema numa escola de ensino médio',quem:'gov',x:'O ensino médio é tarefa principal do estado. Os institutos federais são exceção: são do governo federal.',lei:LDB(10),k:'professor merenda obra goteira telhado banheiro colegio'},
{id:'escolar',ic:'onibus',t:'O transporte escolar não passa',casos:[['O aluno estuda em escola municipal','pref'],['O aluno estuda em escola estadual','gov']],x:'Quem cuida da escola cuida também do transporte dos alunos dela.',lei:LDB('10 e 11'),k:'onibus van perua aluno'}]},
{id:'rua',ic:'moradia',t:'Na rua de casa',itens:[
{id:'buraco',ic:'buraco',t:'Buraco na rua',quem:'pref',x:'As ruas e avenidas da cidade são da prefeitura.',lei:CF(30),canal:C156,k:'asfalto cratera avenida pavimento tapa'},
{id:'luz-rua',ic:'lampada',t:'Poste sem luz',quem:'pref',x:'A iluminação das ruas é da cidade. Ela pode até cobrar uma taxa na conta de luz para isso.',lei:CF('149-A'),canal:C156,k:'iluminacao lampada escuro apagado'},
{id:'lixo',ic:'lixo',t:'Lixo ou entulho na rua',quem:'pref',x:'Coleta de lixo e limpeza das ruas são serviços da cidade.',lei:SAN('3º e 8º'),canal:C156,k:'coleta sujeira varricao caminhao'},
{id:'alagamento',ic:'chuva',t:'Rua que alaga ou bueiro entupido',quem:'pref',x:'Escoar a água da chuva é serviço da cidade. Em regiões metropolitanas, o estado pode dividir essa tarefa.',lei:SAN('3º e 8º'),canal:C156,k:'enchente chuva boca de lobo inundacao'},
{id:'semaforo',ic:'semaforo',t:'Semáforo quebrado ou falta de faixa',quem:'pref',x:'A sinalização das ruas é do órgão de trânsito da cidade.',lei:CTB(24),canal:C156,k:'farol sinal sinaleira placa pedestre lombada transito'},
{id:'calcada',ic:'calcada',t:'Calçada quebrada',quem:'pref',x:'Depende da lei de cada cidade. Na cidade de São Paulo, quem conserta é o dono do imóvel, e a prefeitura fiscaliza.',lei:['Lei municipal de São Paulo 15.442','https://www.saopaulo.sp.leg.br/iah/fulltext/leis/L15442.pdf'],canal:C156,k:'passeio buraco cadeira de rodas'}]},
{id:'rodovia',ic:'estrada',t:'Na rodovia',itens:[
{id:'estrada',ic:'placa',t:'Buraco, mato ou falta de placa na estrada',casos:[['A placa da rodovia começa com “BR”','pres'],['A placa começa com a sigla do estado, como “SP”','gov'],['Estrada rural, sem placa','pref']],x:'A placa da rodovia diz quem cuida. Às vezes uma empresa administra a estrada, mas o governo continua responsável por fiscalizar.',lei:CTB(21),canal:{t:'Rodovia federal com pedágio: ligue 166 (ANTT).',sp:{gov:'Rodovia estadual de São Paulo: 0800 055 5510 (DER).'}},k:'asfalto pedagio br sp acostamento rodovia'},
{id:'roubo-br',ic:'seguranca',t:'Falta de policiamento na estrada',casos:[['A placa da rodovia começa com “BR”','pres'],['A placa começa com a sigla do estado','gov']],x:'Nas federais, quem patrulha é a Polícia Rodoviária Federal. Nas estaduais, é a polícia do estado.',lei:CF(144),canal:{t:'Emergência em rodovia federal: 191. Nas outras: 190.'},k:'assalto roubo acidente prf'}]},
{id:'saude',ic:'saude',t:'No posto ou hospital',itens:[
{id:'posto',ic:'vacina',t:'Falta médico ou vacina no posto',quem:'pref',x:'O posto de saúde é da cidade. O estado e o governo federal ajudam a pagar.',lei:SUS(18),canal:{t:SAUDE},k:'ubs consulta fila remedio dentista medico'},
{id:'hospital',ic:'hospital',t:'Problema num hospital público',casos:[['“Hospital Municipal” na placa','pref'],['“Hospital Estadual” na placa','gov'],['“Hospital Federal” ou de universidade federal','pres']],x:'Hospital pode ser de qualquer um dos três governos. A placa na entrada costuma dizer. Se não disser, pergunte na recepção.',lei:SUS('17 e 18'),canal:{t:SAUDE},k:'cirurgia fila leito exame internacao'},
{id:'upa',ic:'ambulancia',t:'UPA lotada ou SAMU que demora',casos:[['Na maioria das cidades','pref'],['Em algumas regiões','gov']],x:'Os três governos pagam, mas quem faz funcionar é a cidade ou o estado, conforme o acordo local.',lei:['Ministério da Saúde, página do SAMU 192','https://www.gov.br/saude/pt-br/composicao/saes/samu-192'],canal:{t:SAUDE},k:'ambulancia emergencia urgencia pronto socorro 192'}]},
{id:'transporte',ic:'transporte',t:'No transporte',itens:[
{id:'onibus',ic:'onibus',t:'Ônibus da cidade lotado ou atrasado',quem:'pref',x:'O ônibus que roda dentro da cidade é serviço da prefeitura, mesmo quando uma empresa opera.',lei:CF(30),canal:C156,k:'passagem tarifa ponto linha'},
{id:'metro',ic:'metro',t:'Problema no metrô ou no trem',quem:'gov',x:'Em São Paulo e em vários estados, é do governo do estado. Em algumas capitais, o trem é do governo federal.',lei:CF(25),k:'estacao cptm vagao'},
{id:'intermunicipal',ic:'mapa',t:'Ônibus entre cidades do mesmo estado',quem:'gov',x:'Quando a linha liga uma cidade a outra, quem cuida é o estado.',lei:CF(25),k:'intermunicipal metropolitano emtu passagem'},
{id:'interestadual',ic:'viagem',t:'Ônibus de um estado para outro',quem:'pres',x:'Viagem entre estados é com o governo federal.',lei:CF(21),canal:{t:'ANTT: ligue 166.'},k:'rodoviaria viagem interestadual passagem'}]},
{id:'casa',ic:'casa',t:'Água e luz',itens:[
{id:'agua',ic:'agua',t:'Falta água ou esgoto a céu aberto',casos:[['Em geral','pref'],['Em região metropolitana, junto com as cidades','gov']],x:'Comece pela empresa de água que aparece na conta. Quem responde por ela é a cidade, às vezes junto com o estado.',lei:SAN('8º'),k:'torneira cano vazamento saneamento sabesp conta'},
{id:'luz',ic:'luz',t:'Falta de luz em casa',quem:'pres',x:'Comece pela empresa de energia que aparece na conta. Quem autoriza e fiscaliza essa empresa é o governo federal.',lei:CF(21),canal:{t:'Se a empresa não resolver: 167 (ANEEL).'},k:'energia apagao conta eletrica enel'}]},
{id:'seguranca',ic:'seguranca',t:'Na segurança',itens:[
{id:'policia',ic:'farda',t:'Falta polícia no bairro',quem:'gov',x:'A Polícia Militar, que patrulha as ruas, é do estado.',lei:CF(144),canal:{t:'Emergência: 190.'},k:'assalto roubo ronda viatura pm violencia'},
{id:'delegacia',ic:'delegacia',t:'Crime que ninguém investiga',quem:'gov',x:'Quem investiga é a Polícia Civil, que é do estado. Crimes federais, como fraude no INSS, são com a Polícia Federal.',lei:CF(144),k:'delegacia boletim ocorrencia golpe roubo celular'},
{id:'guarda',ic:'guarda',t:'Praça ou escola municipal sem guarda',quem:'pref',x:'A guarda da cidade protege praças, escolas e prédios municipais. Nem toda cidade tem uma.',lei:CF(144),canal:C156,k:'gcm guarda municipal parque vandalismo'}]},
{id:'ambiente',ic:'ambiente',t:'No meio ambiente',itens:[
{id:'queimada',ic:'fogo',t:'Queimada ou fumaça',todos:true,casos:[['Fiscaliza na cidade','pref'],['Comanda os bombeiros','gov'],['Cuida de parques e áreas federais','pres']],x:'Aqui ninguém pode empurrar para o outro: proteger o meio ambiente é dever dos três governos.',lei:CF('23 e 144'),canal:{t:'Fogo agora: ligue 193 (Bombeiros).'},k:'fogo incendio mata floresta poluicao ar'},
{id:'rio',ic:'agua',t:'Rio ou córrego poluído',todos:true,casos:[['Cuida do esgoto e do lixo da cidade','pref'],['Cuida dos rios que ficam só no estado','gov'],['Cuida dos rios que passam por mais de um estado','pres']],x:'Combater a poluição é dever dos três governos.',lei:CF('20, 23 e 26'),k:'esgoto lixo cheiro corrego poluicao'}]},
{id:'beneficio',ic:'beneficio',t:'Num benefício',itens:[
{id:'inss',ic:'aposentadoria',t:'Aposentadoria ou auxílio do INSS que não sai',quem:'pres',x:'O INSS é do governo federal.',lei:['INSS, canais de atendimento','https://www.gov.br/inss/pt-br/canais_atendimento/ouvidoria/ouvidoria'],canal:{t:'INSS: ligue 135.'},k:'pericia pensao auxilio doenca previdencia aposentar'},
{id:'bolsa',ic:'beneficio',t:'Problema com o Bolsa Família',casos:[['Para fazer ou atualizar o cadastro','pref'],['Regras, valor e pagamento','pres']],x:'O programa é do governo federal, mas o cadastro é feito na sua cidade.',lei:['Lei do Bolsa Família, art. 1º e 12',N+'37200398/publicacao/37206268'],k:'cadunico cadastro unico cras auxilio'}]}];
})();
