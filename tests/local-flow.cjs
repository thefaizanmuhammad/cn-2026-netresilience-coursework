// Run from the repo root with the local Vite and API servers running.
const assert = require('node:assert/strict')
const { randomUUID } = require('node:crypto')
const { execFileSync } = require('node:child_process')
const { mkdirSync } = require('node:fs')
const { chromium } = require('playwright')

const origin = 'http://localhost:5173'
const api = origin + '/api/v1'
const output = process.argv[2] || 'frontend/.screenshots/local'
const accounts = []
const errors = []
const phone = '+1 (202) 555-0148'
const tcp = { name: 'TCP baseline', protocol: 'tcp', latency_ms: 0, packet_loss_pct: 0,
  bandwidth_kbps: 4096, duration_seconds: 30, contact_phone: phone }
const udp = { name: 'UDP loss study', protocol: 'udp', latency_ms: 45, packet_loss_pct: 1.25,
  bandwidth_kbps: null, duration_seconds: 60, contact_phone: null }

function database(action) {
  const python = process.platform === 'win32' ? '.venv/Scripts/python.exe' : '.venv/bin/python'
  execFileSync(python, ['-B', '-m', 'tests.local_db', action], { input: JSON.stringify(accounts) })
}

async function shot(page, name) {
  await page.evaluate(() => document.fonts.ready)
  assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth))
  await page.screenshot({ path: output + '/' + name + '.png', fullPage: true })
}

async function submit(page, endpoint, status) {
  const [response] = await Promise.all([
    page.waitForResponse(r => r.url() === api + endpoint && r.request().method() === 'POST'),
    page.locator('form button.primary').click(),
  ])
  assert.equal(response.status(), status, endpoint)
  return (await response.json()).data
}

async function credentials(page, email, password) {
  await page.locator('[name=email]').fill(email)
  await page.locator('[name=password]').fill(password)
}

async function signup(browser) {
  const context = await browser.newContext({ viewport: { width: 1280, height: 960 } })
  const page = await context.newPage()
  page.on('pageerror', error => errors.push(error.name))
  const email = 'phase2-' + randomUUID() + '@example.invalid'
  const password = randomUUID()
  await page.goto(origin + '/register')
  await credentials(page, email, password)
  const { id } = await submit(page, '/auth/register', 201)
  const account = { id, email, ids: [] }
  accounts.push(account)
  await page.waitForURL(origin + '/login')
  await page.getByText(/Account created/).waitFor()
  if (accounts.length === 1) await shot(page, 'registered')
  await credentials(page, email, password)
  await submit(page, '/auth/login', 200)
  await page.waitForURL(origin + '/profiles')
  await page.getByText('No profiles yet').waitFor()
  const cookie = (await context.cookies()).find(c => c.name === 'token')
  assert(cookie.httpOnly && cookie.path === '/api/v1' && !cookie.secure && cookie.sameSite === 'Strict')
  assert(await page.evaluate(() => !document.cookie.includes('token=') && !localStorage.length && !sessionStorage.length))
  const me = (await (await context.request.get(api + '/auth/me')).json()).data
  assert(me.id === id && me.role === 'user')
  return { page, account, password, cookie }
}

async function fillProfile(page, profile) {
  for (const [name, value] of Object.entries(profile)) {
    const input = page.locator('[name=' + name + ']')
    if (name === 'protocol') await input.selectOption(value)
    else await input.fill(value === null ? '' : String(value))
  }
}

async function create({ page, account }, profile, evidence) {
  await page.getByRole('link', { name: 'New profile' }).click()
  await fillProfile(page, profile)
  if (evidence) await shot(page, 'profile-form')
  const saved = await submit(page, '/records', 201)
  account.ids.push(saved.id)
  if (profile.contact_phone) {
    account.phoneId = saved.id
    account.phone = phone
  }
  assert.deepEqual(saved, { ...profile, id: saved.id, owner_id: account.id })
  await page.waitForURL(origin + '/profiles')
  await page.getByText('Profile saved.').waitFor()
  await page.getByText(profile.name, { exact: true }).waitFor()
  if (evidence) await shot(page, 'saved')
}

async function verifyList({ page, account }, names) {
  await page.reload()
  await page.locator('tbody tr').first().waitFor()
  const rows = (await (await page.request.get(api + '/records')).json()).data
  assert.deepEqual(rows.map(row => row.id), account.ids)
  assert(rows.every(row => row.owner_id === account.id))
  assert.deepEqual(await page.locator('tbody th').allTextContents(), names)
  assert(!(await page.locator('body').innerText()).includes(phone))
}

