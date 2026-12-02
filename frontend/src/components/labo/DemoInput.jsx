import { forwardRef, useEffect, useImperativeHandle, useRef } from 'react'
import { bind, unbind } from 'wanakana'

// A kana field like the one of the reading cards: romaji turns into hiragana as it is typed.
// Uncontrolled (WanaKana writes into it); onValue gets the text after each change, onEnter on Enter.
const DemoInput = forwardRef(function DemoInput({ id, label, onValue, onEnter, autoFocus = false }, ref) {
  const input = useRef(null)
  useImperativeHandle(ref, () => ({
    focus: () => input.current?.focus({ preventScroll: true }),
    clear: () => {
      if (input.current) input.current.value = ''
      onValue?.('')
    },
    value: () => input.current?.value ?? '',
  }))
  useEffect(() => {
    const el = input.current
    if (!el) return undefined
    bind(el, { IMEMode: 'toHiragana' })
    if (autoFocus) el.focus({ preventScroll: true })
    return () => unbind(el)
  }, [autoFocus])
  // WanaKana rewrites the value after the input event: read it again once the key is up.
  const read = (event) => onValue?.(event.currentTarget.value)
  const onKeyDown = (event) => {
    if (event.key !== 'Enter' || event.nativeEvent.isComposing) return
    event.preventDefault()
    onEnter?.(event.currentTarget.value.trim())
  }
  return (
    <div className="demo-field">
      <label htmlFor={id} className="demo-field__label">
        {label}
      </label>
      <input
        ref={input}
        id={id}
        className="demo-field__input"
        type="text"
        lang="ja"
        autoComplete="off"
        autoCapitalize="off"
        autoCorrect="off"
        spellCheck={false}
        enterKeyHint="done"
        maxLength={40}
        onInput={read}
        onKeyUp={read}
        onKeyDown={onKeyDown}
      />
    </div>
  )
})

export default DemoInput
