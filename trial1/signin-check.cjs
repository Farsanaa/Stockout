process.env.DB=':memory:';process.env.PORT='3196';require('./server.cjs')
const {chromium}=require('playwright'),assert=require('node:assert/strict')
;(async()=>{
const b=await chromium.launch({channel:'chrome'})
try{
const p=await b.newPage({reducedMotion:'reduce'})
p.setDefaultTimeout(5000)
p.on('pageerror',console.error)
for(const [i,selector] of ['#categories button','.poster[data-slot="0"]','#shops button','nav button','.footerIntro button','#finds button','#account'].entries()){
await p.context().clearCookies()
await p.goto('http://127.0.0.1:3196/')
await p.waitForSelector('#categories button')
await p.locator(selector).first().click()
await p.waitForURL('**/signin.html')
console.log(selector,await p.innerText('#reason'))
if(i===0||i===1)await require('sharp')(await p.screenshot()).resize(i?300:700).png().toFile('previews/login'+i+'.png')
if(!i)await p.click('#toggle')
await p.fill('#email','test@example.edu')
if(i===1){
await p.fill('#password','wrongpass')
await p.click('#submit')
await p.waitForSelector('#error:not(:empty)')
}
await p.fill('#password','sample-pass123')
await p.click('#submit')
await p.waitForURL('http://127.0.0.1:3196/')
await p.waitForSelector('#categories button')
assert.equal(await p.innerText('#account span'),'Account')
if(i===0||i===2){
assert.equal(await p.locator('.poster').count(),0)
console.log(await p.innerText('#title'))
}else console.log(await p.innerText('dialog h2'))
if(!i)await p.setViewportSize({width:390,height:844})
}
}finally{await b.close()}
})().then(()=>process.exit(0)).catch(e=>{console.error(e);process.exit(1)})
