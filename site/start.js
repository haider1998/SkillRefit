// The page does what the plugin does: it keeps one rule you say and brings it along. Nothing leaves the browser.
{
const $ = (q, from = document) => from.querySelector(q)
const store = {
  get(name) { try { return JSON.parse(localStorage.getItem(name)) } catch { return null } },
  set(name, value) { try { value ? localStorage.setItem(name, JSON.stringify(value)) : localStorage.removeItem(name) } catch {} }
}
const calmly = matchMedia('(prefers-reduced-motion: reduce)').matches
const form = $('#keep'), input = $('#say'), said = $('#said'), held = $('#held'), carried = $('.carried')
const slots = document.querySelectorAll('[data-rule]')
const FIRST = 'start in Figma'
let rule = FIRST

function show(text) {
  rule = text
  for (const slot of slots) {
    slot.textContent = `From now on, ${text}.`
    const mark = slot.previousElementSibling
    if (mark?.tagName === 'IMG') mark.hidden = !/figma/i.test(text)
  }
  $('[data-short]').textContent = text
  $('#aside').textContent = text === FIRST ? 'Say “skip Figma” and it steps aside' : 'What you ask for now still comes first'
  dispatchEvent(new CustomEvent('rule', {detail: `From now on, ${text}.`}))   // The figures engrave it.
}
function keep(text, note) {
  show(text)
  form.classList.add('kept')
  held.hidden = false
  carried.hidden = false
  said.textContent = note
}
form.onsubmit = event => {
  event.preventDefault()
  const text = tidyRule(input.value || input.placeholder)
  if (!text) return input.focus()
  const verdict = judgeRule(text)
  if (verdict === 'now') said.textContent = 'That sounds like it is only for now. SkillRefit would follow it once and let it go. Try something you always want.'
  else if (verdict === 'here') said.textContent = 'SkillRefit would keep this in one project. Leave out “this project” to see it travel.'
  else {
    store.set('myRule', {text, on: Date.now()})
    keep(text, 'Kept, in this browser only. Scroll on, it comes along.')
    if (form.contains(document.activeElement)) $('#change').focus({preventScroll: true})
  }
}
for (const chip of form.querySelectorAll('.chips button')) chip.onclick = () => {
  input.value = chip.textContent
  form.requestSubmit()
}
// Not "open": a page-level function with that name replaces window.open.
function edit() {
  form.classList.remove('kept')
  held.hidden = true
  carried.hidden = true
}
$('#change').onclick = () => {
  edit()
  input.value = rule
  said.textContent = 'Change it and keep it again.'
  input.focus()
  input.select()
}
$('#forget').onclick = () => {
  store.set('myRule')
  edit()
  input.value = ''
  show(FIRST)
  said.textContent = 'Forgotten.'
  input.focus()
}
const before = store.get('myRule')
if (typeof before?.text === 'string' && tidyRule(before.text) && judgeRule(before.text) === 'kept') {
  const day = new Date(before.on).toLocaleDateString('en', {weekday: 'long', month: 'long', day: 'numeric'})
  keep(tidyRule(before.text), `You said this on ${day}. You did not have to say it again.`)
} else if (!calmly) {
  // Show what people tend to repeat, until the visitor starts typing.
  const ideas = [...form.querySelectorAll('.chips button')].map(chip => chip.textContent)
  let at = 0
  const turn = setInterval(() => {
    if (input.value || form.classList.contains('kept')) return clearInterval(turn)
    if (document.activeElement !== input) input.placeholder = ideas[at = (at + 1) % ideas.length]
  }, 2800)
}
// The rule moves into the header when its card leaves the screen.
new IntersectionObserver(([entry]) => {
  carried.classList.toggle('shown', !entry.isIntersecting && entry.boundingClientRect.top < 100)
}).observe(form)

// A first run in three steps. Each button opens Claude Code with the words ready, and the person presses Enter.
const run = $('#run'), help = $('#runHelp')
const asks = {
  install: () => run.dataset.install,
  shell: () => run.querySelector('pre').textContent,
  tell: () => `From now on, ${rule}.`,
  repo: () => $('#repo').textContent,
  ask: () => 'What do you already know about how I like to work?'
}
const names = ['install', 'tell', 'ask']
let done = store.get('firstRun') || {}
function progress() {
  const count = names.filter(name => done[name]).length
  $('#runDone').textContent = count === 3 ? 'All 3 steps opened. How did it go?' : `${count} of 3 steps opened`
  $('.meter i').style.transform = `scaleX(${count / 3})`
  for (const name of names) $(`[data-step=${name}]`).classList.toggle('done', Boolean(done[name]))
  const next = names.find(name => !done[name])
  for (const name of names) $(`[data-step=${name}]`).classList.toggle('next', name === next)
  $('#again').hidden = !count
}
function finish(name) {
  done[name] ||= Date.now()
  store.set('firstRun', done)
  progress()
}
const command = asks.shell().trim()
// The terminal understands the slash command. In the app, Claude runs the command itself. Without either, Claude explains.
const words = name => name === 'install' ? {
  terminal: asks.install(),
  app: `Install the SkillRefit plugin for Claude Code. Run this command, then tell me if it worked: ${command}`,
  web: `Help me set up SkillRefit, a free plugin that makes Claude Code skills learn from my corrections: https://github.com/haider1998/SkillRefit\n\nFirst ask which computer I use and whether Claude Code is installed. Then guide me one step at a time. It needs Claude Code 2.1.292 or newer and Python 3.9 or newer. The install command is:\n${command}`
} : {terminal: asks[name](), app: asks[name]()}
const PLACE = {terminal: 'your terminal', app: 'the Claude app'}
function tell(text, name, link) {
  help.replaceChildren(text + ' ')
  if (link) {
    const open = document.createElement('a')
    open.href = 'https://claude.ai/new?q=' + encodeURIComponent(link)
    open.target = '_blank'
    open.rel = 'noopener'
    open.textContent = 'Open Claude in a tab'
    help.append(open, ' ')
  }
  if (matchMedia('(hover: none) and (pointer: coarse)').matches) return
  const other = document.createElement('button')
  other.className = 'link'
  other.textContent = 'Choose another way'
  other.onclick = () => launch(name, true)
  help.append(other)
}
async function launch(name, again = false, away = false) {
  const all = words(name), result = await openClaude(all, again)
  if (!result) return
  if (away) $('#start').scrollIntoView()   // The next steps, for when the person comes back.
  const {place, opened, missed} = result
  if (opened) finish(name)
  if (place === 'web') {
    const why = missed ? `Nothing opened in ${PLACE[missed]}. ` : ''
    opened ? tell(why + 'Claude is in a new tab, ready to guide you. Read the text, then send it.', name)
      : tell(why + 'Your browser blocked the new tab.', name, all.web)
  } else if (opened) tell(`Look in ${PLACE[place]}. Read the text, then press Enter. Nothing there?`, name)
  else {
    let copied = true
    try { await navigator.clipboard.writeText(all[place]) } catch { copied = false }
    tell(`Nothing opened in ${PLACE[place]}. ${copied ? 'The text is copied, so you can paste it into Claude Code.' : 'Use Copy, then paste it into Claude Code.'}`, name)
  }
}
async function copy(name, button) {
  const label = button.textContent
  try {
    await navigator.clipboard.writeText(asks[name]())
    button.textContent = 'Copied'
    if (name !== 'repo') finish(name === 'shell' ? 'install' : name)
  } catch { help.textContent = asks[name]() }
  setTimeout(() => { button.textContent = label }, 2200)
}
for (const button of document.querySelectorAll('[data-open]')) button.onclick = () => {
  launch(button.dataset.open, false, !run.contains(button))
}
for (const button of document.querySelectorAll('[data-copy]')) button.onclick = () => copy(button.dataset.copy, button)
$('#again').onclick = () => { done = {}; store.set('firstRun'); help.textContent = ''; progress() }
progress()

// From a phone: the link opens Claude's plugin page by itself, so nothing can block it. The name is copied on the way.
$('[data-add]').onclick = () => {
  // The new tab takes the focus at once, which cancels the modern clipboard. Selecting and copying is immediate.
  getSelection().selectAllChildren($('#repo'))
  if (!document.execCommand('copy')) navigator.clipboard?.writeText(asks.repo()).catch(() => {})
  getSelection().removeAllRanges()
  finish('install')
  help.textContent = 'Added it? Start Claude Code on your computer, in the same account. SkillRefit is there.'
}
$('#send').onclick = async ({target: button}) => {
  const url = 'https://haider1998.github.io/SkillRefit/#start'
  try {
    if (navigator.share) await navigator.share({title: 'Set up SkillRefit on my computer', url})
    else {
      await navigator.clipboard.writeText(url)
      button.textContent = 'Link copied'
    }
  } catch (error) { if (error.name !== 'AbortError') button.textContent = 'haider1998.github.io/SkillRefit' }
}

// A report with everything this page knows already filled in. The rule itself is never included.
for (const button of document.querySelectorAll('[data-result]')) {
  const system = /Win/.test(navigator.platform) ? 'Windows' : /Mac/.test(navigator.platform) ? 'macOS' : 'Linux'
  const facts = $('script[type="application/ld+json"]').textContent
  const version = facts.match(/"softwareVersion": "([^"]+)"/)?.[1] || ''
  button.onclick = () => {
    const yes = button.dataset.result === 'yes'
    const minutes = done.install ? Math.max(1, Math.round((Date.now() - done.install) / 60000)) : 0
    const body = [
      `- SkillRefit version: ${version}`,
      `- Operating system: ${system}`,
      '- Claude Code version (`claude --version`): ',
      '- Setup method: plugin, from the website',
      `- Rule reused in a new chat without repeating it: ${yes ? 'yes' : 'no'}`,
      yes && minutes && minutes < 240 ? `- Minutes from install to that chat, roughly: ${minutes}` : '',
      '', yes ? '**What was unclear, or could be easier?**' : '**What happened instead?**', '', '',
      'This issue is public. Please leave out real prompts, code, project names, paths and secrets.'
    ].filter((line, i) => line || i > 5).join('\n')
    const link = new URLSearchParams({title: `First session: ${yes ? 'it remembered' : 'it did not remember'}`, body})
    window.open('https://github.com/haider1998/SkillRefit/issues/new?' + link, '_blank', 'noopener')
  }
}
}
