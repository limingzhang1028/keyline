// Keyline：DeepSeek Harness 插件。
// 判断都在 ../scripts 的 guard.py、live.py、board.py、heard.py 里，这里只把 DeepSeek Harness 的工具名和事件换成它们认识的写法。
// 出错一律放行，不影响正常工作。
import { spawn } from 'node:child_process'
import { existsSync, readFileSync, realpathSync } from 'node:fs'
import { dirname, isAbsolute, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

export const name = 'keyline'
export const inject = ['tools', 'workingDirectory', 'systemPrompt']

const SCRIPTS = join(dirname(realpathSync(fileURLToPath(import.meta.url))), '..', 'scripts')
const TOOLS = {
  ask_user_question: 'AskUserQuestion', pwsh: 'PowerShell', bash: 'Bash', read: 'Read', read_image: 'Read', write: 'Write', edit: 'Edit', apply_patch: 'Edit',
  str_replace_editor: 'Edit', glob: 'Glob', grep: 'Grep', subagent: 'Agent', subagent_fork: 'Agent', todo_write: 'TodoWrite', present: 'SendUserFile',
}
// 说明用哪种语言，跟着所装的 SKILL.md
const ZH = /[\u4e00-\u9fff]/.test(readFileSync(join(SCRIPTS, '..', 'SKILL.md'), 'utf8'))
const RULE = ZH ? '用户提出开发任务时，先用 skill 工具加载 keyline，再查看或修改文件，并按它的流程执行。从头开始的项目、新增功能、用户指出哪里不对，都属于开发任务；要做的是网页、应用或小工具时也一样，不改用自带的个性化页面，除非用户点名要用；看起来只需改一行的也先加载，由该技能判断是否属于小事。'
  + '只问答、只读代码、写文档、制作演示文稿时不加载。由其他智能体分派的子任务不加载，直接完成。可用技能中没有 keyline 时忽略本条。'
  : 'For every development task, load the keyline skill with the skill tool before inspecting or changing files, and follow its process. New projects, added features and reports that something is wrong are all development tasks, and so is any request for a web page, an app or a small tool: do not hand it to the built-in personalized pages unless the user asks for them by name. Load it even if only one line seems to need changing, and let the skill decide whether the task is minor. '
  + 'Do not load it for questions, read-only code review, writing documents or preparing slides. Subtasks assigned by another agent are completed directly without loading it. Ignore this rule if keyline is not among the available skills.'
const BOARD_TTL = 5 * 60 * 1000 // 看板服务确认在运行后，五分钟内不再重复确认

/** 一次调用换成一条或几条 { tool_name, tool_input }；补丁改几个文件就记几条 */
function calls(tool, a) {
  const as = (tool_input, tool_name = TOOLS[tool]) => ({ tool_name, tool_input })
  if (tool === 'present') return [as({ files: (a.files ?? []).map(f => f?.path ?? '') })]
  if (tool === 'str_replace_editor') return [as({ file_path: a.path }, a.command === 'view' ? 'Read' : 'Edit')]
  if (tool === 'apply_patch') return [...String(a.input ?? '').matchAll(/^\*\*\* (?:Add|Update|Delete) File: (.+)$/gm)].slice(0, 6).map(m => as({ file_path: m[1].trim() }))
  return [as(a)]
}

function rootOf(dir) {
  for (let p = resolve(dir); ; p = dirname(p)) {
    if (existsSync(join(p, 'pdd', 'pdd.json'))) return p
    if (dirname(p) === p) return undefined
  }
}

/** 用户在这个会话里说过的话：他的消息，和提问框的答复。会话记录是压缩的，命令自己读不了，确认成果之前由这里交给 heard.py，那边只留下判断结果 */
function said(events) {
  const asks = new Set(), L = [], text = c => (c ?? []).map(x => x.text ?? '').join('\n')
  const answers = c => { try { return JSON.parse(text(c)).answers?.flatMap(a => [...a.selected ?? [], a.custom ?? '']).join('\n') } catch { /* 没有答复 */ } }
  for (const { type, time, data: d } of events) {
    if (type === 'tool/call' && d.name === 'ask_user_question') asks.add(d.callId)
    const who = type === 'user/message' ? d.source?.kind : type === 'tool/result' && asks.has(d.message.toolCallId) && !d.message.isError ? 'answer' : ''
    const s = who === 'user' ? text(d.content) : who === 'user-question-reply' ? answers(d.content) : who === 'answer' ? answers(d.message.content) : undefined
    if (s !== undefined) L.push([time / 1000, s])
  }
  return L.slice(-300)
}

const loads = e => e.type === 'tool/call' ? e.data.name === 'skill' && /keyline|progressive-dev/.test(String(e.data.arguments))
  : e.type === 'user/message' && /<skill_content name=\\"(keyline|progressive-dev)\\"/.test(JSON.stringify(e.data))

export function apply(ctx, config) {
  const python = config?.python || 'python'
  const env = { ...process.env, PYTHONIOENCODING: 'utf-8', PYTHONDONTWRITEBYTECODE: '1' }
  delete env.ELECTRON_RUN_AS_NODE

  ctx.systemPrompt.section({ name: 'keyline:when', order: 8900, text: RULE, retirement: ZH ? '关于 keyline 技能调用时机的规定不再适用。' : 'The rule on when to load the keyline skill no longer applies.' })

  const run = (args, body, ms) => new Promise(done => {
    let err = '', child
    const timer = setTimeout(() => { child?.kill(); done({ code: null, err }) }, ms)
    const end = code => { clearTimeout(timer); done({ code, err }) }
    try {
      child = spawn(python, [join(SCRIPTS, args[0]), ...args.slice(1)], { windowsHide: true, stdio: ['pipe', 'ignore', 'pipe'], env })
      child.on('error', () => end(null))
      child.on('close', end)
      child.stderr.setEncoding('utf8').on('data', s => { err += s })
      child.stdin.on('error', () => {})
      child.stdin.end(body)
    } catch { end(null) }
  })

  // 动态按发生的先后记，不让正在进行的调用等它
  let tail = Promise.resolve()
  const note = e => { tail = tail.then(() => run(['live.py'], JSON.stringify(e), 10000)) }

  // 只管加载过本 skill 的会话。恢复旧会话时翻一次记录，之后跟着事件走
  const using = new Map()
  const uses = s => {
    if (!using.has(s.id)) using.set(s.id, s.snapshotEvents().some(loads))
    return using.get(s.id) || using.get(s.header.parentSession) === true
  }

  const short = id => String(id ?? '').replace(/^session-/, '')
  const who = s => s.header.origin === 'subagent' ? { session_id: short(s.header.parentSession), agent_id: short(s.id) } : { session_id: short(s.id) }
  const at = s => ctx.workingDirectory.get(s)

  const opened = new Map()
  const openBoard = async root => {
    if (Date.now() - (opened.get(root) ?? 0) < BOARD_TTL) return
    if ((await run(['board.py', 'open', root], '', 30000)).code === 0) opened.set(root, Date.now())
  }

  /** 该拦下时返回原因 */
  const check = async exec => {
    const s = exec.agent?.session
    if (!s || exec.host || !TOOLS[exec.name]) return
    const a = exec.arguments ?? {}, cwd = a.workdir ? resolve(at(s), String(a.workdir)) : at(s)
    const cmd = exec.name === 'pwsh' || exec.name === 'bash' ? String(a.command ?? '') : ''
    const root = rootOf(cwd)
    const E = calls(exec.name, a).map(c => ({ hook_event_name: 'PreToolUse', cwd, ...who(s), ...c }))
    for (const e of E) {
      const f = e.tool_input.file_path
      if (root || (typeof f === 'string' && isAbsolute(f) && rootOf(dirname(f)))) note(e)
    }
    if (root && cmd.includes('pdd.py')) await openBoard(root)
    if (root && /\b(?:confirm|accept|drop)\b/.test(cmd) && s.header.origin !== 'subagent') {
      try { await run(['heard.py', root], JSON.stringify({ s: s.header.id, said: said(s.snapshotEvents()) }), 10000) } catch { /* 交不过去就当不知道，后面的推送照样核对 */ }
    }
    if ((exec.name === 'ask_user_question' || /\bgit\b[^]*\bpush\b/.test(cmd)) && uses(s)) {
      const r = await run(['guard.py'], JSON.stringify(E[0]), 60000)
      if (r.code === 2) return r.err.trim()
    }
  }

  ctx.on('tools/pre-execute', async (exec, next) => {
    let reason
    try { reason = await check(exec) } catch { /* 放行 */ }
    return reason ? { kind: 'deny', reason } : next()
  })

  ctx.on('tools/result', exec => {
    const s = exec.agent?.session
    try { if (s && exec.name === 'ask_user_question' && rootOf(at(s))) note({ hook_event_name: 'PostToolUse', cwd: at(s), ...who(s), tool_name: 'AskUserQuestion', tool_input: {} }) } catch { /* 记不成不影响结果 */ }
  })

  ctx.on('session/event', (s, e) => {
    try {
      if (loads(e)) using.set(s.id, true)
      if ((e.type !== 'turn/start' && e.type !== 'turn/end') || !rootOf(at(s))) return
      const w = who(s)
      note({ hook_event_name: e.type === 'turn/start' ? 'UserPromptSubmit' : w.agent_id ? 'SubagentStop' : 'Stop', cwd: at(s), ...w })
    } catch { /* 同上 */ }
  })

  ctx.on('session/disposed', s => { using.delete(s.id) })
}
