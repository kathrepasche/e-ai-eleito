/* "Exigir os dados" (ideia da Kathleen, 01/01/2027): onde ainda não temos dados, a pessoa manda um pedido pela Lei de Acesso à Informação.
   CANAIS: endereço que o site oficial de cada órgão indica, conferido na página inicial em 01/01/2027. Reconferir de tempos em tempos.
   Tipos: sic = canal de pedidos de informação; ouv = só achamos a ouvidoria; fale = atendimento geral; email = e-mail da ouvidoria; site = só o site oficial.
   Sem canal aqui, a tela ensina a procurar. Não incluir endereço que não tenha sido conferido.
   Ficaram de fora: Câmara do Recife (certificado do site vencido) e Assembleia de Mato Grosso (site não abriu). */
window.CANAIS={
ver:{
'AC|Rio Branco':['sic','https://www.riobranco.ac.leg.br/transparencia/acesso-a-informacao'],
'AL|Maceió':['sic','https://www.maceio.al.leg.br/transparencia/esic'],
'AM|Manaus':['sic','https://www.cmm.am.gov.br/sic/'],
'AP|Macapá':['sic','https://www.macapa.ap.leg.br/sic'],
'BA|Salvador':['ouv','https://www.cms.ba.gov.br/ouvidoria/estamos-te-ouvindo'],
'CE|Fortaleza':['sic','https://portaltransparencia.cmfor.ce.gov.br/ouvidoria'],
'ES|Vitória':['sic','https://www.cmv.es.gov.br/e-sic'],
'GO|Goiânia':['sic','https://camaragoiania.nucleogov.com.br/cidadao/informacao/sic'],
'MA|São Luís':['ouv','https://www.cmsaoluis.ma.gov.br/ouvidoria'],
'MG|Belo Horizonte':['sic','https://www.cmbh.mg.gov.br/node/add/lai'],
'MS|Campo Grande':['site','https://www.camara.ms.gov.br/'],
'MT|Cuiabá':['sic','https://www.camaracuiaba.mt.gov.br/sic'],
'PA|Belém':['sic','https://www.cmb.pa.gov.br/esic'],
'PB|João Pessoa':['sic','https://joaopessoa.pb.leg.br/esic'],
'PI|Teresina':['site','https://www.teresina.pi.leg.br/'],
'PR|Curitiba':['sic','https://www.cmc.pr.gov.br/atendimento/acesso-a-informacao-sic'],
'RJ|Rio de Janeiro':['ouv','https://www.camara.rio/cidadania-ativa/ouvidoria'],
'RN|Natal':['ouv','https://www.cmnat.rn.gov.br/ouvidoria'],
'RO|Porto Velho':['sic','https://www.portovelho.ro.leg.br/pagina/17/e-sic'],
'RR|Boa Vista':['sic','https://www.boavista.rr.leg.br/transparencia/ouvidoria-e-sic-1'],
'RS|Porto Alegre':['sic','https://transparencia.camarapoa.rs.gov.br/acesso_a_informacao'],
'SC|Florianópolis':['email','ouvidoria@cmf.sc.gov.br'],
'SE|Aracaju':['sic','https://www.aracaju.se.leg.br/transparencia/acesso-a-informacao/acesso-a-informacao'],
'TO|Palmas':['sic','https://acessoainformacao.palmas.to.leg.br/cidadao/informacao/sic']},
pref:{'AM|Manaus':['sic','https://www.manaus.am.gov.br/cgm/sic/']},
est:{
AC:['ouv','https://www.al.ac.leg.br/?page_id=41640'],
AL:['sic','https://www.al.al.leg.br/ouvidoria'],
AM:['ouv','https://www.aleam.gov.br/contato/#ouv'],
AP:['sic','http://www.al.ap.leg.br/ecidadao/pagina.php?pg=requisicao_novo&idtipo_requisicao=10'],
BA:['ouv','https://www.al.ba.gov.br/ouvidoria'],
CE:['sic','https://canalalece.al.ce.gov.br/inicio'],
DF:['sic','https://www.cl.df.gov.br/acesso-informacao'],
ES:['sic','http://esic.al.es.gov.br/'],
GO:['site','https://portal.al.go.leg.br/'],
MA:['ouv','https://sistemas.al.ma.leg.br/ouvidoria/public/index.html'],
MG:['fale','https://www.almg.gov.br/servicos/fale-com-a-assembleia/'],
MS:['sic','https://www.transparencia.al.ms.gov.br/pages/index.php/sic'],
PA:['sic','https://www.alepa.pa.gov.br/Home/Page/FaleConosco'],
PB:['sic','https://www.al.pb.leg.br/sic/'],
PE:['sic','https://transparencia.alepe.pe.gov.br/ouvidoria'],
PI:['sic','https://www.al.pi.leg.br/servicos/acesso-a-informacao'],
PR:['email','ouvidoria@assembleia.pr.leg.br'],
RJ:['site','https://www.alerj.rj.gov.br/'],
RN:['ouv','https://transparencia.al.rn.leg.br/ouvidoria'],
RO:['ouv','https://transparencia.al.ro.leg.br/ouvidoria/'],
RR:['ouv','https://ouvidoria.al.rr.leg.br/'],
RS:['ouv','https://ouvidoriageral.al.rs.gov.br/envie-sua-manifestacao'],
SC:['site','https://www.alesc.sc.gov.br/'],
SE:['sic','https://al.se.leg.br/sic-ouvidoria/'],
TO:['sic','https://www.al.to.leg.br/loginExterno']},
gov:{
AC:['ouv','https://www.ac.gov.br/ouvidoria'],
CE:['sic','https://cearatransparente.ce.gov.br/'],
DF:['sic','https://www.participa.df.gov.br/'],
ES:['sic','https://www.es.gov.br/servico-de-informacao-ao-cidadao-sic'],
GO:['sic','https://goias.gov.br/controladoria/acesso-a-informacao/'],
MG:['sic','https://www.mg.gov.br/servico/solicitar-informacao-publica'],
SC:['sic','https://www.ouvidoria.sc.gov.br/']}};

