const http=require('node:http'),fs=require('node:fs'),crypto=require('node:crypto')
const db=new (require('node:sqlite').DatabaseSync)(process.env.DB||'buyit.sqlite')
db.exec(`CREATE TABLE IF NOT EXISTS users(email TEXT PRIMARY KEY,salt TEXT,hash TEXT);
CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY,email TEXT,expires INTEGER);
CREATE TABLE IF NOT EXISTS products(id INTEGER PRIMARY KEY,title TEXT,price INTEGER,category INTEGER,seller TEXT,campus TEXT,owner TEXT);
CREATE TABLE IF NOT EXISTS orders(id INTEGER PRIMARY KEY,buyer TEXT,product INTEGER,qty INTEGER,campus TEXT,pickup TEXT);`)
const products=()=>db.prepare('SELECT id,title,price,category,seller,campus FROM products ORDER BY id DESC').all()
if(!products().length){
const samples=[['Daisy crochet tote',549,6,'Yarn by Riya'],['Cherry cupcake',90,7,'Aanya Bakes'],['Pearl jhumkas',199,4,'Tara Studio'],['Paper flower bouquet',249,2,'The Paper Club'],['Floral mehndi • one hand',150,0,'Henna by Noor'],['Chocolate chip cookies',120,1,'Aanya Bakes'],['Crochet teddy',399,3,'Yarn by Riya'],['Blue floral dress',699,5,'Mira’s Closet']]
for(const row of samples.reverse())db.prepare("INSERT INTO products VALUES(NULL,?,?,?,?,'',NULL)").run(...row)
}
function check(ok,msg='Please check your details.'){if(!ok)throw new Error(msg)}
function api(path,req,res,b){
const token=req.headers.cookie?.match(/(?:^|; )session=(\w+)/)?.[1]||''
let user=db.prepare('SELECT email FROM sessions WHERE token=? AND expires>?').get(token,Date.now())?.email
if(path==='register'||path==='login'){
const email=String(b.email).trim().toLowerCase()
check(/^\S+@\S+\.\S+$/.test(email)&&typeof b.password==='string'&&b.password.length>=8)
const account=db.prepare('SELECT * FROM users WHERE email=?').get(email)
const salt=account?.salt||crypto.randomUUID(), hash=crypto.scryptSync(b.password,salt,64).toString('hex')
if(path==='register'){
check(!account,'Email already registered. Please sign in.')
db.prepare('INSERT INTO users VALUES(?,?,?)').run(email,salt,hash)
}else check(account?.hash===hash,'Incorrect email or password.')
const key=crypto.randomBytes(32).toString('hex')
db.prepare('INSERT INTO sessions VALUES(?,?,?)').run(key,email,Date.now()+604800000)
res.setHeader('Set-Cookie','session='+key+'; HttpOnly; SameSite=Strict; Path=/; Max-Age=604800')
user=email
}
if(path==='logout'){
db.prepare('DELETE FROM sessions WHERE token=?').run(token)
user=null
}
if(['sell','order'].includes(path)){
check(user,'Please sign in again.')
check(['North Campus','South Campus','Main Campus'].includes(b.campus),'Select a campus.')
if(path==='sell'){
check([b.title,b.seller].every(s=>typeof s==='string'&&s.trim()&&s.length<=60)&&Number.isInteger(b.category)&&b.category>=0&&b.category<6&&Number.isInteger(b.price)&&b.price>0&&b.price<=100000)
db.prepare('INSERT INTO products VALUES(NULL,?,?,?,?,?,?)').run(b.title,b.price,b.category,b.seller,b.campus,user)
}else{
check(b.pickup?.trim()&&b.pickup.length<=120&&Object.keys(b.cart).length)
const rows=Object.entries(b.cart).map(([id,qty])=>{
const p=db.prepare('SELECT * FROM products WHERE id=?').get(Number(id))
check(p&&(!p.campus||p.campus===b.campus)&&Number.isInteger(qty)&&qty>0&&qty<=99,'Review your cart and campus.')
return [user,p.id,qty,b.campus,b.pickup]
})
db.exec('BEGIN')
try{for(const r of rows)db.prepare('INSERT INTO orders VALUES(NULL,?,?,?,?,?)').run(...r);db.exec('COMMIT')}catch(e){db.exec('ROLLBACK');throw e}
}
}
const orders=user?db.prepare('SELECT orders.*,owner IS NULL AS demo,owner=? AS incoming FROM orders JOIN products ON products.id=product WHERE buyer=? OR owner=? ORDER BY orders.id DESC').all(user,user,user):[]
return {user,orders,products:products()}
}
const server=http.createServer(async(req,res)=>{
const path=req.url.split('?')[0].slice(1)||'index.html'
if(path==='favicon.ico'){res.writeHead(204);res.end();return}
if(req.method==='POST'&&req.headers['content-type']==='application/json'){
res.setHeader('Content-Type','application/json')
try{
let data=''
req.setEncoding('utf8')
for await(const part of req){data+=part;check(data.length<20000)}
res.end(JSON.stringify(api(path,req,res,JSON.parse(data))))
}catch(e){res.statusCode=400;res.end(JSON.stringify({error:e.code?'Could not save. Please try again.':e.message}))}
return
}
if(/^[\w.-]+$/.test(path)&&fs.existsSync('public/'+path)&&fs.statSync('public/'+path).isFile()){
res.setHeader('Content-Type',({html:'text/html; charset=utf-8',css:'text/css',js:'text/javascript',webp:'image/webp',woff2:'font/woff2'})[path.split('.').pop()]||'text/plain')
fs.createReadStream('public/'+path).pipe(res)
}else{res.statusCode=404;res.end()}
})
const host='127.0.0.1'
const port=Number(process.env.PORT||3000)
server.on('listening',()=>console.log('Stockout ready at http://'+host+':'+server.address().port+'/'))
server.on('error',async error=>{
  if(error.code!=='EADDRINUSE')throw error
  const url='http://'+host+':'+port+'/'
  try{
    const response=await fetch(url,{signal:AbortSignal.timeout(1500),redirect:'error'})
    if(response.ok&&(await response.text()).includes('<title>Stockout!')){
      console.log('Stockout is already running at '+url)
      return
    }
  }catch{}
  console.log('Port '+port+' is busy. Using an available port.')
  server.listen(0,host)
})
server.listen(port,host)
