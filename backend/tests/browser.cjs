const { chromium } = require('playwright-core');
const assert = require('node:assert/strict');

async function main() {
  const browser = await chromium.launch({channel:'chrome', headless:true});
  try {
    const page = await browser.newPage({viewport:{width:1440,height:1000}});
    page.setDefaultTimeout(6000);
    const errors = [];
    page.on('pageerror', err => errors.push(err.message));
    const click = selector => page.locator(selector).first().click();
    const visible = selector => page.waitForSelector(selector);
    const fit = async () => assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    const login = async (name, password) => {
      await page.fill('[name=university_email]', name + '@demo.test');
      await page.fill('[name=password]',password);
      await click('#login button');
      await visible('#board');
    };
    await page.goto(process.env.URL);
    await visible('#welcome');
    assert.equal(await page.evaluate(()=>document.querySelector('#welcome').offsetWidth),1296);
    const fonts = await page.evaluate(async () => {
      await document.fonts.ready;
      return [...document.fonts].filter(f=>f.family==='IranYekan' && f.status==='loaded').map(f=>f.weight);
    });
    const localFonts = require('node:path').resolve(__dirname, '../../code/userStoryTest/Submit-Ad/local-fonts.css');
    if (require('node:fs').existsSync(localFonts)) {
      assert.deepEqual(fonts.sort(),['400','500','700']);
    } else {
      const loaded = await page.evaluate(async () => {
        const family = getComputedStyle(document.body).fontFamily;
        const faces = [...document.fonts].filter(f => f.family === 'Vazirmatn');
        const usedByPage = faces.some(f => f.status === 'loaded');
        const weights = await Promise.all([400, 500, 700].map(async weight => {
          const matches = await document.fonts.load(weight + ' 16px Vazirmatn', 'آگهی ۱۴۰۵ Find My');
          return matches.length >= 2 && matches.every(f => f.status === 'loaded');
        }));
        return family.includes('Vazirmatn') && usedByPage && weights.every(Boolean);
      });
      assert(loaded, 'Bundled Vazirmatn should render Persian and Latin text at all three weights');
    }
    await click('#signup');
    await visible('#signupHelp');
    await click('#backLogin');
    await login('student', process.env.STUDENT_PASS);
    await page.reload();
    await visible('#add');
    for (const kind of ['LOST','FOUND']) {
      await click('#add');
      await page.check('[name=type][value="'+kind+'"]');
      await click('#create button[type=submit]');
      await visible('#create [aria-invalid=true]');
      await page.selectOption('[name=category]',kind==='LOST'?'Other':'Electronics');
      await page.fill('[name=title]',kind + ' laptop');
      await page.fill('[name=desc]','A computer found in the library');
      await page.fill('[name=place]','A1');
      await click('#itemDate');
      await visible('#picker');
      assert(await page.isDisabled('#nextMonth'));
      const today = page.locator('#days [aria-current=date]');
      const day = Number(await today.getAttribute('data-day'));
      assert.equal(await page.locator('#days button:enabled').count(),day);
      if (kind==='LOST') {
        await page.selectOption('#pickYear','1402');
        await page.selectOption('#pickMonth','12');
        assert.equal(await page.locator('#days button').count(),29);
        await click('#nextMonth');
        assert.equal(await page.inputValue('#pickYear'),'1403');
        assert.equal(await page.inputValue('#pickMonth'),'1');
        await page.selectOption('#pickMonth','12');
        await click('#days [data-day="30"]');
        assert.equal(await page.inputValue('#itemDate'),'۱۴۰۳/۱۲/۳۰');
      } else {
        await click('#prevMonth');
        await click('#today');
      }
      await click('#create button[type=submit]');
      await visible('#outcome');
      await click('#outcome .back');
      await visible('article:has-text("' + kind + ' laptop")');
    }
    await page.selectOption('#kind','FOUND');
    assert.equal(await page.locator('article').count(),1);
    await page.selectOption('#category','Other');
    await visible('#results .empty');
    await click('#results .empty button');
    await visible('article:nth-child(2)');
    await click('#mine');
    await visible('tbody tr:nth-child(2)');
    await page.fill('[name=q]', '  lost ');
    await click('#search button');
    await visible('tr:has-text("LOST laptop")');
    assert.equal(await page.locator('tbody tr').count(),1);
    await click('tbody .view');
    await visible('#content a');
    await visible('#content dd:has-text("۳۰ اسفند ۱۴۰۳")');
    assert.equal(await page.textContent('#content .address a'),'student@demo.test');
    assert.equal(await page.locator('#content .danger').count(),0);
    await click('#content .return');
    await click('#confirm [value=no]');
    await click('#content .return');
    await click('#confirm [value=yes]');
    await visible('#results .empty');
    await click('#logout');
    await page.setViewportSize({width:375,height:780});
    await visible('#welcome');
    await fit();
    await login('admin', process.env.ADMIN_PASS);
    await visible('tbody tr:nth-child(2)');
    assert.equal(await page.isVisible('#add'), false);
    await fit();
    await click('[data-status=ACTIVE]');
    assert.equal(await page.locator('tbody tr').count(),1);
    await click('tbody .view');
    await fit();
    await click('#content .return');
    await click('#confirm [value=yes]');
    await visible('#results .empty');
    await click('[data-status=RETURNED]');
    await visible('tbody tr:nth-child(2)');
    assert.equal(await page.locator('tbody .RETURNED').count(),2);
    await click('tbody .danger');
    await click('#confirm [value=yes]');
    await page.waitForFunction(() => document.querySelectorAll('tbody tr').length === 1);
    await click('#logout');
    await login('student',process.env.STUDENT_PASS);
    await visible('#results .empty');
    await click('#add');
    await fit();
    await click('#pickDate');
    await visible('#picker');
    await fit();
    const pickerBox = await page.locator('#picker').boundingBox();
    assert(pickerBox.x >= 0 && pickerBox.x + pickerBox.width <= 375);
    const original = await page.inputValue('#itemDate');
    await page.keyboard.press('ArrowRight');
    await page.keyboard.press('Enter');
    assert.notEqual(await page.inputValue('#itemDate'),original);
    await click('#pickDate');
    await page.keyboard.press('Escape');
    await page.waitForSelector('#picker',{state:'hidden'});
    // Exercise pagination using only the isolated browser-test database.
    for (let i=0; i<7; i++) {
      const token = await page.request.get(process.env.URL+'/api/csrf-token');
      const response = await page.request.post(process.env.URL+'/api/listings', {
        headers:{'X-CSRFToken':(await token.json()).csrf_token},
        data:{type:'FOUND',title:'کیف شماره '+i,description:'کیف پارچه‌ای در کتابخانه دانشگاه',
          location:'کتابخانه',category:'Other',item_date:'2024-01-01'}
      });
      assert.equal(response.status(),201);
    }
    await click('#all');
    await visible('article:nth-child(6)');
    await fit();
    await click('#pages button:last-child');
    assert.equal(await page.locator('article').count(),1);
    await click('article button');
    await visible('#content a');
    await fit();
    assert.deepEqual(errors,[]);
    console.log('PASS: typography, filters, student and staff, confirmations, desktop and mobile');
  } finally { await browser.close(); }
}
main().catch(error => {console.error(error); process.exitCode = 1;});