/* Lei 12.527/2011, lida no site do Senado em 01/01/2027. Artigos usados: 8º, § 3º (formato aberto); 10 (qualquer pessoa, sem dizer o motivo); 11 (20 + 10 dias); 12 (de graça); 15 (recurso em 10 dias); 32 (recusar ou atrasar de propósito). */
window.LAI='https://legis.senado.leg.br/norma/584383/publicacao/34951398';

/* O pedido. quem = "vereador" ou "deputado"; câmaras e assembleias pedem votos e presença; prefeitura e governo, decisões. */
window.PEDIDO=({c,orgao,quem})=>{
const itens=c==='ver'||c==='est'?[
`Votações em plenário: data, projeto votado (tipo, número e ano), resultado e tipo de votação (nominal, simbólica ou secreta).`,
`Votos: nas votações nominais, como cada ${quem} votou (sim, não, abstenção, obstrução ou não votou).`,
`Presença em plenário: presença ou ausência de cada ${quem} em cada sessão, com o motivo da ausência, quando houver justificativa.`,
`Comissões: presença de cada integrante em cada reunião e, quando houver registro, como votou.`,
`Audiências públicas: data, tema e lista de presença dos ${quem==='vereador'?'vereadores':'deputados'}.`]:[
`Leis sancionadas: número, data, assunto e endereço do texto completo.`,
`Vetos: projeto vetado, data, se o veto foi total ou parcial, os motivos e se ele foi mantido ou derrubado.`,
`Decretos: número, data, assunto e endereço do texto completo.`,
`Agenda oficial ${c==='pref'?'do prefeito ou da prefeita':'do governador ou da governadora'}: data, assunto e participantes dos compromissos públicos.`];
return `À ${orgao}`.replace(/^À Governo/,'Ao Governo')+`

Assunto: ${c==='ver'||c==='est'?'votos e presença':'decisões e agenda'} em dados abertos

Com base na Lei de Acesso à Informação (Lei nº 12.527/2011, artigos 10 e 11), peço as informações abaixo, de 1º de janeiro de 2025 até a data da resposta:

${itens.map((t,i)=>`${i+1}. ${t}`).join('\n\n')}

Peço os dados em formato aberto, que possa ser lido por computador (CSV, JSON ou XML), como prevê o artigo 8º, § 3º, incisos II e III, e não em documento digitalizado.

Se essas informações já estiverem publicadas, basta indicar o endereço. Se não estiverem, peço que passem a ser publicadas na internet e atualizadas com frequência.

Se alguma parte não puder ser enviada, peço que a resposta diga qual é e por quê, e que as outras sejam enviadas.

Atenciosamente,`};

