// The prompts and examples stay readable even without clipboard access or JS.
for (const prompt of document.querySelectorAll('article blockquote')) {
  const button = document.createElement('button')
  button.type = 'button'
  button.textContent = 'Copy prompt'
  button.setAttribute('aria-live', 'polite')
  let reset
  button.addEventListener('click', async () => {
    try {
      await navigator.clipboard.writeText(prompt.textContent)
      button.textContent = 'Copied'
    } catch {
      const range = document.createRange()
      range.selectNodeContents(prompt)
      window.getSelection().removeAllRanges()
      window.getSelection().addRange(range)
      button.textContent = 'Text selected'
    }
    clearTimeout(reset)
    reset = setTimeout(() => { button.textContent = 'Copy prompt' }, 2200)
  })
  prompt.previousElementSibling.append(button)
  // Opens Claude Code with the prompt in the box. The person reads it and sends it.
  if (!matchMedia('(hover: none) and (pointer: coarse)').matches) {
    const open = document.createElement('button'), text = prompt.textContent.trim()
    open.type = 'button'
    open.className = 'open-claude'
    open.textContent = 'Open in Claude Code ↗'
    open.onclick = async () => {
      const result = await openClaude({terminal: text, app: text})
      if (!result || result.opened) return
      // Nothing opened: hand over the words, and ask again next time.
      try { localStorage.removeItem('claudePlace') } catch {}
      button.click()
    }
    prompt.previousElementSibling.append(open)
  }
}
