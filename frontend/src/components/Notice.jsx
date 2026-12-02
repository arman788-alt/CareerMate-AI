export default function Notice({ children, tone = 'error', className = '' }) {
  if (!children) return null
  return <div className={`notice notice-${tone} ${className}`} role={tone === 'error' ? 'alert' : 'status'}>{children}</div>
}
