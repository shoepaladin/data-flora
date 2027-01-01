// Opens the page in Chrome and checks random sets of three, and of two, against the full lineages in data/animals-10000.csv, which the page itself does not use.
// Usage: npm i playwright-core && CHROME=/usr/bin/google-chrome node tests/check.js [sets] [screenshot folder]
const {chromium}=require('playwright-core'),fs=require('fs'),http=require('http'),path=require('path'),R=path.join(__dirname,'..'),SETS=+process.argv[2]||200,SHOTS=process.argv[3];
const csv=t=>{const o=[];let r=[],f='',q=false;for(let i=0;i<t.length;i++){const c=t[i];if(q){if(c=='"'){if(t[i+1]=='"'){f+='"';i++}else q=false}else f+=c}else if(c=='"')q=true;else if(c==','){r.push(f);f=''}else if(c=='\n'){r.push(f.replace(/\r$/,''));o.push(r);r=[];f=''}else f+=c}return o};
const rows=csv(fs.readFileSync(R+'/data/animals-10000.csv','utf8')),H=rows.shift(),L={},SP={},NAMES=rows.map(r=>r[1]);rows.forEach(r=>{L[r[1]]=r[H.indexOf('full lineage')].split(' > ');SP[r[1]]=r[2].split(' ').slice(0,2).join(' ')});
const near=(a,b)=>{let i=0;const x=L[a],y=L[b];while(i<x.length&&i<y.length&&x[i]==y[i])i++;return i==x.length&&i==y.length&&SP[a].includes(' ')&&SP[a]==SP[b]?i+1:i}; // how deep the shared part of two lineages goes
(async()=>{const srv=http.createServer((q,s)=>{const f=path.join(R,'docs',decodeURIComponent(q.url.split('?')[0]).replace(/\/$/,'/index.html'));fs.readFile(f,(e,b)=>{s.writeHead(e?404:200,{'content-type':{'.html':'text/html','.json':'application/json','.jpg':'image/jpeg'}[path.extname(f)]||''});s.end(b||'')})}).listen(0);const U='http://localhost:'+srv.address().port+'/';
 const b=await chromium.launch({executablePath:process.env.CHROME||'/usr/bin/google-chrome',args:['--no-sandbox']}),open=async(w,h,c)=>{const p=await b.newPage({viewport:{width:w,height:h},colorScheme:c});p.on('pageerror',e=>{console.log('PAGE ERROR',e.message);process.exitCode=1});if(process.env.OFFLINE)await p.route(/googleapis|wikimedia/,r=>r.abort());return p};
 const p=await open(390,844,'light');await p.goto(U);await p.waitForSelector('#root');let bad=0,over=0,slow=0,ties=0;
 const fail=(ok,what,got='')=>{if(!ok){console.log('FAIL',what,got);process.exitCode=1}};
 // what the page shows, read from the drawing itself
 const read=()=>p.evaluate(()=>{const t=performance.now();document.querySelector('#go').click();const q=x=>document.querySelector(x),f=q('#fork');return{ms:performance.now()-t,s:[...document.querySelectorAll('#list li b')].map(b=>b.textContent),root:q('#root').dataset.group,fork:f&&f.dataset.group,near:f&&[...document.querySelectorAll('.two .leg')].map(e=>+e.dataset.s).sort().join(),within:/ is (part of|one of the animals covered by) /.test(q('#say').textContent),far:+(q('#why').textContent.match(/than to ([\d,]+)/)||[0,'0'])[1].replace(/,/g,''),o:document.documentElement.scrollWidth-innerWidth}});
 // work out the answer again from the full lineages
 const group=(a,c)=>{const d=near(a,c);return d>Math.min(L[a].length,L[c].length)||!L[a][d-1]?SP[a]:L[a][d-1]};
 const tally=(r,ok,want)=>{if(!ok){bad++;console.log('WRONG',r.s,r.root,r.fork,r.near,r.far,'expected',want)}if(r.o>0){over++;console.log('WIDE',r.s,r.o)}slow=Math.max(slow,r.ms)};
 for(let n=0;n<SETS;n++){await p.evaluate(()=>document.querySelector('#luck').click());let r=await read();
  const v=r.s,P=[[0,1],[0,2],[1,2]].map(([i,j])=>({d:near(v[i],v[j]),g:group(v[i],v[j]),k:i+','+j})).sort((x,y)=>y.d-x.d),tie=P[0].d==P[2].d;if(tie)ties++;
  tally(r,r.root==P[2].g&&(tie?!r.fork:r.fork==P[0].g&&r.near==P[0].k),[P[2].g,tie?'no closest two':P[0].g,P[0].k]);
  await p.evaluate(i=>document.querySelectorAll('#list li button')[i].click(),n%3);r=await read();
  const[a,c]=r.s,d=near(a,c),far=NAMES.filter(x=>x!=a&&x!=c&&near(a,x)<d).length;// when one pick includes the other, such as Cassowary and Southern cassowary, the page says that and gives no count
  tally(r,r.s.length==2&&r.root==group(a,c)&&!r.fork&&(r.within?r.far==0&&(L[a].join().startsWith(L[c].join())||L[c].join().startsWith(L[a].join())):r.far==far),[group(a,c),far])}
 console.log(SETS,'random sets of three, then two:',bad,'wrong,',over,'too wide for a phone,',ties,'with no closest two, slowest redraw',Math.round(slow),'ms');if(bad||over)process.exitCode=1;
 fail(slow<500,'a redraw should feel instant, ms:',Math.round(slow));
 // the list: nothing below it changes until Compare is pressed
 const text=x=>p.textContent(x),picks=()=>p.locator('#list li b').allTextContents(),clear=async()=>{while(await p.locator('#list li button').count())await p.locator('#list li button').first().click()},enter=async t=>{await p.fill('#q',t);await p.keyboard.press('Enter')};
 await p.goto('about:blank');await p.goto(U);await p.waitForSelector('#root');
 fail((await picks()).join()=='Common bottlenose dolphin,Blue whale,Cattle','opens with dolphin, whale and cow',await picks());
 fail(await p.isDisabled('#go'),'Compare is off when nothing changed');
 await p.fill('#q','lion');await p.waitForTimeout(250);fail(/full/.test(await text('#msg')),'typing on a full list explains itself',await text('#msg'));
 const say=await text('#say');await p.click('#list li:nth-child(2) button');fail((await picks()).length==2&&await text('#say')==say&&/last comparison/.test(await text('#old')),'× leaves the tree alone');
 await enter('dolphin, hippopotamus');fail((await picks()).length==3&&/Already on your list/.test(await text('#msg'))&&!/added as/.test(await text('#msg')),'an animal already listed is not added again',await text('#msg'));
 await p.click('#go');fail(/hippopotamus are closer/.test(await text('#say'))&&await text('#old')=='','Compare updates the tree',await text('#say'));
 await clear();fail(await p.isDisabled('#go'),'Compare is off for an empty list');
 await enter('lion, zzz, wolf, chimpanzee, tiger');fail((await picks()).join()=='Lion,Wolf,Chimpanzee'&&/No match for “zzz”/.test(await text('#msg'))&&/left out: Tiger/.test(await text('#msg')),'several names at once',await text('#msg'));
 for(const[h,t]of[['#Dog&Wolf&Coyote',/does not say which two are closest/],['#Lion&Wolf',/share the group Carnivora/],['#Mink&American mink&Least weasel',/covered by the name/],['#Siberian tiger&Bengal tiger',/same species/]]){await p.goto('about:blank');await p.goto(U+encodeURI(h));await p.waitForSelector('#root');fail(t.test(await text('#say')),h,await text('#say'))}
 for(const h of['#Lion&Lion','#Lion&Nope&Wolf','#a&b&c&d']){await p.goto('about:blank');await p.goto(U+encodeURI(h));await p.waitForSelector('#root');fail(/does not name/.test(await text('#note')),'bad link '+h)}
 await clear();
 for(const q of['cow','penguin','dolphin','t rex','shark','frog','Lion','octopus','spider','ant','monkey','manta ray','mule','zebra','zzz']){await p.fill('#q',q);await p.waitForTimeout(250);console.log(q.padEnd(9),await p.evaluate(()=>[...document.querySelectorAll('#tiles button')].slice(0,5).map(b=>b.lastChild.textContent).join(', ')+' | '+document.querySelector('#msg').textContent))}
 if(SHOTS){fs.mkdirSync(SHOTS,{recursive:true});for(const[w,c,h,f]of[[390,'light','','phone-default'],[390,'dark','#Agalychnis callidryas&Common frog','phone-frogs'],[390,'light','#Dog&Wolf&Coyote','phone-tie'],[1100,'dark','#Saltwater crocodile&Chicken&Tyrannosaurus','wide-three'],[390,'light','#Gorilla&Western gorilla','phone-gorilla'],[390,'light','#Manta ray&Reef manta ray','phone-manta'],[390,'light','#Mule&Horse','phone-mule'],[390,'light','#Mink&Sea otter','phone-mink'],[390,'light','#Siberian tiger&Bengal tiger','phone-tigers'],[390,'light','#Tyrannosaurus&Chicken','phone-trex-chicken'],[1100,'light','#Human&Common octopus','wide'],[1100,'dark','#Grizzly bear&Polar bear','wide-bears']]){const q=await open(w,900,c);await q.goto(U+encodeURI(h));await q.waitForSelector('.end');await q.waitForTimeout(1200);console.log(f,'|',await q.textContent('#say'),'|',await q.textContent('#why'));await q.screenshot({path:`${SHOTS}/${f}.png`,fullPage:true});await q.close()}}
 await b.close();srv.close()})();
