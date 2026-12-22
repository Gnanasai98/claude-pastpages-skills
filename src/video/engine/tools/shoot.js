// node shoot.js <dir> stills t1,t2,.. [samples] | frames from to [samples] | audio | info
const puppeteer=require('puppeteer-core'),fs=require('fs');
(async()=>{const [dir,mode,a,b,c]=process.argv.slice(2);fs.mkdirSync(dir,{recursive:true});const br=await puppeteer.launch({executablePath:process.env.PP_BROWSER||'/usr/bin/google-chrome',headless:'new',protocolTimeout:900000,args:['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
const p=await br.newPage();p.on('pageerror',e=>console.log('PERR',e.message.slice(0,500)));p.on('console',m=>{const t=m.text();if(!/GPU stall|404/.test(t))console.log(m.type(),t.slice(0,700));});await p.goto((process.env.FILM_URL||'http://127.0.0.1:8770/')+'render.html');await p.waitForFunction('window.ok',{timeout:120000});
const save=(f,d)=>fs.writeFileSync(`${dir}/${f}`,Buffer.from(d.split(',').pop(),'base64'));
if(mode==='info')console.log(JSON.stringify(await p.evaluate(()=>({end:F.tl().end,S:F.tl().S.map(s=>[s.id,+s.t.toFixed(2),+s.d.toFixed(2)])}))));
if(mode==='stills'){let i=0;for(const t of a.split(',')){const t0=Date.now();const q=/^[a-z]/.test(t)?await p.evaluate(s=>{const [id,f]=s.split(':');const S=F.tl().S.find(q=>q.id===id);return S.t+S.d*+(f||.5)},t):+t;save(`s_${String(i++).padStart(3,'0')}.jpg`,await p.evaluate((t,n)=>frame(t,n),q,+(b||4)));if(i%8===0)console.log(i,Date.now()-t0);}}
if(mode==='frames'){const t0=Date.now();for(let i=+a;i<+b;i++){const f=`f_${String(i).padStart(5,'0')}.jpg`;if(fs.existsSync(dir+'/'+f))continue;save(f,await p.evaluate((t,n)=>frame(t,n),i/30,+(c||6)));if(i%50===0)console.log(i,((Date.now()-t0)/1000)|0);}}
if(mode==='audio')fs.writeFileSync(dir+'/mix.pcm',Buffer.from(await p.evaluate(()=>wav()),'base64'));
await br.close();})();
