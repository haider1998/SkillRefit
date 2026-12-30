// The lessons panel: see, search, add, edit, approve and forget lessons beside the chat. Opened with /lessons.
// It only draws. scripts/panel.py reads and changes the store, with the checks every other way of saving uses.
// Props newer than Claude Code 2.1.292 (a Text's `size` or `weight`, say) blank the whole panel there. Avoid them.
import type { EngineInterface, Register } from 'claude-code'

type Lesson = {
  id: string; text: string; status: string; kind: string; here: boolean; source: string; tool: string
  skills: string[]; always: boolean; covered: boolean; uses: number; helped: number; harmed: number
  week: number; projects: number; last: number | null
}
type Data = {
  on: boolean; judge: boolean; project: string; elsewhere: number; since: number | null; lessons: Lesson[]
}
type Answer = Data & { message?: string; ok?: boolean; undo?: unknown }
type Tab = 'active' | 'pending' | 'off'

const PANE = 'lessons'
const PAGE = 20
const PYTHON = [['python3'], ['py', '-3']] // Windows may only have the second.

const times = (n: number) => (n === 1 ? 'once' : `${n} times`)
const day = (ago: number) => (ago <= 0 ? 'today' : ago === 1 ? 'yesterday' : `${ago} days ago`)
const tabOf = (lesson: Lesson): Tab =>
  lesson.status === 'active' ? 'active' : lesson.status === 'pending' ? 'pending' : 'off'

export function reuse(l: Lesson): string {
  if (!l.uses) return 'Not reused yet'
  return [
    `Reused ${times(l.uses)}`,
    l.week ? `${l.week} this week` : '',
    l.last === null ? '' : `last ${day(l.last)}`,
    l.projects > 1 ? `${l.projects} projects` : '',
  ].filter(Boolean).join(' · ')
}

export function origin(l: Lesson, project: string): string {
  const from = l.source === 'user' ? 'You said this' : l.source === 'team' ? 'Shared with you' : 'Claude worked this out'
  const when = l.always ? 'every session'
    : l.skills.length ? `with ${l.skills.join(', ')}`
    : l.tool ? `with ${l.tool}` : 'when it fits the task'
  return [from, l.here ? `only in ${project}` : 'all projects', when,
    l.covered ? 'the skill already says this' : '',
    l.helped ? `helped ${times(l.helped)}` : '', l.harmed ? `misled ${times(l.harmed)}` : ''].filter(Boolean).join(' · ')
}

// What this session's panel shows. A plugin update clears it and the next /lessons reads it again.
let data: Data | undefined
let note: { text: string; ok: boolean; undo?: unknown } | undefined
let tab: Tab = 'active'
let sort = 'reused'
let query = ''
let limit = PAGE
let editing: { id: string; draft: string; here: boolean } | undefined
let added = 0 // Part of the field's key, so a saved lesson leaves an empty field.
let draft = ''
let isOpen = false

async function ask($: EngineInterface, request: Record<string, unknown> = {}): Promise<boolean> {
  let problem = ''
  for (const python of PYTHON) {
    try {
      const run = await $.process.run([...python, '-I', '-S', `${$.plugin.root}/scripts/panel.py`],
        { stdin: JSON.stringify(request), timeoutMs: 10000 })
      if (run.exitCode === 0) {
        const answer = JSON.parse(run.stdout) as Answer
        data = answer
        if (answer.message) note = { text: answer.message, ok: !!answer.ok, undo: answer.undo }
        $.ui.invalidate('ui.render')
        return answer.ok !== false
      }
      problem = run.stderr.trim() || problem
    } catch (error) {
      problem = problem || String(error)
    }
  }
  note = { text: `The lessons could not be read. ${problem.slice(0, 200)}`, ok: false }
  $.ui.invalidate('ui.render')
  return false
}

