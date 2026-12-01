import React, { useEffect, useState } from 'react'
import { createRoot } from 'react-dom/client'
import './style.css'

const API = import.meta.env.VITE_API_BASE_URL || '/api'

function App() {
  const [tasks, setTasks] = useState([])
  const [title, setTitle] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)

  async function loadTasks() {
    try {
      const response = await fetch(`${API}/tasks`)
      if (!response.ok) throw new Error('Could not load tasks')
      setTasks(await response.json())
      setError('')
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { loadTasks() }, [])

  async function addTask(event) {
    event.preventDefault()
    if (!title.trim()) return
    const response = await fetch(`${API}/tasks`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ title })
    })
    if (!response.ok) {
      const body = await response.json()
      setError(body.error || 'Could not add task')
      return
    }
    setTitle('')
    await loadTasks()
  }

  async function toggleTask(task) {
    const response = await fetch(`${API}/tasks/${task.id}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ completed: !task.completed })
    })
    if (response.ok) await loadTasks()
  }

  async function deleteTask(id) {
    const response = await fetch(`${API}/tasks/${id}`, { method: 'DELETE' })
    if (response.ok) await loadTasks()
  }

  const completed = tasks.filter(task => task.completed).length

  return (
    <main className="shell">
      <header>
        <span className="eyebrow">CONTAINERIZED FULL-STACK DEMO</span>
        <h1>Task Manager</h1>
        <p>Flask API · React · PostgreSQL · Docker</p>
      </header>
      <section className="panel">
        <div className="stats">
          <div><strong>{tasks.length}</strong><span>Total tasks</span></div>
          <div><strong>{completed}</strong><span>Completed</span></div>
          <div><strong>{tasks.length - completed}</strong><span>Remaining</span></div>
        </div>
        <form onSubmit={addTask}>
          <input value={title} onChange={e => setTitle(e.target.value)}
                 placeholder="What needs to get done?" maxLength="200" />
          <button type="submit">Add task</button>
        </form>
        {error && <p className="error">{error}</p>}
        {loading ? <p>Loading tasks…</p> : tasks.length === 0
          ? <p className="empty">No tasks yet. Add your first task above.</p>
          : <ul>{tasks.map(task => (
              <li key={task.id}>
                <label className={task.completed ? 'done' : ''}>
                  <input type="checkbox" checked={task.completed}
                         onChange={() => toggleTask(task)} />
                  {task.title}
                </label>
                <button className="delete" onClick={() => deleteTask(task.id)}
                        aria-label={`Delete ${task.title}`}>Delete</button>
              </li>
            ))}</ul>}
      </section>
      <footer>Starter application · Ready for your next deployment</footer>
    </main>
  )
}

createRoot(document.getElementById('root')).render(<App />)
