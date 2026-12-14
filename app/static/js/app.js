const $ = selector => document.querySelector(selector)
const dialog = $('#editor')
const form = $('#task-form')
const list = $('#list')
const priority = ['', 'Низкая', 'Средняя', 'Высокая']
let tasks = []
let editing = null
let busy = false

async function request(path = '', method = 'GET', body) {
  const response = await fetch('/api/tasks' + path, {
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

function render() {
  const active = tasks.filter(task => !task.done)
  const nearest = active.map(task => task.due).sort()[0]
  const completed = tasks.length - active.length
  $('#active').textContent = active.length
  $('#nearest').textContent = nearest ? formatDate(nearest) : 'Нет активных заданий'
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
    }
    tasks = await request()
    render()
    $('#new-task').disabled = false
  } catch (error) {
    $(dialog.open ? '#form-error' : '#error').textContent = error.message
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
