// Opens Claude where the person uses it, with the words ready and nothing sent.
// Terminal: code.claude.com/docs/en/deep-links. App: support.claude.com/en/articles/14729294.
// A page cannot see which apps are installed. So it asks once, and if nothing opens, uses a browser tab.
const openClaude = (() => {
  const saved = {
    get() { try { return localStorage.getItem('claudePlace') } catch { return null } },
    set(place) { try { localStorage.setItem('claudePlace', place) } catch {} }
  }
  const PLACES = [
    ['terminal', 'Terminal', 'Claude Code in a terminal window'],
    ['app', 'Claude app', 'A new Code session in the desktop app'],
    ['web', 'Neither yet', 'Claude guides the setup in a new tab']
  ]
  let box, answer
  function choose(web) {
    if (!box) {
      box = document.createElement('dialog')
      box.className = 'places'
      box.setAttribute('aria-labelledby', 'placesTitle')
      box.innerHTML = '<div class="bar"><h2 id="placesTitle">Where do you use Claude?</h2><button class="close" aria-label="Close">×</button></div><div class="options"></div><p>You read the words first. Nothing is sent for you.</p>'
      for (const [place, name, about] of PLACES) {
        const button = document.createElement('button')
        button.dataset.place = place
        button.innerHTML = `<b>${name}</b><span>${about}</span>`
        button.onclick = () => { answer = place; box.close() }
        box.querySelector('.options').append(button)
      }
      box.querySelector('.close').onclick = () => box.close()
      box.onclick = event => { if (event.target === box) box.close() }
      document.body.append(box)
    }
    box.querySelector('[data-place=web]').hidden = !web
    answer = null
    box.showModal()
    return new Promise(done => { box.onclose = () => done(answer) })
  }
  function tab(words) {
    const page = window.open('https://claude.ai/new?q=' + encodeURIComponent(words), '_blank')
    if (page) page.opener = null
    return Boolean(page)
  }
  // Another app taking over makes this page lose focus. If that never happens, nothing opened.
  const launch = link => new Promise(done => {
    let left = false
    const leave = () => { left = true }
    addEventListener('blur', leave)
    document.addEventListener('visibilitychange', leave)
    location.href = link
    setTimeout(() => {
      removeEventListener('blur', leave)
      document.removeEventListener('visibilitychange', leave)
      done(left)
    }, 1800)
  })
  // words: {terminal, app, web}. Without web, there is no browser choice.
  // Resolves to {place, opened}, or null when the person closed the question.
  return async (words, again = false) => {
    let place = again ? null : saved.get()
    if (!PLACES.some(([name]) => name === place) || (place === 'web' && !words.web)) {
      place = await choose(Boolean(words.web))
      if (!place) return null
      saved.set(place)
    }
    if (place === 'web') return {place, opened: tab(words.web)}
    const link = place === 'app' ? 'claude://code/new?q=' : 'claude-cli://open?q='
    if (await launch(link + encodeURIComponent(words[place]))) return {place, opened: true}
    return words.web ? {place: 'web', opened: tab(words.web), missed: place} : {place, opened: false}
  }
})()
