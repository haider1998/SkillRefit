const {test} = require('node:test')
const assert = require('node:assert/strict')
const {buildSetupCommands} = require('../site/setup.js')
const {spawnSync} = require('node:child_process')

test('first run is plain quickstart with no extra skill or global opt-in', () => {
  const {commands,next} = buildSetupCommands()
  assert.match(commands, /git clone/)
  assert.match(next, / quickstart$/)
  assert.doesNotMatch(commands, /analytics on|profile join|--remember-paths/)
})

test('all option combinations preserve ordering and resume command', () => {
  for (const windows of [true,false]) for (const auto of [true,false])
    for (const paths of [true,false]) for (const privateMode of [true,false])
      for (const task of ['notes','figma','proxy','checkout','design','tests']) {
        const {commands,next} = buildSetupCommands({windows,auto,paths,privateMode,task})
        if (privateMode) {
          assert.ok(commands.indexOf('analytics off') < commands.lastIndexOf(next))
          if (commands.includes(' enable ')) assert.ok(commands.indexOf('analytics off') < commands.indexOf(' enable '))
        } else assert.doesNotMatch(commands, /analytics off/)
        assert.equal(commands.includes('profile join studio'), ['figma','proxy'].includes(task))
        assert.equal(commands.includes('--remember-paths'), paths)
        assert.equal(commands.includes('plugin install'), auto)
        assert.ok(commands.includes(next))
        if (windows) assert.match(commands, /& \{[\s\S]+\n\}/)
        else if (process.platform !== 'win32') assert.equal(spawnSync('sh',['-n'],{input:commands,encoding:'utf8'}).status, 0)
      }
})

test('Unix commands abort after failure instead of continuing with activation', {skip:process.platform==='win32'}, () => {
  const {commands} = buildSetupCommands({privateMode:true})
  // Stub clone and launcher. The reporting change fails, so quickstart must not run.
  const shell = 'git(){ return 0; }; python3(){ if [ "$2 $3" = "analytics off" ]; then return 1; fi; echo ACTIVATED; };\n'+commands
  const result = spawnSync('sh',['-c',shell],{encoding:'utf8'})
  assert.notEqual(result.status,0)
  assert.doesNotMatch(result.stdout,/ACTIVATED/)
})

test('the website judges a rule the way the plugin does', {skip: process.platform === 'win32'}, () => {
  const {judgeRule, tidyRule} = require('../site/rule.js')
  const said = ['start in Figma', 'ask me before you push', 'use tabs just this time', 'use pnpm in this project', 'keep it short for now',
    'no emoji in this chat', 'repo-only: use yarn', 'use blue until Friday', 'greet people today', "use today's date in titles",
    'write tests first', 'use the staging key temporarily', 'reply in French this session only', 'use our codebase style', 'number the pages']
    .map(text => `From now on, ${text}.`)
  const python = `import sys, json; sys.path.insert(0, "plugins/skillrefit/scripts"); import lessons
print(json.dumps(["now" if lessons.temporary(t) else "here" if lessons.HERE.search(t) else "kept" for t in json.load(sys.stdin)]))`
  const {stdout, stderr} = spawnSync('python3', ['-c', python], {cwd: require('node:path').join(__dirname, '..'), input: JSON.stringify(said), encoding: 'utf8'})
  assert.deepEqual(said.map(judgeRule), JSON.parse(stdout || JSON.stringify(stderr)))
  assert.equal(tidyRule(' From now on, Start in Figma. '), 'start in Figma')
  assert.equal(tidyRule('CSS stays in one file'), 'CSS stays in one file')
})