async function run(browser) {
  const guest = await browser.newContext()
  const health = await guest.request.get(api + '/health')
  assert.equal(health.status(), 200)
  assert.equal((await health.json()).data.database, true)
  assert.equal((await guest.request.get(api + '/records')).status(), 401)
  assert.equal((await guest.request.post(api + '/records', { data: udp })).status(), 401)
  const authPage = await guest.newPage()
  await authPage.goto(api + '/health')
  await authPage.getByText(/database/).first().waitFor()
  await shot(authPage, 'health')
  await authPage.goto(origin + '/profiles')
  await authPage.waitForURL(origin + '/login')
  await authPage.locator('form button').waitFor()
  await shot(authPage, 'login')
  console.log('PASS proxy health, guest redirect and unauthenticated GET/POST')

  const a = await signup(browser)
  const p = a.page
  await shot(p, 'empty')
  await p.getByRole('link', { name: 'New profile' }).click()
  const invalid = { ...udp, name: '  ', latency_ms: -1, packet_loss_pct: 101,
    bandwidth_kbps: 0, duration_seconds: 1.5, contact_phone: 'abc' }
  await fillProfile(p, invalid)
  await p.getByRole('button', { name: 'Save profile' }).click()
  await p.locator('[aria-invalid=true]').first().waitFor()
  assert.equal(await p.locator('[aria-invalid=true]').count(), 6)
  await shot(p, 'validation')
  await p.getByText('Cancel').click()
  await p.getByText('No profiles yet').waitFor()
  for (const bad of [invalid, { ...udp, protocol: 'icmp' }, { ...udp, duration_seconds: 2147483648 }]) {
    assert.equal((await p.request.post(api + '/records', { data: bad })).status(), 400)
  }
  console.log('PASS registration, login, HttpOnly cookie, empty list, UI and API validation')
  await create(a, tcp)
  await create(a, udp, true)
  await verifyList(a, [udp.name, tcp.name])
  assert((await p.locator('tbody').innerText()).includes('1.25%'))
  await shot(p, 'profiles')
  await p.setViewportSize({ width: 390, height: 844 })
  await shot(p, 'mobile')
  await p.setViewportSize({ width: 1280, height: 960 })
  console.log('PASS TCP and UDP saves, optional values, refresh and hidden phone')

  const b = await signup(browser)
  const other = { ...udp, name: 'UDP delay comparison', latency_ms: 20 }
  await create(b, other)
  await verifyList(b, [other.name])
  await shot(b.page, 'second-account')
  await verifyList(a, [udp.name, tcp.name])
  for (const [viewer, owner] of [[a, b], [b, a]]) {
    const result = await viewer.page.request.get(api + '/records/' + owner.account.ids[0])
    assert.equal(result.status(), 404)
  }
  database('verify')
  console.log('PASS two-way owner isolation, PostgreSQL 16 rows, Fernet round trip and NULL phone')

  await p.locator('summary').click()
  await p.getByText('Change password').click()
  const replacement = randomUUID()
  await p.locator('[name=current_password]').fill(a.password)
  await p.locator('[name=new_password]').fill(replacement)
  await submit(p, '/auth/change-password', 200)
  await p.waitForURL(origin + '/login')
  await p.getByText(/Password changed/).waitFor()
  await shot(p, 'password-changed')
  assert(!(await p.context().cookies()).some(c => c.name === 'token'))
  await guest.addCookies([a.cookie])
  assert.equal((await guest.request.get(api + '/auth/me')).status(), 401)
  await credentials(p, a.account.email, a.password)
  await submit(p, '/auth/login', 401)
  await p.getByText(/Invalid email or password/).waitFor()
  await credentials(p, a.account.email, replacement)
  await submit(p, '/auth/login', 200)
  await p.waitForURL(origin + '/profiles')
  await verifyList(a, [udp.name, tcp.name])
  await p.locator('summary').click()
  await p.getByRole('button', { name: 'Sign out' }).click()
  await p.waitForURL(origin + '/login')
  await p.getByText(/signed out/).waitFor()
  assert.equal((await p.request.get(api + '/records')).status(), 401)
  await shot(p, 'logout')
  assert.deepEqual(errors, [])
  console.log('PASS password change, invalidated old token, old/new credentials, logout, zero page errors')
}

async function main() {
  mkdirSync(output, { recursive: true })
  const browser = await chromium.launch({ channel: 'chrome' })
  try {
    await run(browser)
  } finally {
    await browser.close()
    if (accounts.length) {
      database('cleanup')
      console.log('Cleaned up ' + accounts.length + ' disposable account(s) and their profiles.')
    }
  }
}

main().catch(error => {
  console.error(error.name, error.stack.match(/local-flow\.cjs:\d+/g))
  process.exitCode = 1
})
