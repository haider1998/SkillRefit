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
  dispatchEvent(new Event('resize'))   // The figure measures its rule again.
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
    $('#change').focus({preventScroll: true})
  }
}
for (const chip of form.querySelectorAll('.chips button')) chip.onclick = () => {
  input.value = chip.textContent
  form.requestSubmit()
}
function open() {
  form.classList.remove('kept')
  held.hidden = true
  carried.hidden = true
}
$('#change').onclick = () => {
  open()
  input.value = rule
  said.textContent = 'Change it and keep it again.'
  input.focus()
  input.select()
}
$('#forget').onclick = () => {
  store.set('myRule')
  open()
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
function launch(name) {
  // Documented at code.claude.com/docs/en/deep-links. The words wait in the box until Enter is pressed.
  location.href = 'claude-cli://open?q=' + encodeURIComponent(asks[name]())
  finish(name)
  help.textContent = 'Claude Code opens in your terminal. Read the text, then press Enter. If nothing opened, use Copy and paste it into Claude.'
}
async function copy(name, button) {
  const label = button.textContent
  try {
    await navigator.clipboard.writeText(asks[name]())
    button.textContent = 'Copied'
    finish(name === 'shell' ? 'install' : name)
  } catch { help.textContent = asks[name]() }
  setTimeout(() => { button.textContent = label }, 2200)
}
for (const button of document.querySelectorAll('[data-open]')) button.onclick = () => {
  if (!run.contains(button)) $('#start').scrollIntoView()
  launch(button.dataset.open)
}
for (const button of document.querySelectorAll('[data-copy]')) button.onclick = () => copy(button.dataset.copy, button)
$('#again').onclick = () => { done = {}; store.set('firstRun'); help.textContent = ''; progress() }
progress()

for (const button of document.querySelectorAll('.send')) button.onclick = async () => {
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
