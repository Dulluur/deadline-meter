const $ = selector => document.querySelector(selector)
const dialog = $('#editor')
const form = $('#task-form')
const list = $('#list')
const priority = ['', 'Низкая', 'Средняя', 'Высокая']
let tasks = []
let editing = null
let busy = false

async function request(path = '', method = 'GET', body) {
  const url = path === '/settings' ? '/api/settings' : '/api/tasks' + path
  const response = await fetch(url, {
    method,
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify(body)
  })
  if (response.status === 204) return
  if (response.status === 422) throw Error('Проверь поля формы. Время задаётся с шагом 15 минут.')
  if (response.status === 404) throw Error('Задание уже удалено. Обнови страницу.')
  if (!response.ok) throw Error('Ошибка сервера. Попробуй ещё раз.')
  return response.json()
}

function formatDate(date) {
  return date.split('-').reverse().join('.')
}

function hours(minutes) {
  return (minutes / 60).toLocaleString('ru-RU') + ' ч'
}

function formatLoad(percent) {
  if (percent === null) return 'Сроки прошли'
  // Округление не должно скрывать даже небольшой дефицит или запас.
  const value = percent.toLocaleString('ru-RU', {maximumFractionDigits: 1})
  if (value === '100' && percent > 100) return 'Нагрузка >100%'
  if (value === '100' && percent < 100) return 'Нагрузка <100%'
  return 'Нагрузка ' + value + '%'
}

function comparisonText(plan) {
  if (!plan.capacity) return 'Нет доступного времени'
  return formatLoad(plan.percent) + ' · Доступно ' + hours(plan.capacity)
}

function renderForecast(plan) {
  $('#limit').textContent = hours(plan.daily) + ' в день · изменить'
  $('#limit').disabled = false
  $('#limit').onclick = () => {
    if (busy) return
    $('#daily').value = plan.daily / 60
    $('#settings-error').textContent = ''
    $('#settings').showModal()
  }
  $('#forecast').hidden = !plan.total
  if (!plan.total) return
  const later = plan.later
  $('#current-plan').textContent = comparisonText(plan)
  $('#later-plan').textContent = comparisonText(later)
  const risk = later.checks.find(check => check.deficit > 0)
  $('#later-risk').textContent = risk
    ? 'К ' + formatDate(risk.due) + ' не хватит ' + hours(risk.deficit) +
      '. Общий дефицит — ' + hours(later.deficit) + '.'
    : 'Времени хватит ко всем срокам. Запас — ' + hours(later.capacity - plan.total) + '.'
}

function subjectTotals(items) {
  const totals = new Map()
  for (const task of items) {
    if (task.done) continue
    const name = task.subject.trim() || 'Без дисциплины'
    totals.set(name, (totals.get(name) || 0) + task.minutes)
  }
  return [...totals].sort((a, b) => b[1] - a[1])
}

function chartBar(parent, label, value, max, kind) {
  const row = document.createElement('div')
  row.className = 'chart-row ' + kind
  const caption = document.createElement('span')
  caption.textContent = label
  const amount = document.createElement('b')
  amount.textContent = hours(value)
  const bar = document.createElement('div')
  bar.style.setProperty('--width', 100 * value / max + '%')
  row.append(caption, amount, bar)
  parent.append(row)
}

function renderStats(checks) {
  const dates = $('#deadlines')
  const subjects = $('#subjects')
  dates.replaceChildren()
  subjects.replaceChildren()
  const totals = subjectTotals(tasks)
  if (!totals.length) {
    dates.textContent = 'Нет активных сроков'
    subjects.textContent = 'Нет заданий в работе'
    return
  }
  const max = checks.reduce((m, c) => Math.max(m, c.total, c.capacity), 1)
  for (const c of checks) {
    const title = document.createElement('h3')
    title.textContent = formatDate(c.due) + (c.deficit ? ' · Не хватает ' + hours(c.deficit) : '')
    dates.append(title)
    chartBar(dates, 'Нужно', c.total, max, c.deficit ? 'risk' : '')
    chartBar(dates, 'Доступно', c.capacity, max, 'available')
  }
  for (const [name, minutes] of totals) {
    chartBar(subjects, name, minutes, totals[0][1], '')
  }
}

function showStats(enabled) {
  $('#overview').hidden = enabled
  $('#stats').hidden = !enabled
  $('h1').textContent = enabled ? 'Статистика' : 'Обзор'
  $('#overview-tab').setAttribute('aria-pressed', String(!enabled))
  $('#stats-tab').setAttribute('aria-pressed', String(enabled))
}
$('#overview-tab').onclick = () => showStats(false)
$('#stats-tab').onclick = () => showStats(true)

