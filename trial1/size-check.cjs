const {chromium}=require('playwright'),sharp=require('sharp')
;(async()=>{const b=await chromium.launch({channel:'chrome'});try{
for(const [width,height] of [[1280,720],[1920,1080],[390,844],[1536,864]]){
const p=await b.newPage({viewport:{width,height},reducedMotion:'reduce'})
await p.goto('http://127.0.0.1:3000/signin.html')
await p.evaluate(()=>document.fonts.ready)
console.log(width,await p.evaluate(()=>document.documentElement.scrollHeight))
await sharp(await p.screenshot({fullPage:true})).resize(width>500?640:240).png().toFile('previews/sign'+width+'.png')
}
}finally{await b.close()}})()
