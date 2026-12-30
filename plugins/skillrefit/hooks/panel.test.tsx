// Run with: claude plugin test plugins/skillrefit
import { expect, test } from 'claude-code/testing'

const PANE = {
  plugin: 'skillrefit', component: 'Pane', requestId: 'lessons',
  props: {
    title: 'Lessons', isFocused: false, bodyColumns: 60, placement: 'dock',
    scroll: { offset: 0, bodyRows: 40 }, view: {},
  },
} as const
const lesson = (id: string, text: string, more = {}) => ({
  id, text, status: 'active', kind: 'rule', here: false, source: 'user', tool: '', skills: [], always: false,
  covered: false, uses: 0, helped: 0, harmed: 0, week: 0, projects: 0, last: null, ...more,
})
const LESSONS = [
  lesson('a', 'Start website designs in Figma.', { uses: 4, week: 3, projects: 2, last: 1, helped: 1 }),
  lesson('b', 'Put totals before details.', { uses: 9, skills: ['report'], last: 0 }),
  lesson('c', 'Use the company proxy.', { status: 'pending', source: 'agent', tool: 'curl' }),
]

// Stands for scripts/panel.py. tests/test_panel.py covers the real one.
function store(on: any, answers: Record<string, object> = {}, isBroken = false) {
  const asked: any[] = []
  on('command.register', () => ({ value: { command: 'lessons' } }))
  on('session.start', (_: unknown, e: any) => ({ cwd: e.cwd }))
  on('ui.open', () => ({ value: { isPlaced: true } }))
  on('process.run', (_: unknown, e: any) => {
    if (isBroken) throw new Error('python3 not found')
    const request = JSON.parse(e.stdin ?? e.init?.stdin ?? '{}')
    asked.push(request)
    const stdout = JSON.stringify({
      on: true, judge: true, project: 'shop', elsewhere: 2, since: 1, lessons: LESSONS, ...answers[request.do],
    })
    return { value: { exitCode: 0, stdout, stderr: '', isStdoutTruncated: false, isStderrTruncated: false } }
  })
  return asked
}
const open = ($: any) => $.command.run({ command: 'lessons', args: '' })

test('every surface shows the lessons in use, most reused first, and how often', async ($, on) => {
  store(on)
  await open($)
  for (const surface of ['terminal', 'desktop', 'vscode'] as const) {
    const ui = await $.ui.mount({ ...PANE, surface })
    const texts = (await ui.findAll({ type: 'Text' })).map(t => t.text)
    expect(texts.indexOf('Put totals before details.')).toBeLessThan(texts.indexOf('Start website designs in Figma.'))
    expect(texts).toContain('Reused 4 times · 3 this week · last yesterday · 2 projects')
    expect(texts).toContain('You said this · all projects · when it fits the task · helped once')
    expect(texts).toContain('Your lessons were reused 13 times, 3 this week.')
    expect(texts).toContain('You said this · all projects · with report')
    expect(texts).not.toContain('Use the company proxy.')
    await ui.unmount()
  }
})

test('search narrows the list', async ($, on) => {
  store(on)
  await open($)
  const ui = await $.ui.mount({ ...PANE, surface: 'desktop' })
  await ui.input({ key: 'search-0', text: 'figma', kind: 'change' })
  expect(await ui.find({ type: 'Text', text: /Figma/ })).toBeDefined()
  expect(await ui.find({ type: 'Text', text: /Put totals/ })).toBeUndefined()
  await ui.unmount()
})

test('add, approve, edit and undo send what the person chose', async ($, on) => {
  const asked = store(on, {
    add: { message: 'Saved.', ok: true }, edit: { message: 'Saved.', ok: true }, approve: { message: 'ok', ok: true },
    forget: { message: 'Forgotten.', ok: true, undo: { lessons: [1] } }, restore: { message: 'Restored.', ok: true },
  })
  await open($)
  const ui = await $.ui.mount({ ...PANE, surface: 'desktop' })
  await ui.input({ key: 'add-0', text: 'Use British English.', kind: 'submit' })
  expect(asked.at(-1)).toEqual({ do: 'add', text: 'Use British English.' })
  await ui.press({ key: 'tab-pending' })
  await ui.press({ key: 'use-c' })
  expect(asked.at(-1)).toEqual({ do: 'approve', id: 'c' })
  await ui.press({ key: 'tab-active' })
  await ui.press({ key: 'edit-a' })
  await ui.input({ key: 'text-a', text: 'Start in Figma first.', kind: 'change' })
  await ui.select({ key: 'where-a', value: 'here' })
  await ui.press({ key: 'save-a' })
  expect(asked.at(-1)).toEqual({ do: 'edit', id: 'a', text: 'Start in Figma first.', here: true })
  await ui.press({ key: 'forget-b' })
  await ui.press({ key: 'undo' })
  expect(asked.at(-1)).toEqual({ do: 'restore', undo: { lessons: [1] } })
  await ui.unmount()
})

test('a refused edit keeps what was typed open', async ($, on) => {
  store(on, { edit: { message: 'Not saved.', ok: false } })
  await open($)
  const ui = await $.ui.mount({ ...PANE, surface: 'desktop' })
  await ui.press({ key: 'edit-a' })
  await ui.press({ key: 'save-a' })
  expect(await ui.find({ key: 'text-a' })).toBeDefined()
  expect(await ui.find({ type: 'Text', text: 'Not saved.' })).toBeDefined()
  await ui.unmount()
})

test('a missing Python is said, not hidden', async ($, on) => {
  store(on, {}, true)
  await open($)
  const ui = await $.ui.mount({ ...PANE, surface: 'desktop' })
  expect(await ui.find({ type: 'Text', text: /could not be read/ })).toBeDefined()
  await ui.unmount()
})