/* "Cobre nas redes" (ideia da Kathleen, 01/01/2027). A hashtag segue uma regra só: Abre + órgão + lugar, sem acento. Nome de cidade que se repete no país leva a sigla do estado.
   Conferidas em busca na web em 01/01/2027, sem uso encontrado; dentro das redes ainda não. */
window.SITE='https://kathrepasche.github.io/e-ai-eleito/site/';
window.HASHTAG=({c,uf,cid})=>{
const junta=t=>t.normalize('NFD').replace(/[\u0300-\u036f]/g,'').split(/[^A-Za-z]+/).filter(Boolean).map(p=>p[0].toUpperCase()+p.slice(1)).join('');
if(c==='est')return `#AbreAssembleia${uf}`;
if(c==='gov')return `#AbreGoverno${uf}`;
const nome=junta(cid).toLowerCase(),repete=Object.values(CIDADES).join('|').split('|').filter(n=>junta(n).toLowerCase()===nome).length>1;
return `#Abre${c==='ver'?'Camara':'Prefeitura'}${junta(cid)}${repete?uf:''}`};
/* O texto cobra o órgão, nunca uma pessoa, e pergunta: não sabemos se os dados já são abertos. Só afirma o que foi conferido, em SABEMOS.
   Florianópolis: votos e presença em PDF em cada pauta do plenário, vistos em cmf.sc.gov.br em 12/12/2026. */
window.SABEMOS={'ver|SC|Florianópolis':'hoje os votos e a presença dos vereadores saem em PDF, pauta por pauta. Quando vão estar em dados abertos, para qualquer pessoa consultar sem precisar pedir?'};
window.POSTAGEM=({c,uf,cid,orgao,link})=>{
const o=c==='ver'?'os votos e as faltas dos vereadores':c==='est'?`os votos e as faltas dos deputados ${uf==='DF'?'distritais':'estaduais'}`:'as leis sancionadas, os vetos, os decretos e a agenda oficial';
return `${orgao}, ${(SABEMOS[`${c}|${uf}|${cid}`]||`${o} estão em dados abertos? Se sim, onde? Se não, quando vão estar?`)}

${HASHTAG({c,uf,cid})}

Peça também: ${link}`};

/* Imagem para o Instagram (pedido da Kathleen, 01/01/2027): ele não aceita texto pronto vindo de um site, então a pessoa leva a imagem e cola a legenda.
   Mesmo desenho para todo órgão; a pergunta segue a regra do texto acima. 1080 x 1350 serve para publicação e para story. Cores da marca, como no ícone. */
