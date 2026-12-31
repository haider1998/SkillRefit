// Two figures move: one window through three moments, and the real update history. The page reads the same without this file.
{
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x))
const smooth = x => x * x * (3 - 2 * x)
const still = matchMedia('(prefers-reduced-motion: reduce)')

// Call back once per frame while the element is near the screen, and only when the page moved.
function onScroll(element, draw) {
  let near = false, waiting = false
  const ask = () => {
    if (!near || waiting) return
    waiting = true
    requestAnimationFrame(() => { waiting = false; draw() })
  }
  new IntersectionObserver(([entry]) => { near = entry.isIntersecting; ask() }, {rootMargin: '20%'}).observe(element)
  addEventListener('scroll', ask, {passive: true})
  addEventListener('resize', ask)
  return ask
}

// Figure 1: one Claude Code window, three moments. Scrolling only picks the moment. The change itself
// runs on its own clock, so it is equally smooth for a slow finger and a fast wheel.
const passage = document.querySelector('#passage')
const steps = [...passage.querySelectorAll('.tale li')], planes = [...passage.querySelectorAll('.plane')]
let moment = -1
function follow() {
  const {top, height} = passage.getBoundingClientRect()
  const at = clamp(-top / (height - innerHeight)) * steps.length, next = Math.min(steps.length - 1, Math.floor(at))
  steps.forEach((step, i) => step.style.setProperty('--gone', clamp(at - i)))
  if (next === moment) return
  moment = next
  steps.forEach((step, i) => { step.classList.toggle('now', i === next); step.querySelector('button').ariaCurrent = i === next ? 'step' : null })
  planes.forEach((plane, i) => { plane.classList.toggle('now', i === next); plane.ariaHidden = i === next ? null : 'true' })
}
function pin() {
  const live = !still.matches && innerHeight > 560
  passage.classList.toggle('live', live)
  if (live) { moment = -1; follow() }
  else for (const plane of planes) plane.ariaHidden = null
}
if ('IntersectionObserver' in window) {
  steps.forEach((step, i) => {
    const title = step.querySelector('h3'), button = document.createElement('button')
    button.append(...title.childNodes)
    title.append(button)
    button.onclick = () => passage.classList.contains('live') && scrollTo({
      top: scrollY + passage.getBoundingClientRect().top + (passage.offsetHeight - innerHeight) * (i + .3) / steps.length, behavior: 'smooth'
    })
  })
  pin()
  onScroll(passage, () => passage.classList.contains('live') && follow())
  addEventListener('resize', pin)
  still.addEventListener('change', pin)

  // The header shows which part of the page this is.
  for (const link of document.querySelectorAll('header nav>a[href^="#"]:not(.btn,.brand,.carried)')) {
    new IntersectionObserver(([entry]) => { link.ariaCurrent = entry.isIntersecting ? 'true' : null }, {rootMargin: '-35% 0px -64% 0px'}).observe(document.querySelector(link.hash))
  }
}
// Figure 2: every published update as a column, in plain WebGL. Fetched only when the reader gets close.
const flight = document.querySelector('#flight')
const box = document.querySelector('#landscape')
const [counted, month] = flight.querySelectorAll('.count p:first-child :is(b, span)')
const canvas = box.querySelector('canvas')
const marks = box.querySelector('.marks')
const tip = box.querySelector('.tip')
const WIDE = 30, DEEP = 20, TALL = 7

const vertex = `
attribute vec3 corner, normal;
attribute vec3 place, size;
attribute vec4 tint;   // colour, and when it appears
uniform mat4 camera;
uniform float now;
uniform float chosen;
attribute float row;
varying vec3 colour;
void main() {
  vec3 s = size;
  bool line = size.y < .07;
  float grown = line ? clamp((now * ${WIDE.toFixed(1)} - place.x) / size.x, 0., 1.) : smoothstep(0., .1, now - tint.a);
  if (line) s.x *= grown; else s.y *= grown;
  float light = line || normal.y > .5 ? 1. : abs(normal.x) > .5 ? .5 : .74;
  colour = tint.rgb * light;
  if (chosen >= 0. && row >= 0. && abs(row - chosen) > .5) colour = mix(colour, vec3(.078, .235, .169), .72);
  vec3 from = place;
  if (grown <= 0.) from.y = -.2;   // Not published yet: under the ground.
  gl_Position = camera * vec4(from + corner * s - vec3(${(WIDE / 2).toFixed(1)}, 0., ${(DEEP / 2).toFixed(1)}), 1.);
}`
const fragment = `precision mediump float; varying vec3 colour; void main() { gl_FragColor = vec4(colour, 1.); }`

