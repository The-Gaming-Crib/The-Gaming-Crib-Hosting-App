// Runs the app's login script in Chromium against stand-ins for the Pterodactyl and Hestia login pages.
const fs = require('fs'), path = require('path'), assert = require('assert');
const { chromium } = require('playwright');
const java = fs.readFileSync(path.join(__dirname, '../android/app/src/main/java/net/thegamingcrib/panel/Script.java'), 'utf8');
const block = java.slice(java.indexOf('LOGIN ='), java.indexOf('})";') + 4);
const LOGIN = block.match(/"(?:\\.|[^"\\])*"/g).map(s => JSON.parse(s)).join('');

const page1 = '<form method="get" action="/login/next"><input type="hidden" name="token" value="t"><input type="text" name="user"><button type="submit">Next</button></form>';
const page2 = '<form method="get" action="/home"><input type="password" name="password"><button type="submit">Login</button></form>';
// Like a React form: only values announced by an input event count.
const ptero = '<form><input name="username"><input type="password" name="password"><button type="submit">Login</button></form><script>' +
  'const state={};document.querySelectorAll("input").forEach(i=>i.addEventListener("input",()=>state[i.name]=i.value));' +
  'document.querySelector("form").addEventListener("submit",e=>{e.preventDefault();window.submitted=(window.submitted||[]).concat([[state.username,state.password]])})</script>';
const account = '<form><input name="username"><input type="password" name="password"><button type="submit">Update</button></form>';

(async () => {
  const browser = await chromium.launch();
  async function run(url, options) {
    const page = await browser.newPage(), messages = [], visited = [];
    page.on('dialog', d => { messages.push(d.defaultValue()); d.accept(''); });
    await page.route('**/*', route => {
      const p = new URL(route.request().url()).pathname;
      visited.push(p);
      const body = { '/login/': page1, '/login/next': page2, '/auth/login': ptero, '/account': account }[p] || 'home';
      route.fulfill({ contentType: 'text/html', body });
    });
    // The app injects after every page load, with the flags updated from "sent" messages.
    const flags = { ...options };
    page.on('load', () => {
      messages.filter(m => m.startsWith('sent\n')).forEach(m => { flags[m.split('\n')[1]] = false; });
      page.evaluate(LOGIN + '(' + JSON.stringify(flags) + ')').catch(() => {});
    });
    await page.goto('https://panel.test' + url);
    await page.waitForTimeout(3500);
    return { page, messages, visited };
  }
  const base = { name: 'evan', secret: 'p@ss "w\'ord', user: true, pass: true };

  let r = await run('/auth/login', { ...base, path: '/auth/login' });
  assert.deepStrictEqual(await r.page.evaluate(() => window.submitted), [['evan', base.secret]]);
  console.log('ok  game panel: filled and logged in once');

  r = await run('/login/', { ...base, path: '/login' });
  assert.deepStrictEqual(r.visited.filter(p => !p.includes('favicon')), ['/login/', '/login/next', '/home']);
  console.log('ok  web hosting: both steps logged in');

  r = await run('/account', { ...base, path: '/auth/login' });
  assert.strictEqual(await r.page.inputValue('[name=password]'), '');
  assert.strictEqual(r.messages.length, 0);
  console.log('ok  other pages with a password box are left alone');

  r = await run('/auth/login', { ...base, name: '', secret: '', path: '/auth/login' });
  await r.page.fill('[name=username]', 'sam');
  await r.page.fill('[name=password]', 'hunter2');
  await r.page.click('button');
  assert(r.messages.includes('save\nsam\nhunter2'));
  console.log('ok  first manual login is remembered');

  r = await run('/auth/login', { ...base, user: false, pass: false, path: '/auth/login' });
  assert.strictEqual(await r.page.inputValue('[name=password]'), base.secret);
  assert.strictEqual(await r.page.evaluate(() => window.submitted), undefined);
  console.log('ok  after logging out it fills the form but does not log back in');
  await browser.close();
})().catch(e => { console.error(e.message); process.exit(1); });