window.PERGUNTA=({c,uf,cid})=>{
if(SABEMOS[`${c}|${uf}|${cid}`])return 'Quando os votos e a presença dos vereadores vão estar em dados abertos?';
return c==='ver'?'Os votos e as faltas dos vereadores estão em dados abertos?':c==='est'?`Os votos e as faltas dos deputados ${uf==='DF'?'distritais':'estaduais'} estão em dados abertos?`:'Os vetos, os decretos e a agenda oficial estão em dados abertos?'};
window.CARTAZ=async(x,orgao)=>{
const T='"Space Grotesk",sans-serif',N='Inter,sans-serif',TINTA='#3B3486',GRIFO='#F5C544',GRAFITE='#1B1B1F',PAPEL='#F7F5F0';
try{await Promise.all([document.fonts.load(`700 80px ${T}`),document.fonts.load(`500 38px ${N}`)])}catch(e){}
const cv=document.createElement('canvas');cv.width=1080;cv.height=1350;const g=cv.getContext('2d');
const linhas=(t,max)=>t.split(' ').reduce((l,p)=>{const u=l.length-1,j=u<0?p:`${l[u]} ${p}`;if(u>=0&&g.measureText(j).width<=max)l[u]=j;else l.push(p);return l},[]);
/* Escreve no maior tamanho que couber na largura e no número de linhas. */
const escreve=(t,{x,y,max,cor,peso,fam,de,ate,n,alto=1.2})=>{let k=de,l;do{g.font=`${peso} ${k}px ${fam}`;l=linhas(t,max);if(l.length<=n&&l.every(i=>g.measureText(i).width<=max))break;k-=2}while(k>ate);g.fillStyle=cor;l.forEach((i,j)=>g.fillText(i,x,y+k+j*k*alto));return y+k+(l.length-1)*k*alto};
g.fillStyle=TINTA;g.fillRect(0,0,1080,1350);
escreve(`E aí, ${orgao}?`,{x:80,y:76,max:920,cor:PAPEL,peso:700,fam:T,de:60,ate:34,n:2});
g.fillStyle=GRIFO;g.fill(new Path2D('M128 260H952A48 48 0 0 1 1000 308V792A48 48 0 0 1 952 840H330L210 940V840H128A48 48 0 0 1 80 792V308A48 48 0 0 1 128 260Z'));
escreve(PERGUNTA(x),{x:136,y:302,max:808,cor:GRAFITE,peso:700,fam:T,de:82,ate:56,n:5,alto:1.12});
escreve('Dados abertos: qualquer pessoa consulta na internet, sem precisar pedir.',{x:80,y:968,max:920,cor:PAPEL,peso:500,fam:N,de:38,ate:30,n:2,alto:1.35});
escreve(HASHTAG(x),{x:80,y:1084,max:920,cor:GRIFO,peso:700,fam:T,de:64,ate:24,n:1});
g.save();g.translate(80,1206);g.scale(2.75,2.75);g.fillStyle=PAPEL;g.fill(new Path2D('M5.5 4H21.5A2.5 2.5 0 0 1 24 6.5V15.500A2.5 2.5 0 0 1 21.5 18H5.500A2.5 2.5 0 0 1 3 15.5V6.5A2.5 2.5 0 0 1 5.5 4Z'));
g.strokeStyle=GRAFITE;g.lineCap='round';g.lineWidth=2.5;g.stroke(new Path2D('M6 9H15'));
g.fillStyle=GRIFO;g.strokeStyle=TINTA;g.lineWidth=1.5;const b=new Path2D('M14 11H27A3 3 0 0 1 30 14V23A3 3 0 0 1 27 26H19.5L15 30V26H14A3 3 0 0 1 11 23V14A3 3 0 0 1 14 11Z');g.stroke(b);g.fill(b);
g.strokeStyle=GRAFITE;g.lineWidth=2.3;g.stroke(new Path2D('M17.6 16.2A2.95 2.95 0 1 1 22 18.6C21 19.2 20.5 19.6 20.5 20.5'));g.fillStyle=GRAFITE;g.beginPath();g.arc(20.5,23.6,1.4,0,7);g.fill();g.restore();
g.fillStyle=PAPEL;g.font=`700 36px ${T}`;g.fillText('E aí, Eleito?',190,1246);g.font=`500 30px ${N}`;g.fillText('Peça também: '+SITE.replace(/^https:\/\/|\/site\/$/g,''),190,1290);
const blob=await new Promise(r=>cv.toBlob(r,'image/png'));
return new File([blob],`${HASHTAG(x).slice(1)}.png`,{type:'image/png'})};

/* Contador de "Já enviei meu pedido" (db/contador.sql, no Supabase). Vazio = o contador não aparece.
   A chave daqui é a publicável (sb_publishable_... ou anon), feita para ficar no site. Nunca coloque aqui a chave secreta (service_role). */
window.CONTADOR={url:'https://bntfyxpxzuvhnzlpplpy.supabase.co',chave:'sb_publishable_y-4A3ejoISxYC2XLLpCuQw_KaeW0XMV'};
