// variant: 'primary' (vermilion) | 'paper' | 'indigo'; size: 'sm' | 'md' | 'lg'
export default function Button({
  variant = 'primary',
  size = 'md',
  block = false,
  sub,
  type = 'button',
  className = '',
  children,
  ...rest
}) {
  const classes = ['btn', `btn--${variant}`, `btn--${size}`, block && 'btn--block', className]
    .filter(Boolean)
    .join(' ')
  return (
    <button type={type} className={classes} {...rest}>
      <span>{children}</span>
      {sub != null && <span className="btn__sub">{sub}</span>}
    </button>
  )
}
