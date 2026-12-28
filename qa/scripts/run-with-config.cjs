const { spawnSync } = require('child_process')
const path = require('path')

const configFile = process.argv[2]
const playwrightArgs = process.argv.slice(3)

if (!configFile) {
    console.error('Uso: node scripts/run-with-config.cjs <qa.config*.json> test [...args]')
    process.exit(2)
}

process.env.QA_CONFIG = configFile

const result = spawnSync('npx', ['playwright', ...playwrightArgs], {
    cwd: path.join(__dirname, '..'),
    stdio: 'inherit',
    shell: true,
    env: process.env,
})

process.exit(result.status ?? 1)
