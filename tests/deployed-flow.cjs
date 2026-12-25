// Windows lab only. Explicit --reboot restarts BOTH guests. No credentials are persisted.
const assert = require('node:assert/strict')
const { chromium } = require('playwright')
const { randomUUID } = require('node:crypto')
const { execFileSync } = require('node:child_process')
const { setTimeout: wait } = require('node:timers/promises')
const fs = require('node:fs')
const path = require('node:path')
const web = '192.168.40.10'
const api = '192.168.40.20'
const origin = 'http://' + web
const lab = path.join(process.env.LOCALAPPDATA, 'NetResilience', 'phase-2')
const output = process.argv[3] || 'frontend/.screenshots/deployed'
const email = 'phase2-' + randomUUID() + '@example.invalid'
const password = randomUUID()
const changed = randomUUID()
let id, recordId

function ssh(host, command, input) {
  return execFileSync('ssh.exe', ['-i', path.join(lab, 'lab_ed25519'), '-o', 'BatchMode=yes',
    '-o', 'StrictHostKeyChecking=yes', '-o', 'ConnectTimeout=5',
    '-o', 'UserKnownHostsFile=' + path.join(lab, 'known_hosts'), 'ubuntu@' + host, command],
    { encoding: 'utf8', input, timeout: 30000, stdio: ['pipe', 'pipe', 'pipe'] }).trim()
}

function boot(host) {
  const value = ssh(host, 'hostname; cat /proc/sys/kernel/random/boot_id')
  assert(value.startsWith(host === web ? 'BSCS25040-web\n' : 'BSCS25040-api\n'))
  return value
}

async function reboot() {
  const hosts = [web, api]
  const before = hosts.map(boot)
  console.log('Before reboot', ...before)
  for (const host of hosts) ssh(host, 'sudo systemd-run --on-active=4s /usr/bin/systemctl reboot')
  for (let n = 0; n < 80; n++) {
    await wait(7000)
    try {
      const after = hosts.map(boot)
      if (after.some((value, i) => value === before[i])) continue
      ssh(api, 'systemctl is-active --quiet netresilience && systemctl is-active --quiet postgresql@16-main')
      ssh(web, 'systemctl is-active --quiet nginx && curl --max-time 10 -fsS http://192.168.40.10/api/v1/health')
      console.log('After reboot', ...after)
      return
    } catch { /* SSH or the application is still starting. */ }
  }
  throw new Error('Reboot readiness timed out')
}

