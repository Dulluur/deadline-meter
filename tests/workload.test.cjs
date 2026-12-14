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
    document: {querySelector: selector => elements[selector] ??= element()},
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