function render(plan) {
  renderStats(plan.checks)
  renderForecast(plan)
  const active = tasks.filter(task => !task.done)
  const nearest = active[0]?.due
  const risk = plan.checks.find(check => check.deficit > 0)
  const load = formatLoad(plan.percent)
  $('#balance').textContent = active.length
    ? load + ' · Нужно ' + hours(plan.total) + ' из ' + hours(plan.capacity)
    : 'Нет запланированной работы'
  $('#risk').textContent = risk
    ? 'К ' + formatDate(risk.due) + ' не хватает ' + hours(risk.deficit) + '.'
    : ''
  const completed = tasks.length - active.length
  const meter = $('#meter')
  meter.dataset.level = risk && !plan.deficit ? 4 : plan.level
  meter.style.setProperty('--fill', Math.min(plan.percent ?? 100, 100) + '%')
  $('#percent').textContent = plan.percent === null ? '—' : load.replace('Нагрузка ', '')
  $('#verdict').textContent = plan.label
  $('#phrase').textContent = plan.phrase
  $('#nearest').textContent = nearest ? 'Ближайшая сдача · ' + formatDate(nearest) : 'Нет активных заданий'
  $('#summary').textContent = 'Сдано ' + completed + ' из ' + tasks.length
  $('#progress').max = tasks.length || 1
  $('#progress').value = completed
  list.replaceChildren()
  if (!tasks.length) list.textContent = 'Добавь первое задание кнопкой «+ Задание».'

  for (const task of tasks) {
    const row = $('#task-row').content.firstElementChild.cloneNode(true)
    row.dataset.id = task.id
    row.classList.toggle('done', task.done)
    row.querySelector('b').textContent = task.title
    const details = task.done
      ? 'Сдано ' + formatDate(task.finished)
      : 'До ' + formatDate(task.due) + ' · ' + task.minutes / 60 + ' ч'
    row.querySelector('p').textContent =
      task.subject + ' · ' + details + ' · ' + priority[task.priority] + ' важность'
    row.querySelector('[data-action="toggle"]').textContent = task.done ? 'Вернуть' : 'Сдать'
    list.append(row)
  }
}

// После записи получаем актуальный список из SQLite через API.
async function refresh(change) {
  if (busy) return
  busy = true
  $('#error').textContent = ''
  $('#form-error').textContent = ''
  try {
    if (change) {
      await change()
      dialog.close()
      $('#settings').close()
    }
    const plan = await request('/plan')
    tasks = plan.tasks
    render(plan)
    $('#new-task').disabled = false
  } catch (error) {
    const target = $('#settings').open ? '#settings-error' : dialog.open ? '#form-error' : '#error'
    $(target).textContent = error.message
  } finally {
    busy = false
  }
}

function openEditor(task = null) {
  if (busy) return
  editing = task
  form.reset()
  $('#form-error').textContent = ''
  $('#heading').textContent = task ? 'Изменить задание' : 'Новое задание'
  if (task) {
    for (const name of ['title', 'subject', 'due', 'priority']) {
      form.elements.namedItem(name).value = task[name]
    }
    form.elements.hours.value = task.minutes / 60
  }
  dialog.showModal()
}

$('#new-task').onclick = () => openEditor()
$('#cancel').onclick = () => dialog.close()

$('#cancel-settings').onclick = () => $('#settings').close()
$('#settings-form').onsubmit = event => {
  event.preventDefault()
  const daily = Number($('#daily').value) * 60
  refresh(() => request('/settings', 'PUT', {daily}))
}

form.onsubmit = event => {
  event.preventDefault()
  const data = Object.fromEntries(new FormData(form))
  data.minutes = Number(data.hours) * 60
  delete data.hours
  data.priority = Number(data.priority)
  data.done = editing?.done ?? false
  if (editing) refresh(() => request('/' + editing.id, 'PUT', data))
  else refresh(() => request('', 'POST', data))
}

list.onclick = event => {
  const button = event.target.closest('button')
  if (!button || busy) return
  const key = Number(button.closest('.row').dataset.id)
  const task = tasks.find(item => item.id === key)
  const path = '/' + key
  switch (button.dataset.action) {
    case 'edit':
      openEditor(task)
      break
    case 'toggle': {
      const {id, finished, ...data} = task
      refresh(() => request(path, 'PUT', {...data, done: !task.done}))
      break
    }
    case 'delete':
      if (confirm('Удалить задание «' + task.title + '»?')) {
        refresh(() => request(path, 'DELETE'))
      }
  }
}

refresh()
