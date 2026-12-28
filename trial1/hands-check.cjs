const {chromium}=require('playwright'),sharp=require('sharp'),assert=require('node:assert/strict')
;(async()=>{const b=await chromium.launch({channel:'chrome'});try{
await Promise.all([1366,390].map(async width=>{
const p=await b.newPage({viewport:{width,height:width===390?844:768}})
p.on('pageerror',console.error)
await p.goto('http://127.0.0.1:3000/')
await p.waitForFunction(()=>document.querySelector('.handoff').getAnimations()[0].currentTime>6340)
for(const phase of ['exchange','home']){
await sharp(await p.screenshot()).resize(width>500?660:260).png().toFile('previews/'+phase+width+'.png')
console.log(width,phase,await p.evaluate(()=>[document.body.inert,getComputedStyle(document.querySelector('.handoff')).opacity,getComputedStyle(document.querySelector('.center')).opacity]))
if(phase==='exchange')await p.waitForTimeout(2100)
}
await p.click('#scrollCue',{timeout:3000})
await p.waitForFunction(()=>scrollY>0)
}))
}finally{await b.close()}})()
