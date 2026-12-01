import { companionsMet } from '../lib/universe.js'
import Art from './Art.jsx'
import './Companions.css'

// 仲間たち: the cast of Akane. Kon is there from the start; the others join when one of their
// stories has been read. Not met yet: a silhouette and a hint.
export default function Companions({ stories }) {
  const cast = companionsMet(stories)
  const met = cast.filter((c) => c.met).length
  return (
    <section className="card companions" aria-labelledby="companions-title">
      <h2 id="companions-title" className="companions__title">
        <span lang="ja">仲間たち</span> <span className="companions__title-fr">Tes compagnons</span>
        <span className="companions__count">
          {met} / {cast.length}
        </span>
      </h2>
      <ul className="companions__list">
        {cast.map((c) => (
          <li key={c.id} className={`companions__item${c.met ? '' : ' companions__item--unknown'}`}>
            <span className="companions__portrait" aria-hidden="true">
              <Art name={c.art} decorative />
            </span>
            {c.met ? (
              <span className="companions__text">
                <span lang="ja" className="companions__jp">
                  {c.jp}
                </span>
                <span className="companions__role">{c.role}</span>
              </span>
            ) : (
              <span className="companions__text">
                <span className="companions__jp">？</span>
                <span className="companions__role">{c.hint}</span>
              </span>
            )}
          </li>
        ))}
      </ul>
    </section>
  )
}
