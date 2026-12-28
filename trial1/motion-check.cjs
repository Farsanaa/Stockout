const {chromium}=require('playwright'),sharp=require('sharp')
;(async()=>{
const b=await chromium.launch({channel:'chrome',args:['--no-proxy-server']})
try{
const p=await b.newPage({viewport:{width:960,height:660}})
await p.goto('http://127.0.0.1:3188/')
const frames=[]
for(const t of [0,190,440,820,1020,1320,1590,1875,2130,2390,2655,3250]){
await p.evaluate(time=>document.getAnimations().forEach(a=>{a.pause();a.currentTime=time}),t)
const input=await sharp(await p.screenshot({clip:{x:240,y:230,width:480,height:200}})).resize(280).png().toBuffer()
frames.push({input,left:frames.length%3*281,top:Math.floor(frames.length/3)*118})
}
await sharp({create:{width:843,height:472,channels:3,background:'#222'}}).composite(frames).png().toFile('previews/frames.png')
}finally{await b.close()}
})()

