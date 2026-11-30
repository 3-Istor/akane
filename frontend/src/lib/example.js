// Splits an example sentence around the first occurrence of the studied word.
// -> [{text, hit}]; the sentence stays whole (hit false) when the word is not in it.
export function splitExample(sentence, word) {
  if (!sentence) return []
  const at = word ? sentence.indexOf(word) : -1
  if (at === -1) return [{ text: sentence, hit: false }]
  const parts = []
  if (at > 0) parts.push({ text: sentence.slice(0, at), hit: false })
  parts.push({ text: word, hit: true })
  const rest = sentence.slice(at + word.length)
  if (rest) parts.push({ text: rest, hit: false })
  return parts
}
