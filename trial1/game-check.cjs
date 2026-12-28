const {chromium}=require('playwright'),assert=require('node:assert/strict')
;(async()=>{const b=await chromium.launch({channel:'chrome'});try{
await Promise.all([1280,390].map(async width=>{
const p=await b.newPage({viewport:{width,height:800},hasTouch:width===390,reducedMotion:'reduce'})
p.on('pageerror',console.error)
p.setDefaultTimeout(12000)
await p.goto('http://127.0.0.1:3000/')
await p.click('.marketBag')
assert(await p.locator('dialog').isHidden());await p.screenshot({path:'previews/game'+width+'.png'})
await p.click('.gamePrompt button')
const a=await p.locator('.arena').boundingBox()
await p.keyboard.down('ArrowLeft')
await p.waitForTimeout(170)
await p.keyboard.up('ArrowLeft')
assert(parseFloat(await p.locator('.catcher').evaluate(e=>e.style.left))<50)
for(let i=0;i<45;i++){
const item=await p.locator('.goodie').first().boundingBox({timeout:250}).catch(()=>null)
if(item){
if(width===390)await p.touchscreen.tap(item.x+21,a.y+100)
else await p.mouse.move(item.x+21,a.y+100)
}
await p.waitForTimeout(230)
}
await p.waitForSelector('.gamePrompt button',{timeout:8000})
console.log(width,await p.innerText('.gamePrompt'))
assert(Number(await p.innerText('#points'))>0)
await p.click('.gamePrompt button')
await p.click('.leaveGame')
assert(await p.locator('#query').isVisible())
}))
}finally{await b.close()}})()

