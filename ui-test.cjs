// Bedien het echte formulier / Exercise the real form
const {chromium}=require('playwright')
const assert=require('node:assert/strict')
;(async()=>{
 const browser=await chromium.launch()
 try {
  for(const [locale,width] of [['nl-NL',390],['en-GB',1366],['en-GB',320],['nl-NL',1280]]){
   const page=await browser.newPage({locale,viewport:{width,height:870}})
   const errors=[]
   page.on('pageerror',error=>errors.push(error.message))
   const signIn=async password=>{
    await page.fill('#password',password)
    await page.click('#go')
   }
   await page.goto('http://127.0.0.1:8789/')
   await page.waitForURL('**/login')
   assert.equal(await page.innerText('#go'),locale==='nl-NL'?'Inloggen':'Sign in')
   assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
   await page.screenshot({path:'screen-login-'+width+'.png'})
   await signIn('onjuist')
   await page.waitForSelector('#error:not(:empty)')
   await signIn(process.env.TEST_PASSWORD)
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
   // Wijzigingen zijn zichtbaar en terug te draaien / Edits are flagged and can be undone
   assert(await page.locator('#undo').isHidden())
   await page.selectOption('#source','icloud')
   assert(await page.locator('#undo').isVisible())
   await page.click('#undo')
   await page.waitForFunction(()=>document.querySelector('#source').value==='nas'&&document.querySelector('#undo').hidden)
   // De bewaarknop blijft in beeld / The save button stays in view
   if(width>960)assert(await page.evaluate(()=>document.querySelector('#make').getBoundingClientRect().bottom<=innerHeight))
   for(const [open,name] of [['#manageTV','#television'],['#openDisk','#disk'],['#pick','#picker']]){
    await page.click(open)
    await page.waitForSelector(name+'[open]')
    assert(await page.evaluate(name=>{const box=document.querySelector(name);return box.scrollWidth<=box.clientWidth},name))
    await page.locator(name+' button').first().click()
   }
   // Een foutmelding blijft staan na verversen / An error survives the refresh
   await page.click('#manageTV')
   await page.fill('#tvHost','8.8.8.8')
   await page.click('#pairTV')
   await page.waitForSelector('#tvResult:not(:empty)')
   await page.waitForResponse(r=>r.url().endsWith('/state'))
   await page.waitForTimeout(300)
   assert(await page.locator('#tvResult').innerText())
   await page.click('#closeTV')
   await page.selectOption('#source','icloud')
   // Albums op naam toevoegen, wijzigen en verwijderen / Add, rename and remove named albums
   const idle=async()=>{
    for(let n=0;n<240;n++){
     if(!(await (await page.request.get('http://127.0.0.1:8789/state')).json()).busy){
      await page.evaluate(()=>update())
      return
     }
     await page.waitForTimeout(250)
    }
    throw Error('busy')
   }
   assert(await page.locator('#clouds label').count()===0)
   await idle()
   await page.click('#manageAlbums')
   for(const [name,code] of [['Kids','B12abcdefg'],['Alle reizen van ons gezin','B12hijklmn']]){
    // Meteen achter elkaar, zonder op de controle te wachten / Back to back, without waiting for the check
    await page.fill('#albumName',name)
    await page.fill('#link','https://www.icloud.com/sharedalbum/#'+code)
    await page.click('#addAlbum')
    await page.locator('#albumList li').filter({hasText:name}).waitFor()
   }
   await page.fill('#albumName','kids');await page.fill('#link','https://www.icloud.com/sharedalbum/#B12zzzzzzz')
   await page.click('#addAlbum')
   await page.waitForSelector('#albumResult.danger')
   assert.match(await page.innerText('#albumResult'),/naam|name/)
   await page.locator('#albumList li').first().locator('button').first().click()
   await page.fill('#albumList input','Kinderen')
   await page.keyboard.press('Enter')
   await page.locator('#albumList li').filter({hasText:'Kinderen'}).waitFor()
   assert(await page.evaluate(()=>{const box=document.querySelector('#albums');return box.scrollWidth<=box.clientWidth}))
   await page.screenshot({path:'screen-albums-'+width+'.png'})
   await page.click('#closeAlbums')
   assert.deepEqual(await page.locator('#clouds input').evaluateAll(all=>all.map(b=>b.checked)),[true,false])
   await page.screenshot({path:'screen-choose-'+width+'.png',fullPage:true})
   // Een ander vinkje telt als wijziging / Ticking another album counts as an edit
   await idle()
   await page.click('#make')
   await page.waitForSelector('#saveResult:not(:empty)')
   await idle()
   await page.waitForFunction(()=>document.querySelector('#undo').hidden)
   await page.locator('#clouds input').nth(1).click()
   assert(await page.locator('#undo').isVisible())
   await page.click('#undo')
   await page.waitForFunction(()=>document.querySelector('#undo').hidden&&!document.querySelectorAll('#clouds input')[1].checked)
   await page.click('#manageAlbums')
   const asked=[]
   page.on('dialog',d=>{asked.push(d.message());d.accept()})
   for(const name of ['Kinderen','Alle reizen van ons gezin']){
    await idle()
    await page.locator('#albumList li').filter({hasText:name}).locator('.danger').click()
    await page.locator('#albumList li').filter({hasText:name}).waitFor({state:'detached'})
    assert(asked.pop().includes(name))
   }
   await page.click('#closeAlbums')
   await idle()
   await page.selectOption('#source','nas')
   await page.selectOption('#album','Studio')
   await page.fill('#hours','48')
   assert.equal(await page.locator('#layouts input').count(),8)
   const pick=name=>page.locator('#layouts label').filter({has:page.locator('[value='+name+']')}).click()
   await pick('Strak')
   assert(await page.locator('#gap').isVisible()&&await page.locator('#fit').isVisible())
   await pick('Vormen')
   assert(await page.locator('#gap').isHidden()&&await page.locator('#fit').isHidden())
   await page.selectOption('#lang',locale==='nl-NL'?'en':'nl')
   assert.equal(await page.innerText('h1'),locale==='nl-NL'?'Your slideshow':'Je fotoreeks')
   assert.equal(await page.inputValue('#hours'),'48')
   assert.equal(await page.inputValue('#album'),'Studio')
   await page.selectOption('#lang',locale.slice(0,2))
   // Bij één foto per dia is er niets te wisselen / One photo per slide leaves nothing to change
   const most=n=>page.locator('#counts label').filter({has:page.locator('[value="'+n+'"]')}).click()
   assert(await page.locator('#gradual').isVisible())
   await most(1)
   assert(await page.locator('#gradualRow').isHidden())
   await most(6)
   const gradual=await page.locator('#gradual').isChecked()
   await page.locator('#gradual').click()
   const seasonal=page.locator('#seasonal')
   const before=await seasonal.isChecked()
   await seasonal.click()
   const response=page.waitForResponse(r=>r.url().endsWith('/make'))
   await page.click('#make')
   assert.equal((await response).status(),200)
   await page.waitForSelector('#saveResult:not(:empty)')
   if(width<=960)assert(await page.evaluate(()=>document.querySelector('#hero').getBoundingClientRect().top<innerHeight))
   await page.reload()
   await page.waitForSelector('#make:enabled')
   assert.equal(await seasonal.isChecked(),!before)
   assert.equal(await page.locator('#gradual').isChecked(),!gradual)
   assert.equal(await page.inputValue('#hours'),'48')
   assert(await page.locator('#layouts [value=Vormen]').isChecked())
   assert.equal(await page.inputValue('#album'),'Studio')
   // Zonder verbinding verschijnt uitleg / An explanation appears without a connection
   await page.waitForFunction(()=>navigator.serviceWorker.controller)
   const worker=page.context().serviceWorkers()[0]
   await worker.evaluate(()=>{self.online=self.fetch;self.fetch=()=>Promise.reject(Error('offline'))})
   await page.reload()
   assert.match(await page.innerText('h1'),/NAS/)
   await worker.evaluate(()=>{self.fetch=self.online})
   await page.click('a')
   await page.waitForSelector('#make:enabled')
   const session=await page.context().newCDPSession(page)
   assert.deepEqual((await session.send('Page.getInstallabilityErrors')).installabilityErrors.filter(e=>e.errorId!=='in-incognito'),[])
   assert(await page.locator('#install').isHidden())
   await page.evaluate(()=>{
    const offer=new Event('beforeinstallprompt',{cancelable:true})
    offer.prompt=()=>{window.prompted=true}
    dispatchEvent(offer)
   })
   assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
   await page.click('#install')
   assert(await page.evaluate(()=>window.prompted)&&await page.locator('#install').isHidden())
   await page.click('#logout')
   await page.waitForURL('**/login')
   assert.equal((await page.request.get('http://127.0.0.1:8789/state')).status(),401)
   assert.deepEqual(errors,[])
   await page.close()
  }
 } finally {await browser.close()}
})().catch(error=>{console.error(error);process.exitCode=1})
