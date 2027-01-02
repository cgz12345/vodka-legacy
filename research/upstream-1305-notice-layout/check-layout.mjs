import { readFileSync, writeFileSync, mkdtempSync, existsSync, rmSync } from 'node:fs'
import { spawnSync } from 'node:child_process'
import { tmpdir } from 'node:os'
import { join, resolve } from 'node:path'
import { pathToFileURL } from 'node:url'
import assert from 'node:assert/strict'

const root = resolve(process.argv[2])
const mode = process.argv[3] || 'patched'
assert.ok(['stock', 'patched'].includes(mode))
const candidates = [
  process.env.CHROME_PATH,
  join(process.env.PROGRAMFILES || 'C:/Program Files', 'Google/Chrome/Application/chrome.exe'),
  join(process.env['PROGRAMFILES(X86)'] || 'C:/Program Files (x86)', 'Google/Chrome/Application/chrome.exe'),
  join(process.env['PROGRAMFILES(X86)'] || 'C:/Program Files (x86)', 'Microsoft/Edge/Application/msedge.exe'),
].filter(Boolean)
const browser = candidates.find(existsSync)
assert.ok(browser, 'Hosted browser executable required; no skip')
const css = ['style.css', 'redesign.css'].map(name => readFileSync(join(root, 'launcher/src', name), 'utf8')).join('\n')
const dir = mkdtempSync(join(tmpdir(), 'notice-1305-'))
try {
  const page = join(dir, 'fixture.html')
  writeFileSync(page, `<!doctype html><html dir="ltr"><meta charset="utf-8"><style>${css}</style>
  <div id="app"><div class="notices" id="notices" style="width:340px">
    <div class="notice error" id="core-mismatch" role="alert" hidden>Core mismatch</div>
    <div class="notice" id="notice" role="status">
      <div class="notice-body"><span id="message">A status notice that can wrap when the window becomes narrow.</span>
      <div class="notice-actions"><button type="button">Review configuration</button></div></div>
      <button class="notice-close" aria-label="Dismiss notice">×</button>
    </div>
    <div class="launch-notices" id="launch"><div class="callout" id="first" hidden><div class="callout-body">First warning</div></div>
    <div class="callout" id="second" hidden><div class="callout-body">Second warning</div></div></div>
  </div></div><output id="result" data-status="not-run"></output>
  <script>
  const get = id => document.getElementById(id)
  const rect = id => get(id).getBoundingClientRect()
  const near = (a,b) => Math.abs(a-b) <= 1.5
  const check = (condition, label) => { if (!condition) throw Error(label) }
  try {
    const launch = get('launch'), notice = get('notice'), parent = get('notices')
    const close = notice.querySelector('.notice-close')
    check(getComputedStyle(launch).display === 'none', 'empty launch list is not hidden')
    for (const direction of ['ltr','rtl']) {
      document.documentElement.dir = direction
      for (const width of [340,240]) {
        parent.style.width = width + 'px'
        get('first').hidden = false
        get('second').hidden = false
        check(getComputedStyle(launch).display === 'grid', 'launch list is not grid')
        check(near(rect('first').top - rect('notice').bottom, 10), 'outer notice spacing')
        check(near(rect('second').top - rect('first').bottom, 10), 'inner notice spacing')
        check(near(rect('first').left,rect('second').left) && near(rect('first').right,rect('second').right), 'callout alignment')
        const text = rect('message'), line = parseFloat(getComputedStyle(notice).lineHeight)
        const closeBox = close.getBoundingClientRect()
        check(near(closeBox.top+closeBox.height/2,text.top+line/2), 'close control first-line alignment')
        check(closeBox.left >= rect('notice').left && closeBox.right <= rect('notice').right, 'close control outside banner')
        get('first').hidden = true
        check(near(rect('second').top - rect('notice').bottom,10), 'hidden child left extra gap')
        get('second').hidden = true
        check(getComputedStyle(launch).display === 'none', 'empty list returned an extra gap')
      }
    }
    notice.hidden = true
    check(getComputedStyle(parent).display === 'none', 'empty notices container visible')
    get('core-mismatch').hidden = false
    check(getComputedStyle(parent).display !== 'none' && getComputedStyle(launch).display === 'none', 'core mismatch recovery visibility')
    get('result').dataset.status = 'pass'
    get('result').textContent = 'Notice layout receipts: empty and hidden list, 10px gaps, LTR/RTL narrow layout, first-line close and core recovery'
  } catch (err) {
    get('result').dataset.status = 'failed'
    get('result').textContent = err.message
  }
  </script></html>`)
  const run = spawnSync(browser, ['--headless=new','--disable-gpu','--no-first-run','--no-default-browser-check','--disable-background-networking','--user-data-dir='+join(dir,'profile'),'--dump-dom',pathToFileURL(page).href], { encoding:'utf8', timeout:60000, maxBuffer:4*1024*1024, windowsHide:true })
  assert.equal(run.error, undefined, String(run.error))
  assert.equal(run.status, 0, run.stderr)
  const result = run.stdout.match(/<output id="result" data-status="(pass|failed|not-run)">([^<]*)<\/output>/)
  assert.ok(result, 'Browser result missing; no skip')
  console.log(mode, result[1], result[2])
  if (mode === 'stock') {
    assert.equal(result[1], 'failed')
    assert.equal(result[2], 'empty launch list is not hidden', 'Stock control must fail on the known defect')
  } else {
    assert.equal(result[1], 'pass', result[2])
  }
} finally {
  rmSync(dir,{recursive:true,force:true})
}
