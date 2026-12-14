const test = require('node:test')
const assert = require('node:assert/strict')
const fs = require('node:fs')
const vm = require('node:vm')

// Подменяем только браузер и запрос к серверу. Текст формирует настоящий app.js.
function element() {
  return {
    replaceChildren() {}, append() {}, dataset: {}, style: {setProperty() {}}, classList: { toggle() {} },
    querySelector: () => ({}), content: { firstElementChild: { cloneNode: element } }
  }
}

async function balance(total, capacity) {
  const elements = {}
  const plan = {
    daily: 240, later: {capacity: 0, percent: null, checks: [], deficit: total},
    total, capacity, percent: capacity ? 100 * total / capacity : null,
    checks: [], tasks: [{title: 'Тест', subject: 'ML', due: '2026-12-29',
                         minutes: total, priority: 2, done: false}]
  }
  vm.runInNewContext(fs.readFileSync('app/static/js/app.js', 'utf8'), {
    document: {createElement: element, querySelector: selector => elements[selector] ??= element()},
    fetch: async () => ({ok: true, json: async () => plan})
  })
  await new Promise(resolve => setImmediate(resolve))
  assert.equal(elements['#error'].textContent, '')
  return elements['#balance'].textContent.split(' · ')[0]
}

test('Ровно 100% при равенстве часов', async () => {
  assert.equal(await balance(3840, 3840), 'Нагрузка 100%')
})

test('15 минут сверх 64 часов видны в интерфейсе', async () => {
  assert.equal(await balance(3855, 3840), 'Нагрузка 100,4%')
})

test('Обычная нагрузка и прошедший срок', async () => {
  assert.equal(await balance(1620, 1200), 'Нагрузка 135%')
  assert.equal(await balance(60, 0), 'Сроки прошли')
})

test('При округлении до десятых сохраняется знак отклонения', async () => {
  assert.equal(await balance(38415, 38400), 'Нагрузка >100%')
  assert.equal(await balance(38385, 38400), 'Нагрузка <100%')
})

test('График суммирует часы по дисциплинам и обновляется после сдачи', async () => {
  const elements = {}
  const tasks = [
    {subject: 'ML', minutes: 60}, {subject: 'ML', minutes: 90},
    {subject: 'Java', minutes: 120}
  ]
  const context = vm.createContext({
    document: {createElement: element, querySelector: key => elements[key] ??= element()},
    fetch: async () => ({ok: true, json: async () => ({tasks: [], checks: [], total: 0})}),
    items: tasks
  })
  vm.runInContext(fs.readFileSync('app/static/js/app.js', 'utf8'), context)
  await new Promise(resolve => setImmediate(resolve))
  const rows = []
  elements['#subjects'].replaceChildren = () => { rows.length = 0 }
  elements['#subjects'].append = row => rows.push(row)
  context.document.createElement = () => ({
    ...element(), append(label, amount) { this.caption = [label.textContent, amount.textContent] }
  })
  const render = () => {
    vm.runInContext('tasks = items; renderStats([])', context)
    return rows.map(row => row.caption)
  }
  assert.deepEqual(render(), [['ML', '2,5 ч'], ['Java', '2 ч']])
  tasks[0].done = true
  assert.deepEqual(render(), [['Java', '2 ч'], ['ML', '1,5 ч']])
  tasks.forEach(item => { item.done = true })
  assert.deepEqual(render(), [])
  assert.equal(elements['#subjects'].textContent, 'Нет заданий в работе')
})
