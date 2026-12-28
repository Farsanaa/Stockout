const {chromium}=require('playwright'),sharp=require('sharp'),assert=require('node:assert/strict')
;(async()=>{const b=await chromium.launch({channel:'chrome'});try{
for(const [width,height] of [[1440,900],[390,844],[1280,720],[360,640]]){
const p=await b.newPage({viewport:{width,height},reducedMotion:'reduce'})
p.setDefaultTimeout(3000)
await p.goto('http://127.0.0.1:3000/')
await p.waitForSelector('#categories button')
await p.evaluate(()=>document.fonts.ready)
assert.equal((await p.locator('header').boundingBox()).height,height)
await sharp(await p.screenshot()).resize(width>760?720:280).png().toFile('previews/hero'+width+'.png')
await p.click('#scrollCue')
console.log(width,await p.evaluate(()=>scrollY))
}
}finally{await b.close()}})()