async function run(browser) {
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 960 } })
  const page = await ctx.newPage()
  const visits = new Set()
  const errors = []
  page.on('pageerror', error => errors.push(error.name))
  page.on('request', request => {
    const url = new URL(request.url())
    if (url.protocol.startsWith('http')) visits.add(url.origin + url.pathname)
  })
  const shot = async name => {
    await page.evaluate(() => document.fonts.ready)
    await page.screenshot({ path: path.join(output, name + '.png'), fullPage: true })
  }
  const fill = (field, value) => page.locator('[name=' + field + ']').fill(value)
  async function send(endpoint, status) {
    const [res] = await Promise.all([
      page.waitForResponse(r => r.url() === origin + '/api/v1/' + endpoint && r.request().method() === 'POST'),
      page.locator('form button.primary').click(),
    ])
    assert.equal(res.status(), status)
    return (await res.json()).data
  }
  async function login(pass, status = 200) {
    await fill('email', email)
    await fill('password', pass)
    await send('auth/login', status)
    if (status === 200) await page.waitForURL(origin + '/profiles')
    else await page.getByText(/Invalid email/).waitFor()
  }
  for (const endpoint of ['health', 'whoami']) {
    const response = await page.goto(origin + '/api/v1/' + endpoint)
    const { data } = await response.json()
    console.log(endpoint, data)
    if (endpoint === 'health') assert(data.hostname === 'BSCS25040-api' && data.ip === api && data.database)
    else assert(data.client_ip === web && data.server_ip === api)
    await shot(endpoint)
  }
  const url = origin + '/api/v1/records'
  assert.equal((await ctx.request.get(url)).status(), 401)
  assert.equal((await ctx.request.post(url, { data: {} })).status(), 401)
  await page.goto(origin + '/profiles/new')
  await page.waitForURL(origin + '/login')
  await page.locator('form button').waitFor()
  await shot('login')
  await page.goto(origin + '/register')
  await fill('email', email)
  await fill('password', password)
  id = (await send('auth/register', 201)).id
  assert(Number.isInteger(id))
  await page.waitForURL(origin + '/login')
  await page.getByText(/Account created/).waitFor()
  await shot('registered')
  await login(password)
  await page.getByText('No profiles yet').waitFor()
  const token = (await ctx.cookies()).find(c => c.name === 'token')
  assert(token.httpOnly && !token.secure && token.path === '/api/v1' && token.sameSite === 'Strict')
  const me = (await (await ctx.request.get(origin + '/api/v1/auth/me')).json()).data
  assert(me.id === id && me.role === 'user')
  console.log('PASS guest GET/POST 401, protected redirect, registration 201, login 200, HttpOnly cookie, /me role user')
  await page.getByText('New profile').click()
  await page.waitForURL(origin + '/profiles/new')
  await page.reload()
  const name = 'TCP latency study'
  await fill('name', name)
  await fill('latency_ms', '25')
  await fill('duration_seconds', '60')
  await fill('packet_loss_pct', '0.5')
  await fill('bandwidth_kbps', '2048')
  await shot('profile-form')
  const saved = await send('records', 201)
  recordId = saved.id
  assert(Number.isInteger(recordId) && saved.owner_id === id)
  await page.getByText('Profile saved.').waitFor()
  await shot('created')
  async function verifyRecord() {
    await page.reload()
    await page.getByRole('rowheader', { name }).waitFor()
    const rows = (await (await ctx.request.get(url)).json()).data
    assert(rows.length === 1 && rows[0].id === recordId && rows[0].owner_id === id && rows[0].name === name)
    const count = ssh(api, 'sudo -u postgres psql -XAt -d netresilience',
      'SELECT count(*) FROM experiment_profiles WHERE id=' + recordId + ' AND owner_id=' + id + ';')
    assert.equal(count, '1')
  }
  await verifyRecord()
  await shot('profiles')
  console.log('PASS deep link reload, profile POST 201, list after reload, matching PostgreSQL row')
  await page.goto(origin + '/change-password')
  await fill('current_password', password)
  await fill('new_password', changed)
  await send('auth/change-password', 200)
  await page.waitForURL(origin + '/login')
  await page.getByText(/Password changed/).waitFor()
  await shot('password-changed')
  const old = await browser.newContext()
  await old.addCookies([token])
  assert.equal((await old.request.get(url)).status(), 401)
  await old.close()
  await login(password, 401)
  await login(changed)
  await verifyRecord()
  console.log('PASS password change, old cookie and password rejected, new password accepted')
  await reboot()
  await verifyRecord()
  await shot('profiles-after-reboot')
  const health = (await (await ctx.request.get(origin + '/api/v1/health')).json()).data
  assert(health.database && health.hostname === 'BSCS25040-api')
  console.log('PASS after both boot IDs changed: authenticated browser reload, same owner and row, database reachable')
  await page.locator('summary').click()
  await page.getByRole('button', { name: 'Sign out' }).click()
  await page.waitForURL(origin + '/login')
  await page.getByText(/signed out/).waitFor()
  await shot('logout')
  assert.equal((await ctx.request.get(url)).status(), 401)
  assert.deepEqual(errors, [])
  assert([...visits].every(u => new URL(u).origin === origin))
  console.log('PASS logout, subsequent 401, no page errors. Browser request URLs:', ...visits)
}

async function main() {
  assert.equal(process.argv[2], '--reboot')
  fs.mkdirSync(output, { recursive: true })
  const browser = await chromium.launch({ channel: 'chrome' })
  try {
    await run(browser)
  } finally {
    await browser.close()
    if (Number.isInteger(id)) {
      const result = ssh(api, 'sudo -u postgres psql -X -v ON_ERROR_STOP=1 -d netresilience',
        "BEGIN; DELETE FROM experiment_profiles WHERE owner_id IN (SELECT id FROM users WHERE id=" +
        id + " AND email='" + email + "'); DELETE FROM users WHERE id=" + id +
        " AND email='" + email + "' AND role='user'; COMMIT;")
      assert(result.includes('DELETE 1'))
      console.log('Disposable test cleanup', result)
    }
  }
}
main().catch(error => {
  console.error(error.name, error.stack.match(/deployed-flow\.cjs:\d+/g))
  process.exitCode = 1
})
