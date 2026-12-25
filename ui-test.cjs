// Bedien het echte formulier / Exercise the real form
const {chromium}=require('playwright')
const assert=require('node:assert/strict')
;(async()=>{
 const browser=await chromium.launch()
 try {
  for(const [locale,width] of [['nl-NL',390],['en-GB',1366],['en-GB',320],['nl-NL',1280]]){
   const page=await browser.newPage({locale,viewport:{width,height:870},
    httpCredentials:{username:'frame',password:process.env.TEST_PASSWORD}})
   const errors=[]
   page.on('pageerror',error=>errors.push(error.message))
   await page.goto('http://127.0.0.1:8789/')
   await page.waitForSelector('#make:enabled')
   assert.equal(await page.locator('h1').innerText(),locale==='nl-NL'?'Je fotoreeks':'Your slideshow')
   await page.waitForSelector('#hero img')
   assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
   await page.evaluate(()=>Promise.all(Array.from(document.images,img=>img.decode())))
   await page.screenshot({path:'screen-'+width+'.png',fullPage:true})
   const thumbnail=await page.locator('#strip button').count()
   if(thumbnail>1){
    await page.locator('nav button').last().click()
    assert.match(await page.innerText('#caption'),/^2 /)
   }
   await page.selectOption('#source','icloud')
   assert(await page.locator('#link').isVisible())
   await page.selectOption('#source','nas')
   await page.selectOption('#album','Studio')
   await page.fill('#hours','48')
   await page.selectOption('#lang',locale==='nl-NL'?'en':'nl')
   assert.equal(await page.innerText('h1'),locale==='nl-NL'?'Your slideshow':'Je fotoreeks')
   assert.equal(await page.inputValue('#hours'),'48')
   assert.equal(await page.inputValue('#album'),'Studio')
   await page.selectOption('#lang',locale.slice(0,2))
   const seasonal=page.locator('#seasonal')
   const before=await seasonal.isChecked()
   await seasonal.click()
   const response=page.waitForResponse(r=>r.url().endsWith('/make'))
   await page.click('#make')
   assert.equal((await response).status(),200)
   await page.waitForSelector('#saveResult:not(:empty)')
   if(width<=850)assert(await page.evaluate(()=>document.querySelector('#hero').getBoundingClientRect().top<innerHeight))
   await page.reload()
   await page.waitForSelector('#make:enabled')
   assert.equal(await seasonal.isChecked(),!before)
   assert.equal(await page.inputValue('#hours'),'48')
   assert.equal(await page.inputValue('#album'),'Studio')
   assert.deepEqual(errors,[])
   await page.close()
  }
 } finally {await browser.close()}
})().catch(error=>{console.error(error);process.exitCode=1})
