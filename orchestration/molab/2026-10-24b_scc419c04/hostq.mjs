// Extract HOST_SCRIPT from the mod and run it the way $.process.run would (argv, no shell).
import { readFileSync } from 'node:fs'
import { execFileSync } from 'node:child_process'
const src = readFileSync(process.argv[2], 'utf8')
const block = src.match(/const HOST_SCRIPT = \[([\s\S]*?)\]\.join\(' '\)/)[1]
const parts = eval('[' + block + ']')
const script = parts.join(' ')
console.log('SCRIPT:', script)
const t0 = Date.now()
const out = execFileSync('powershell', ['-NoProfile', '-NonInteractive', '-Command', script], { encoding: 'utf8' })
console.log('ms:', Date.now() - t0)
console.log('OUT:', out.trim().slice(0, 1500) || '(none)')
