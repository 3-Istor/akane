import { useEffect, useState } from 'react'
import { getVillager } from '../api.js'
import Art from '../components/Art.jsx'
import Avatar from '../components/Avatar.jsx'
import Banner from '../components/Banner.jsx'
import Button from '../components/Button.jsx'
import Icon from '../components/Icon.jsx'
import Seal from '../components/Seal.jsx'
import { useT } from '../i18n/index.js'
import { errorMessage, sessionExpired } from '../lib/errors.js'
import { COMPANIONS } from '../lib/universe.js'
import { dayOf, publicName } from '../lib/village.js'
import { ActivityItem } from './Village.jsx'
import './Village.css'

function Count({ n, label }) {
  return (
    <li className="villager__count">
      <span className="villager__count-n">{n}</span>
      <span className="villager__count-label">{label}</span>
    </li>
  )
}

// A learner's card: what can be celebrated, never the mistakes or the detailed stats.
export default function Villager({ id }) {
  const t = useT()
  const [card, setCard] = useState(null)
  const [banner, setBanner] = useState('')
  const [missing, setMissing] = useState(false)
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    let ignore = false
    getVillager(id)
      .then((c) => {
        if (ignore) return
        setCard(c)
        setBanner('')
      })
      .catch((error) => {
        if (ignore) return
        if (error?.status === 404) setMissing(true)
        else setBanner(errorMessage(error))
      })
    return () => {
      ignore = true
    }
  }, [id, attempt])

  const met = new Set(card?.companions ?? [])
  return (
    <main className="village villager">
      <header className="village-back">
        <a href="#/village" className="village-back__link">
          <Icon name="chevron-left" size={22} />
          <span>{t('village.card.back')}</span>
        </a>
      </header>

      <Banner
        action={
          banner === sessionExpired() ? (
            <Button variant="paper" size="sm" onClick={() => window.location.reload()}>
              {t('common.reload')}
            </Button>
          ) : banner ? (
            <Button variant="paper" size="sm" onClick={() => setAttempt((n) => n + 1)}>
              {t('common.retry')}
            </Button>
          ) : null
        }
      >
        {banner}
      </Banner>

      {missing && <p className="muted">{t('village.card.notFound')}</p>}
      {!card && !banner && !missing && <p className="muted">{t('village.card.loading')}</p>}

      {card && (
        <>
          <section className="villager__hero">
            <Avatar size={160} live {...card.avatar} label={publicName(card)} />
            <h1 className="villager__name">{publicName(card)}</h1>
            <p className="villager__since">{t('village.since', { date: dayOf(card.since) })}</p>
            {card.me && (
              <a href="#/profil" className="link-action">
                {t('village.editProfile')}
              </a>
            )}
          </section>

          <ul className="villager__counts">
            <Count n={card.sessions} label={t('village.card.sessions', { n: card.sessions })} />
            <Count n={card.stories_read} label={t('village.card.stories', { n: card.stories_read })} />
            <Count n={card.words_retained} label={t('village.card.words', { n: card.words_retained })} />
          </ul>

          <section className="card villager__seals" aria-labelledby="villager-seals">
            <h2 id="villager-seals" className="villager__heading">
              <span lang="ja" aria-hidden="true">判子</span> {t('village.card.seals')}
            </h2>
            {card.achievements.length === 0 ? (
              <p className="muted">{t('village.card.noSeals')}</p>
            ) : (
              <ul className="villager__seal-grid">
                {card.achievements.map((a) => (
                  <li key={a.key} className="villager__seal">
                    <Seal kanji={a.kanji} />
                    <span className="villager__seal-title">{a.title_fr}</span>
                    <span className="villager__seal-date">{dayOf(a.unlocked_at)}</span>
                  </li>
                ))}
              </ul>
            )}
          </section>

          <section className="card villager__companions" aria-labelledby="villager-companions">
            <h2 id="villager-companions" className="villager__heading">
              <span lang="ja" aria-hidden="true">仲間</span> {t('village.card.companions')}
            </h2>
            <ul className="villager__cast">
              {COMPANIONS.filter((c) => met.has(c.id)).map((c) => (
                <li key={c.id} className="villager__friend">
                  <span className="villager__portrait" aria-hidden="true">
                    <Art name={c.art} decorative still />
                  </span>
                  <span lang="ja">{c.jp}</span>
                </li>
              ))}
            </ul>
          </section>

          <section className="village__section" aria-labelledby="villager-activity">
            <h2 id="villager-activity" className="village__heading">
              {t('village.card.activity')}
            </h2>
            {card.activity.length === 0 ? (
              <p className="muted">{t('village.card.noActivity')}</p>
            ) : (
              <ul className="card activity-list">
                {card.activity.map((a) => (
                  <ActivityItem
                    key={a.id}
                    activity={a}
                    person={card}
                    me={card.me ? card.id : -1}
                    compact
                    onError={() => setBanner(t('village.reactFailed'))}
                  />
                ))}
              </ul>
            )}
          </section>

          <p className="village__note villager__private">{t('village.card.private')}</p>
        </>
      )}
    </main>
  )
}
