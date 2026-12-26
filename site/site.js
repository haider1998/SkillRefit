const menu = document.querySelector('.menu')
const nav = document.querySelector('nav')
function toggleNav(open) {
  nav.classList.toggle('open', open)
  menu.setAttribute('aria-expanded', String(open))
}
menu.onclick = () => toggleNav(!nav.classList.contains('open'))
nav.onclick = () => toggleNav(false)
document.addEventListener('keydown', event => {
  if (event.key === 'Escape' && nav.classList.contains('open')) {
    toggleNav(false)
    menu.focus()
  }
})

for (const copy of document.querySelectorAll('#clipboard, .copy-command')) {
  let reset
  copy.onclick = async () => {
    const code = copy.closest('.bar').nextElementSibling.querySelector('code')
    const label = copy.querySelector('span') || copy
    try {
      await navigator.clipboard.writeText(code.textContent)
      label.textContent = 'Copied!'
    } catch {
      const range = document.createRange()
      range.selectNodeContents(code)
      window.getSelection().removeAllRanges()
      window.getSelection().addRange(range)
      label.textContent = 'Selected for copying'
    }
    clearTimeout(reset)
    reset = setTimeout(() => { label.textContent = 'Copy' }, 2500)
  }
}

// A fixed seed keeps the circuit illustration stable across loads.
let seed = 43
function random() {
  seed = seed * 16807 % 2147483647
  return seed / 2147483647
}
const dust = document.querySelector('#dust')
for (let i = 0; i < 210; i++) {
  const dot = document.createElementNS('http://www.w3.org/2000/svg', 'circle')
  dot.setAttribute('cx', random() * 820 - 410)
  dot.setAttribute('cy', random() * 520 - 260)
  dot.setAttribute('r', random() * 1.45 + .3)
  dot.setAttribute('opacity', random() * .8 + .2)
  dust.append(dot)
}

// Plain links work without JavaScript. Enhance them with a switchable comparison.
const demo = document.querySelector('#demo')
const links = [...document.querySelectorAll('.scenarios a')]
const cases = [...document.querySelectorAll('.case')]
const play = document.querySelector('#play')
let current = 0
let timer

function pause() {
  clearInterval(timer)
  timer = null
  play.textContent = '▶ Play all'
}
function showCase(index) {
  current = index
  links.forEach((link, i) => {
    link.setAttribute('aria-current', String(i === index))
    cases[i].hidden = i !== index
    cases[i].querySelector('details').open = false
  })
}
function readLocation() {
  pause()
  const index = links.findIndex(link => link.hash === location.hash)
  if (index >= 0) {
    showCase(index)
    demo.scrollIntoView({behavior: 'instant'})
  } else if (location.hash === '#demo') showCase(0)
}
function choose(index) {
  pause()
  showCase(index)
  history.replaceState(null, '', links[index].hash)
}
links.forEach((link, i) => {
  link.onclick = event => {
    if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return
    event.preventDefault()
    choose(i)
  }
})
cases.forEach(card => card.querySelector('summary').addEventListener('click', pause))
document.querySelector('#next').onclick = () => choose((current + 1) % cases.length)
play.onclick = () => {
  if (timer) return pause()
  choose(0)
  play.textContent = 'Ⅱ Pause'
  timer = setInterval(() => {
    showCase(current + 1)
    history.replaceState(null, '', links[current].hash)
    if (current === cases.length - 1) pause()
  }, 7500)
}
document.addEventListener('visibilitychange', () => { if (document.hidden) pause() })
window.addEventListener('hashchange', readLocation)
showCase(0)
readLocation()

const factors = document.querySelectorAll('.factors button')
const examples = document.querySelectorAll('.example')
const nodes = document.querySelectorAll('.node')
document.querySelectorAll('[data-key]').forEach(control => {
  control.onclick = event => {
    const key = Number(control.dataset.key)
    if (control.matches('.pin')) {
      if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return
      event.preventDefault()
      choose(key)
      demo.scrollIntoView()
      links[key].focus({preventScroll: true})
    }
    factors.forEach((button, index) => {
      button.setAttribute('aria-pressed', String(index === key))
      examples[index].hidden = index !== key
      nodes[index].classList.toggle('active', index === key)
    })
  }
})

const motion = matchMedia('(prefers-reduced-motion: reduce)')
const hero = document.querySelector('.hero')
const layers = document.querySelector('.layers')
hero.addEventListener('pointermove', event => {
  if (motion.matches || event.pointerType !== 'mouse') return
  const box = hero.getBoundingClientRect()
  const x = (event.clientX - box.left) / box.width - .5
  const y = (event.clientY - box.top) / box.height - .5
  layers.style.transform = 'perspective(900px) rotateX(' + (-9*y) + 'deg) rotateY(' + (12*x) + 'deg)'
})
hero.onpointerleave = () => { layers.style.transform = '' }
