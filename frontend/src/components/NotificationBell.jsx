import { useEffect, useRef, useState } from 'react'
import { api, getErrorMessage } from '../services/api.js'

function formatTimestamp(value) {
  if (!value) return ''
  return new Date(value).toLocaleString(undefined, {
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })
}

export default function NotificationBell() {
  const [open, setOpen] = useState(false)
  const [notifications, setNotifications] = useState([])
  const [unreadCount, setUnreadCount] = useState(0)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const areaRef = useRef(null)

  const load = async () => {
    setLoading(true)
    setError('')
    try {
      const [listResponse, countResponse] = await Promise.all([
        api.get('/notifications/'),
        api.get('/notifications/unread-count/'),
      ])
      setNotifications(listResponse.data.results || listResponse.data)
      setUnreadCount(countResponse.data.unread_count)
    } catch (reason) {
      setError(getErrorMessage(reason))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    load()
  }, [])

  useEffect(() => {
    if (!open) return undefined
    const closeOnOutsideClick = (event) => {
      if (!areaRef.current?.contains(event.target)) setOpen(false)
    }
    const closeOnEscape = (event) => {
      if (event.key === 'Escape') setOpen(false)
    }
    document.addEventListener('mousedown', closeOnOutsideClick)
    document.addEventListener('keydown', closeOnEscape)
    return () => {
      document.removeEventListener('mousedown', closeOnOutsideClick)
      document.removeEventListener('keydown', closeOnEscape)
    }
  }, [open])

  const toggle = () => {
    setOpen((current) => !current)
    if (!open) load()
  }

  const markRead = async (notification) => {
    if (notification.is_read) return
    setError('')
    try {
      const { data } = await api.post(`/notifications/${notification.id}/read/`)
      setNotifications((current) => current.map((item) => item.id === data.id ? data : item))
      setUnreadCount((current) => Math.max(0, current - 1))
    } catch (reason) {
      setError(getErrorMessage(reason))
    }
  }

  const markAllRead = async () => {
    setError('')
    try {
      await api.post('/notifications/read-all/')
      setNotifications((current) => current.map((item) => ({ ...item, is_read: true })))
      setUnreadCount(0)
    } catch (reason) {
      setError(getErrorMessage(reason))
    }
  }

  return <div className="notification-area" ref={areaRef}>
    <button
      type="button"
      className="icon-button notification-trigger"
      aria-label={`Notifications${unreadCount ? `, ${unreadCount} unread` : ''}`}
      aria-expanded={open}
      onClick={toggle}
    >
      <span aria-hidden="true">◔</span>
      {unreadCount > 0 && <span className="notification-badge">{unreadCount > 9 ? '9+' : unreadCount}</span>}
    </button>
    {open && <section className="notification-panel" aria-label="Notifications">
      <div className="notification-head">
        <div><strong>Notifications</strong><span>{unreadCount} unread</span></div>
        {unreadCount > 0 && <button type="button" className="text-button" onClick={markAllRead}>Mark all read</button>}
      </div>
      {error && <p className="notification-error">{error}</p>}
      {loading
        ? <p className="notification-empty">Loading notifications…</p>
        : notifications.length
          ? <div className="notification-list">{notifications.map((notification) => <button
              type="button"
              key={notification.id}
              className={`notification-item ${notification.is_read ? '' : 'is-unread'}`}
              onClick={() => markRead(notification)}
            >
              <span className="notification-item-top"><strong>{notification.job_title}</strong>{!notification.is_read && <i aria-label="Unread" />}</span>
              <span>{notification.message}</span>
              <small>{notification.company_name} · {formatTimestamp(notification.created_at)}</small>
            </button>)}</div>
          : <p className="notification-empty">You have no notifications yet.</p>}
    </section>}
  </div>
}