function multiply(a, b) {
  const out = new Float32Array(16)
  for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) for (let k = 0; k < 4; k++) out[c * 4 + r] += a[k * 4 + r] * b[c * 4 + k]
  return out
}

function leave() {
  box.hidden = true
  flight.classList.remove('live')
}
async function landscape() {
  const gl = canvas.getContext('webgl', {antialias: true, alpha: true, premultipliedAlpha: false})
  const instanced = gl?.getExtension('ANGLE_instanced_arrays')
  if (!instanced) throw new Error('No WebGL')
  const skills = await (await fetch(box.dataset.src)).json()

  const first = Date.parse('2025-10-01'), last = Date.parse('2027-01-01')
  const across = day => (Date.parse(day) - first) / (last - first) * WIDE
  const columns = [], numbers = []
  skills.forEach((skill, row) => {
    // The busiest skill stands at the back, so it hides no other.
    const z = row / (skills.length - 1) * DEEP
    let edge = -1
    for (const [day, lines] of skill.updates) {
      const x = Math.max(across(day), edge)
      edge = x + .17
      const tall = Math.log2(lines + 1) / Math.log2(700) * TALL
      columns.push({x, z, tall, row, day, lines, skill: skill.skill})
      numbers.push(x, 0, z - .42, .15, tall, .34, .8, .91, .84, x / WIDE * .86, row)
    }
    numbers.push(0, 0, z, WIDE, .06, .11, .773, .961, .435, 0, row)
  })
  // The ground, and a line for each quarter.
  numbers.push(-.6, -.32, -.9, WIDE + 1.2, .3, DEEP + 1.8, .078, .235, .169, -1, -1)

  const program = gl.createProgram()
  for (const [type, source] of [[gl.VERTEX_SHADER, vertex], [gl.FRAGMENT_SHADER, fragment]]) {
    const shader = gl.createShader(type)
    gl.shaderSource(shader, source)
    gl.compileShader(shader)
    gl.attachShader(program, shader)
  }
  gl.linkProgram(program)
  if (!gl.getProgramParameter(program, gl.LINK_STATUS)) throw new Error('No shader')
  gl.useProgram(program)

  // One cube, drawn once for every column and line.
  const cube = []
  for (const [axis, side] of [[0, 0], [0, 1], [1, 0], [1, 1], [2, 0], [2, 1]]) {
    for (const [u, v] of [[0, 0], [1, 0], [1, 1], [0, 0], [1, 1], [0, 1]]) {
      const point = [0, 0, 0], normal = [0, 0, 0]
      point[axis] = side
      point[(axis + 1) % 3] = u
      point[(axis + 2) % 3] = v
      normal[axis] = side * 2 - 1
      cube.push(...point, ...normal)
    }
  }
  const attribute = (name, count, stride, offset, step) => {
    const at = gl.getAttribLocation(program, name)
    gl.enableVertexAttribArray(at)
    gl.vertexAttribPointer(at, count, gl.FLOAT, false, stride * 4, offset * 4)
    instanced.vertexAttribDivisorANGLE(at, step)
  }
  const fill = data => {
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer())
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(data), gl.STATIC_DRAW)
  }
  fill(cube)
  attribute('corner', 3, 6, 0, 0)
  attribute('normal', 3, 6, 3, 0)
  fill(numbers)
  attribute('place', 3, 11, 0, 1)
  attribute('size', 3, 11, 3, 1)
  attribute('tint', 4, 11, 6, 1)
  attribute('row', 1, 11, 10, 1)
  gl.enable(gl.DEPTH_TEST)
  const uniform = name => gl.getUniformLocation(program, name)
  const [cameraAt, nowAt, chosenAt] = ['camera', 'now', 'chosen'].map(uniform)

  const labels = [['Oct 2025', '2025-10-01'], ['Jan 2026', '2026-01-01'], ['Apr', '2026-04-01'], ['Jul', '2026-07-01'], ['Oct', '2026-10-01'], ['Dec', '2026-12-29']].map(([text, day]) => {
    const span = document.createElement('span')
    span.textContent = text
    marks.append(span)
    return {span, x: across(day)}
  })

  let turn = 0, tilt = 0, chosen = -1, camera, wide = 0, high = 0
  const project = (x, y, z) => {
    const p = [x - WIDE / 2, y, z - DEEP / 2, 1]
    const [a, b, , w] = [0, 1, 2, 3].map(r => p.reduce((sum, v, c) => sum + camera[c * 4 + r] * v, 0))
    return w > 0 ? [(a / w + 1) / 2 * wide, (1 - b / w) / 2 * high] : [-999, -999]
  }
  // The year plays once, on its own clock, when the picture is properly in view. The page scrolls on freely.
  let begun = 0
  const LONG = 3200
  const progress = () => {
    if (still.matches) return 1
    if (!begun) return 0
    const part = clamp((performance.now() - begun) / LONG)
    if (part < 1) requestAnimationFrame(draw)
    return 1 - (1 - part) ** 2
  }
  function draw() {
    const scale = Math.min(devicePixelRatio || 1, 2)
    if (wide !== box.clientWidth || high !== box.clientHeight) {
      wide = box.clientWidth
      high = box.clientHeight
      canvas.width = wide * scale
      canvas.height = high * scale
      gl.viewport(0, 0, canvas.width, canvas.height)
    }
    const shown = progress()
    const ratio = wide / high
    const tall = ratio < 1.2
    // Three camera positions: down among the first updates, along the year, then all of it from above.
    const shots = [
      {yaw: -1.2, pitch: .13, far: 17, x: -10, y: 2.2, z: 5},
      {yaw: -.95, pitch: .3, far: tall ? 32 : 24, x: -2, y: 1.6, z: 2},
      {yaw: tall ? -.72 : -.36, pitch: .5, far: tall ? 42 / ratio + 9 : 27 + 18 / ratio, x: 0, y: tall ? 1 : .8, z: 0}
    ]
    const at = clamp(shown / .92) * 2, leg = Math.min(1, Math.floor(at)), part = smooth(at - leg)
    const shot = key => shots[leg][key] + (shots[leg + 1][key] - shots[leg][key]) * part
    const yaw = shot('yaw') + turn, pitch = clamp(shot('pitch') + tilt, .1, 1.3), far = shot('far')
    const lens = 1 / Math.tan(.36), near = .5, end = 160
    const [cy, sy, cp, sp] = [Math.cos(yaw), Math.sin(yaw), Math.cos(pitch), Math.sin(pitch)]
    const look = new Float32Array([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, -shot('x'), -shot('y'), -shot('z'), 1])
    const view = multiply(new Float32Array([cy, sp * sy, -cp * sy, 0, 0, cp, sp, 0, sy, -sp * cy, cp * cy, 0, 0, 0, -far, 1]), look)
    const eye = new Float32Array([lens / ratio, 0, 0, 0, 0, lens, 0, 0, 0, 0, (end + near) / (near - end), -1, 0, 0, 2 * end * near / (near - end), 0])
    camera = multiply(eye, view)
    // The count is the number of columns standing, and the date is the newest of them.
    const passed = shown * WIDE / .86, standing = columns.filter(column => column.x <= passed)
    counted.textContent = standing.length
    const newest = standing.reduce((day, column) => day > column.day ? day : column.day, '2025-10-01')
    month.textContent = new Date(newest).toLocaleDateString('en', {month: 'long', year: 'numeric', timeZone: 'UTC'})
    gl.clearColor(.051, .165, .118, 1)
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT)
    gl.uniformMatrix4fv(cameraAt, false, camera)
    gl.uniform1f(nowAt, shown)
    gl.uniform1f(chosenAt, chosen)
    instanced.drawArraysInstancedANGLE(gl.TRIANGLES, 0, 36, numbers.length / 11)
    let reached = -Infinity
    for (const {span, x} of labels) {
      const [left, top] = project(x, 0, DEEP + 1.1)
      span.style.transform = `translate(${left}px, ${top + 6}px) translateX(-50%)`
      const half = span.offsetWidth / 2
      const fits = left - half > 8 && left + half < wide - 8 && left - half > reached + 12 && top < high - 24
      span.style.visibility = fits ? 'visible' : 'hidden'
      if (fits) reached = left + half
    }
  }
  flight.classList.toggle('live', !still.matches)
  const ask = onScroll(flight, draw)
  draw()
  new IntersectionObserver(([entry], watcher) => {
    if (!entry.isIntersecting) return
    watcher.disconnect()
    begun = performance.now()
    draw()
  }, {threshold: .3}).observe(box)
  still.addEventListener('change', () => { flight.classList.toggle('live', !still.matches); ask() })

  function choose(event) {
    const {left, top} = canvas.getBoundingClientRect()
    const x = event.clientX - left, y = event.clientY - top
    let best = null, least = 26
    for (const column of columns) {
      const [ax, ay] = project(column.x + .07, column.tall, column.z)
      const [, by] = project(column.x + .07, 0, column.z)
      const distance = Math.hypot(x - ax, y - clamp(y, ay, by)) + Math.abs(y - ay) * .05
      if (distance < least) { least = distance; best = {...column, ax, ay} }
    }
    tip.hidden = !best
    if (best) {
      const day = new Date(best.day).toLocaleDateString('en', {month: 'long', day: 'numeric', year: 'numeric', timeZone: 'UTC'})
      const name = document.createElement('b')
      name.textContent = best.skill
      tip.replaceChildren(name, `${day}, ${best.lines} ${best.lines === 1 ? 'line' : 'lines'} changed`)
      const half = tip.offsetWidth / 2
      tip.style.transform = `translate(${clamp(best.ax, half + 8, wide - half - 8)}px, ${Math.max(best.ay - 14, 60)}px) translate(-50%, -100%)`
    }
    const next = best ? best.row : -1
    if (next !== chosen) { chosen = next; draw() }
  }
  let from = null
  box.addEventListener('pointerdown', event => {
    from = {x: event.clientX, y: event.clientY, turn, tilt}
    if (event.pointerType === 'mouse') box.setPointerCapture(event.pointerId)
  })
  box.addEventListener('pointermove', event => {
    if (!from) return choose(event)
    turn = clamp(from.turn + (event.clientX - from.x) * .005, -1, 1.3)
    if (event.pointerType === 'mouse') tilt = clamp(from.tilt + (event.clientY - from.y) * .003, -.34, .8)
    tip.hidden = true
    ask()
  })
  const release = event => {
    if (from && Math.hypot(event.clientX - from.x, event.clientY - from.y) < 6) choose(event)
    from = null
  }
  box.addEventListener('pointerup', release)
  box.addEventListener('pointercancel', () => { from = null })
  box.addEventListener('pointerleave', event => {
    if (event.pointerType !== 'mouse') return
    from = null
    tip.hidden = true
    chosen = -1
    ask()
  })
  canvas.addEventListener('webglcontextlost', leave)
}
flight.classList.toggle('live', !still.matches)
if ('IntersectionObserver' in window) {
  new IntersectionObserver(([entry], watcher) => {
    if (!entry.isIntersecting) return
    watcher.disconnect()
    // The ledger and the table below say the same, so a browser without WebGL loses only the picture.
    // Built well ahead, in a pause, so scrolling never waits for it.
    const build = () => landscape().catch(leave)
    'requestIdleCallback' in window ? requestIdleCallback(build, {timeout: 700}) : setTimeout(build)
  }, {rootMargin: '1600px'}).observe(box)
} else leave()
}
