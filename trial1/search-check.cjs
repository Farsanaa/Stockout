const {chromium}=require('playwright'),sharp=require('sharp')
;(async()=>{
const b=await chromium.launch({channel:'chrome',args:['--no-proxy-server']})
try{
const p=await b.newPage()
p.on('pageerror',console.error)
await p.goto('http://127.0.0.1:3188/')
await p.waitForTimeout(6400)
for(const width of [1440,768,390,320]){
await p.setViewportSize({width,height:850})
await p.evaluate(()=>scrollTo(0,0))
const shot=async suffix=>{const box=await p.locator('.search').boundingBox();await sharp(await p.screenshot()).extract({left:Math.floor(box.x)-10,top:Math.floor(box.y)-10,width:Math.ceil(box.width)+20,height:Math.ceil(box.height)+(suffix?195:22)}).png().toFile('previews/search'+width+suffix+'.png')}
await shot('')
await p.fill('#query','cro')
await p.waitForTimeout(300)
await shot('focus')
await p.click('#matches button:first-child')
await p.waitForSelector('dialog[open]')
await p.click('.close')
await p.fill('#query','')
await p.locator('#query').blur()
}
for(const hint of (await p.innerText('.examples span')).split('/').join('').split('\n')){await p.fill('#query',hint);console.log(hint,await p.locator('#matches button').count())};await p.fill('#query','mehndi')
await p.click('.submitSearch')
console.log(await p.innerText('#products'))
}finally{await b.close()}
})()