export const register: Register = on => {
  on('session.start', async ($, e, next) => {
    await $.command.register({ name: 'lessons', description: 'See, add, edit and forget what SkillRefit learned' })
    return next(e)
  })

  on('command.run', { command: 'lessons' }, async $ => {
    note = undefined
    editing = undefined
    await ask($)
    const { isPlaced } = await $.ui.open({ id: PANE, title: 'Lessons', focus: true, rows: 24 })
    isOpen = isPlaced
    return {
      text: isPlaced ? 'Your lessons are open in the panel.'
        : 'There is no room for the panel here. Widen the window, or type /skillrefit:manage.',
    }
  })

  on('ui.close', ($, e, next) => {
    if (e.id === PANE) isOpen = false
    return next(e)
  })

  // A turn can teach something or use a lesson.
  on('turn.complete', ($, e, next) => {
    if (isOpen && !editing) void ask($)
    return next(e)
  })

  on('ui.render', { component: 'Pane', requestId: PANE }, ($, e) => {
    const { Box, Button, Input, Select, Text } = $.ui.resolve(e)
    const redraw = () => $.ui.invalidate('ui.render')
    const message = note && (
      <Box gap={1} flexWrap="wrap">
        <Text color={note.ok ? 'success' : 'error'}>{note.text}</Text>
        {note.undo ? (
          <Button key="undo" label="Undo" onPress={() => ask($, { do: 'restore', undo: note?.undo })} />
        ) : null}
      </Box>
    )
    if (!data) {
      return (
        <Box flexDirection="column" gap={1}>
          {message || <Text dimColor>Reading your lessons…</Text>}
          <Button key="refresh" label="Refresh" onPress={() => ask($)} />
        </Box>
      )
    }

    const { lessons, project } = data
    const isTerminal = e.surface === 'terminal'
    const count = (name: Tab) => lessons.filter(l => tabOf(l) === name).length
    const total = lessons.reduce((sum, l) => sum + l.uses, 0)
    const week = lessons.reduce((sum, l) => sum + l.week, 0)
    const most = Math.max(1, ...lessons.map(l => l.uses))
    const wanted = query.toLowerCase().split(/\s+/).filter(Boolean)
    const found = lessons.filter(l => tabOf(l) === tab
      && wanted.every(word => `${l.text} ${l.skills.join(' ')} ${l.tool}`.toLowerCase().includes(word)))
    if (sort === 'reused') found.sort((a, b) => b.uses - a.uses)
    if (sort === 'least') found.sort((a, b) => a.uses - b.uses)

    const pick = (name: Tab, label: string) => (
      <Button key={`tab-${name}`} label={`${tab === name ? '● ' : ''}${label} ${count(name)}`}
        onPress={() => { tab = name; limit = PAGE; editing = undefined; redraw() }} />
    )
    const save = async (id: string) => {
      if (editing && (await ask($, { do: 'edit', id, text: editing.draft, here: editing.here }))) {
        editing = undefined
        redraw()
      }
    }
    const add = async (text: string) => {
      if (await ask($, { do: 'add', text })) {
        added += 1
        draft = ''
        tab = 'active'
        sort = 'newest'
        query = ''
        redraw()
      }
    }

    return (
      <Box flexDirection="column" gap={1}>
        <Box flexDirection="column">
          <Text bold color={data.on ? 'success' : 'warning'}>
            {data.on ? 'Learning is on' : 'Learning is off in this project'}
          </Text>
          <Text>
            {total ? `Your lessons were reused ${times(total)}${week ? `, ${week} this week` : ''}.`
              : 'No lesson has been reused yet.'}
          </Text>
        </Box>
        <Box gap={1}>
          <Box flexGrow={1}>
            <Input key={`add-${added}`} placeholder="Add a lesson: From now on, …" submitLabel="add"
              onInput={text => { draft = text }} onSubmit={text => { void add(text) }} />
          </Box>
          <Button key="add" label="Add" onPress={() => add(draft)} />
        </Box>
        {message || null}
        <Box gap={1} flexWrap="wrap">
          {pick('active', 'In use')}
          {pick('pending', 'Waiting')}
          {count('off') || tab === 'off' ? pick('off', 'Off') : null}
          <Button key="refresh" label="Refresh" onPress={() => { note = undefined; return ask($) }} />
        </Box>
        {tab === 'pending' ? (
          <Text dimColor>Claude worked these out. Each is used once a second session shows it again, or when you press Use it.</Text>
        ) : null}
        {tab === 'off' ? <Text dimColor>A newer lesson replaced these, or they misled Claude.</Text> : null}
        <Box gap={1} flexWrap="wrap">
          <Box flexGrow={1}>
            <Input key={`search-${added}`} placeholder="Search" submitLabel="search"
              onInput={text => { query = text; limit = PAGE; redraw() }}
              onSubmit={text => { query = text; redraw() }} />
          </Box>
          <Select key="sort" label="Sort" value={sort}
            options={[{ value: 'reused', label: 'Most reused' }, { value: 'least', label: 'Least reused' },
              { value: 'newest', label: 'Newest' }]}
            onSelect={value => { sort = value; redraw() }} />
        </Box>
        {found.length ? null : (
          <Text dimColor>
            {wanted.length ? 'No lesson matches.'
              : tab === 'active' ? 'Nothing here yet. Correct Claude once, or add a lesson above.' : 'Nothing here.'}
          </Text>
        )}
        {found.slice(0, limit).map(l => editing?.id === l.id ? (
          <Box key={`row-${l.id}`} flexDirection="column">
            <Input key={`text-${l.id}`} value={l.text} rows={3} submitLabel="save" autoFocus
              onInput={text => { if (editing) editing.draft = text }}
              onSubmit={text => { if (editing) editing.draft = text; void save(l.id) }} />
            <Select key={`where-${l.id}`} label="Applies in" value={editing.here ? 'here' : 'all'}
              options={[{ value: 'all', label: 'All projects' }, { value: 'here', label: `Only ${project}` }]}
              onSelect={value => { if (editing) editing.here = value === 'here' }} />
            <Box gap={1}>
              <Button key={`save-${l.id}`} label={l.status === 'active' ? 'Save' : 'Save and use'}
                onPress={() => save(l.id)} />
              <Button key={`cancel-${l.id}`} label="Cancel" onPress={() => { editing = undefined; redraw() }} />
            </Box>
          </Box>
        ) : (
          <Box key={`row-${l.id}`} flexDirection="column">
            <Text>{l.text}</Text>
            {l.uses ? (
              <Box gap={1} alignItems={isTerminal ? 'flex-start' : 'center'}>
                <Box width={10} height={isTerminal ? 1 : 0.3} flexShrink={0}
                  backgroundColor={isTerminal ? 'userMessageBackground' : 'promptBorder'}>
                  <Box width={`${Math.max(10, Math.round((100 * l.uses) / most))}%`} height="100%"
                    backgroundColor="success" />
                </Box>
                <Text color="success">{reuse(l)}</Text>
              </Box>
            ) : <Text dimColor>{reuse(l)}</Text>}
            <Text dimColor>{origin(l, project)}</Text>
            <Box gap={1}>
              {l.status === 'active' ? null : (
                <Button key={`use-${l.id}`} label="Use it" onPress={() => ask($, { do: 'approve', id: l.id })} />
              )}
              <Button key={`edit-${l.id}`} label="Edit"
                onPress={() => { editing = { id: l.id, draft: l.text, here: l.here }; note = undefined; redraw() }} />
              <Button key={`forget-${l.id}`} label="Forget" onPress={() => ask($, { do: 'forget', id: l.id })} />
            </Box>
          </Box>
        ))}
        {found.length > limit ? (
          <Button key="more" label={`Show ${Math.min(PAGE, found.length - limit)} more`}
            onPress={() => { limit += PAGE; redraw() }} />
        ) : null}
        <Box flexDirection="column">
          <Text dimColor>Reused means Claude was given the lesson again. It does not prove the answer got better.</Text>
          {data.since !== null && data.since < 7 && total > week ? (
            <Text dimColor>Dates are counted since {day(data.since)}. Older reuse is only in the totals.</Text>
          ) : null}
        </Box>
        {data.elsewhere ? (
          <Text dimColor>{data.elsewhere} more belong to other projects. Open the panel there to see them.</Text>
        ) : null}
      </Box>
    )
  })
}
