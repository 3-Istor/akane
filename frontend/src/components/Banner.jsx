// Calm notice shown above the content (offline, session expired...).
export default function Banner({ children, action }) {
  if (!children) return null
  return (
    <div className="banner" role="status">
      <p>{children}</p>
      {action}
    </div>
  )
}
