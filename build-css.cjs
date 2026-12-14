const fs = require('node:fs')
const { compile } = require('tailwindcss')
const dir = 'app/static/css/'
async function build() {
  const theme = fs.readFileSync(require.resolve('tailwindcss/theme.css'), 'utf8')
  const source = fs.readFileSync(dir + 'tailwind.css', 'utf8')
  const compiler = await compile(theme + '\n' + source)
  fs.writeFileSync(dir + 'style.css', compiler.build([]))
}
build().catch(error => { console.error(error); process.exitCode = 1 })
