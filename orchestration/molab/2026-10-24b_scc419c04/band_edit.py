import sys

p = sys.argv[1]
s = open(p, encoding="utf-8").read()
start = s.index("  on('ui.render', { component: 'AbovePrompt' }")
s = s[:start] + r"""  on('ui.render', { component: 'AbovePrompt' }, async ($, e, next) => {
    if (e.props.hasSurvey || (await read($, isHidden))) {
      animating = false
      return next(e)
    }
    const { Box, Text, Button } = $.ui.resolve(e)
    const [session, host, stamp, hist, tick] = await Promise.all([
      read($, jobs),
      read($, hosts),
      read($, now),
      read($, history),
      read($, frame),
    ])
    const t = stamp || Date.now() // the tick's clock; before the first tick, the wall clock
    const outer = Math.max(34, e.props.bodyColumns)
    const width = outer - 4 // inside "│ " and " │"

    // A delegate shell already stands for its worker process: hide the duplicate host row.
    const delegated = session.filter(one => isRunning(one) && (one.kind === 'opencode' || one.kind === 'agy'))
    const machine = host.filter(
      one => !(isRunning(one) && delegated.some(d => d.kind === one.kind && one.label.startsWith(d.label.split(' ')[0] ?? '\u0000'))),
    )

    const statusW = 9
    const elapsedW = 6
    const etaW = 13
    const labelW = Math.max(8, width - 2 - statusW - elapsedW - etaW - 3)

    const order = (list: readonly Job[]) =>
      [...list].sort((a, b) => Number(isRunning(b)) - Number(isRunning(a)) || b.startedAt - a.startedAt)

    const status = (job: Job) => {
      if (job.status !== 'running') return <Text color={STATUS_COLOR[job.status]}>{fit(job.status, statusW)}</Text>
      return (
        <Text>
          <Text color={STATUS_COLOR.running}>{SPINNER[tick % SPINNER.length]} </Text>
          {shimmer('running', tick).map(([ch, color], i) => (
            <Text key={i} color={color} bold={color !== STATUS_COLOR.running}>
              {ch}
            </Text>
          ))}
        </Text>
      )
    }

    const row = (job: Job) => {
      const icon = ICON[job.kind]
      const elapsed = fmt((job.endedAt ?? t) - job.startedAt)
      return (
        <Box key={job.id} flexDirection="row">
          <Text color={icon.color}>{icon.glyph} </Text>
          <Text dimColor={!isRunning(job)}>{fit(job.label, labelW)} </Text>
          {status(job)}
          <Text dimColor>{fit(elapsed, elapsedW)} </Text>
          <Text dimColor={!isRunning(job)}>{fit(etaText(job, t, hist), etaW)}</Text>
        </Box>
      )
    }

    const sessionRows = order(session)
    const machineRows = order(machine)
    const running = [...sessionRows, ...machineRows].filter(isRunning).length
    const hasFinished = [...session, ...host].some(one => !isRunning(one))
    animating = [...sessionRows, ...machineRows].some(one => one.status === 'running')

    const lines: Array<{ key: string; body: ReturnType<typeof row> }> = [
      {
        key: 'legend',
        body: (
          <Text dimColor>
            {ICON.shell.glyph} shell {ICON.monitor.glyph} monitor {ICON.agent.glyph} agent {ICON.opencode.glyph} opencode{' '}
            {ICON.agy.glyph} agy
          </Text>
        ),
      },
      { key: 'h-session', body: <Text bold>This session</Text> },
      ...(sessionRows.length === 0
        ? [{ key: 'none-session', body: <Text dimColor>  No shells, monitors or agents yet.</Text> }]
        : sessionRows.map(job => ({ key: job.id, body: row(job) }))),
      { key: 'h-machine', body: <Text bold>Workers on this machine</Text> },
      ...(machineRows.length === 0
        ? [{ key: 'none-machine', body: <Text dimColor>  No opencode or agy process running.</Text> }]
        : machineRows.map(job => ({ key: job.id, body: row(job) }))),
    ]
    if (hasFinished) {
      lines.push({
        key: 'clear',
        body: (
          <Button
            key="clear"
            label="Clear finished"
            onPress={async () => {
              await update($, jobs, list => list.filter(isRunning))
              await update($, hosts, list => list.filter(isRunning))
            }}
          />
        ),
      })
    }

    // The border's colour runs once round the frame, clockwise from the top-left corner.
    const tall = lines.length + 2
    const perimeter = 2 * (outer - 1) + 2 * (tall - 1)
    const at = (step: number) => gradient(step / perimeter)
    const title = ` Workers · ${running} running `
    const topCells = ('╭─' + title + '─'.repeat(Math.max(0, outer - 4 - title.length)) + '─╮').slice(0, outer)
    const bottomCells = '╰' + '─'.repeat(outer - 2) + '╯'

    const edge = (cells: string, step: (x: number) => number, key: string) => (
      <Box key={key} flexDirection="row">
        {runs(cells, x => at(step(x))).map(([text, color, x]) => (
          <Text key={x} color={color} bold={key === 'top' && x >= 2 && x < 2 + title.length}>
            {text}
          </Text>
        ))}
      </Box>
    )

    return (
      <Box flexDirection="column">
        {edge(topCells, x => x, 'top')}
        {lines.map((line, y) => (
          <Box key={'row-' + line.key} flexDirection="row">
            <Text color={at(2 * (outer - 1) + tall - 2 - y)}>│ </Text>
            <Box width={width}>{line.body}</Box>
            <Text color={at(outer - 1 + y + 1)}> │</Text>
          </Box>
        ))}
        {edge(bottomCells, x => outer - 1 + tall - 1 + (outer - 1 - x), 'bottom')}
      </Box>
    )
  })
}
"""
anchor = "const jobs = atom("
helpers = r"""const FRAME_MS = 120
const SPINNER = ['⠋', '⠙', '⠹', '⠸', '⠼', '⠴', '⠦', '⠧', '⠇', '⠏']
// Cyclic: the last stop is the first, so the border closes without a seam.
const GRADIENT = ['#d97757', '#e5609a', '#a46be0', '#5b8def', '#3fb8c4', '#d97757']
const RUN_COOL = STATUS_COLOR.running
const RUN_WARM = '#ffd68a'
const RUN_HOT = '#fff6dc'

function hexToRgb(hex: string): [number, number, number] {
  const n = parseInt(hex.slice(1), 16)
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255]
}

function gradient(t: number): string {
  const span = GRADIENT.length - 1
  const pos = (((t % 1) + 1) % 1) * span
  const i = Math.min(span - 1, Math.floor(pos))
  const f = pos - i
  const a = hexToRgb(GRADIENT[i] ?? '#ffffff')
  const b = hexToRgb(GRADIENT[i + 1] ?? '#ffffff')
  const mix = a.map((v, k) => Math.round(v + ((b[k] ?? v) - v) * f))
  return '#' + mix.map(v => v.toString(16).padStart(2, '0')).join('')
}

/** Cells in runs of `size`, one colour each, so the border is a few dozen Texts, not one per cell. */
function runs(cells: string, colorAt: (x: number) => string, size = 2): Array<[string, string, number]> {
  const out: Array<[string, string, number]> = []
  const chars = [...cells]
  for (let x = 0; x < chars.length; x += size) out.push([chars.slice(x, x + size).join(''), colorAt(x), x])
  return out
}

/** A highlight that sweeps across the word, a little past each end so it rests between passes. */
function shimmer(word: string, tick: number): Array<[string, string]> {
  const sweep = word.length + 6
  const head = (tick % sweep) - 3
  return [...word].map((ch, i) => {
    const d = Math.abs(i - head)
    return [ch, d === 0 ? RUN_HOT : d === 1 ? RUN_WARM : RUN_COOL]
  })
}

// Set while drawing: the frame timer only steps while a row is running.
let animating = false

"""
assert anchor in s
s = s.replace(anchor, helpers + anchor, 1)
old = "const isHidden = atom({ plugin: 'worker-watch', key: 'isHidden' } as const, false)"
assert old in s
s = s.replace(old, old + "\nconst frame = atom({ plugin: 'worker-watch', key: 'frame' } as const, 0)")
old = """      void tick($, count)
    })

    return next(e)"""
assert old in s
s = s.replace(old, """      void tick($, count)
    })
    $.clock.every(FRAME_MS, () => {
      if (animating) void update($, frame, n => (n + 1) % 10_000)
    })

    return next(e)""")
open(p, "w", encoding="utf-8").write(s)
print("ok")
