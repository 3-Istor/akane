// The URLs of the flat scenes' atlases (FlatScene.jsx), in a chunk of their own: kept out of the main chunk.
export const ATLASES = import.meta.glob('../art/flat/*.webp', { eager: true, query: '?url', import: 'default' })
