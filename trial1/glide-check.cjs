const {chromium}=require('playwright'),sharp=require('sharp')
;(async()=>{
const b=await chromium.launch({channel:'chrome',args:['--no-proxy-server']})
try{
for(const width of [1280,390]){
const p=await b.newPage({viewport:{width,height:850}})
p.on('pageerror',console.error)
await p.goto('http://127.0.0.1:3188/')
const frames=[]
const box=await p.locator('.search').boundingBox()
for(const time of [5250,5750,6300]){
await p.evaluate(t=>document.getAnimations().forEach(a=>{a.pause();a.currentTime=t}),time)
const input=await p.screenshot({clip:{x:box.x-10,y:box.y-10,width:box.width+20,height:120}})
frames.push({input,left:0,top:frames.length*121})
}
await sharp({create:{width:Math.ceil(box.width)+22,height:364,channels:3,background:'#fff'}}).composite(frames).png().toFile('previews/glide'+width+'.png')
}
}finally{await b.close()}
})()
