import { useEffect, useState, type CSSProperties } from 'react';
import {
  BadgeCheck,
  ChevronDown,
  ChevronUp,
  Info,
  List,
  Route,
  Square,
  TriangleAlert,
  Volume2,
} from 'lucide-react';
import type { AdviceResponse, Language, MetaResponse, Ranking } from '../types';
import { translator } from '../lib/i18n';
import {
  formatINR,
  formatNumber,
  formatPriceDate,
  mandiDistrict,
  mandiName,
  trimNumber,
  villageName,
} from '../lib/format';

interface ResultsProps {
  language: Language;
  advice: AdviceResponse;
  speaking: boolean;
  activeSpeech: string | null;
  speechNotice: string | null;
  onReadSummary: () => void;
  onReadCard: (ranking: Ranking) => void;
  onStopSpeaking: () => void;
}

function PayoutBar({ ranking, t }: { ranking: Ranking; t: ReturnType<typeof translator> }) {
  const total = ranking.board_value_per_q || 1;
  const keptPct = Math.max(0, (ranking.net_per_q / total) * 100);
  const transportPct = Math.max(0, (ranking.transport_per_q / total) * 100);
  const chargesPct = Math.max(0, (ranking.charges_per_q / total) * 100);
  const spoilagePct = Math.max(0, (ranking.spoilage_loss_per_q / total) * 100);

  const aria = `${t('youKeep')} ${Math.round(keptPct)}%, ${t('transport')} ${Math.round(
    transportPct,
  )}%, ${t('mandiCharges')} ${Math.round(chargesPct)}%, ${t('spoilage')} ${Math.round(spoilagePct)}%`;

  return (
    <div className="payout-strip">
      <div className="payout-bar" role="img" aria-label={aria}>
        <span className="seg seg-kept" style={{ width: `${keptPct}%` }} />
        <span className="seg seg-transport" style={{ width: `${transportPct}%` }} />
        <span className="seg seg-charges" style={{ width: `${chargesPct}%` }} />
        <span className="seg seg-spoilage" style={{ width: `${spoilagePct}%` }} />
      </div>
      <div className="payout-legend" aria-hidden="true">
        <span>
          <i className="swatch swatch-kept" /> {t('youKeep')}
        </span>
        <span>
          <i className="swatch swatch-transport" /> {t('transport')}
        </span>
        <span>
          <i className="swatch swatch-charges" /> {t('mandiCharges')}
        </span>
        <span>
          <i className="swatch swatch-spoilage" /> {t('spoilage')}
        </span>
      </div>
    </div>
  );
}

function MandiCard({
  ranking,
  advice,
  language,
  isSpeaking,
  onSpeak,
}: {
  ranking: Ranking;
  advice: AdviceResponse;
  language: Language;
  isSpeaking: boolean;
  onSpeak: () => void;
}) {
  const t = translator(language);
  const isBest = ranking.rank === 1;
  const name = mandiName(ranking, language);
  const district = mandiDistrict(ranking, language);
  const travel = trimNumber(ranking.travel_hours, 1);

  return (
    <article
      className={`mandi-card ${isBest ? 'is-best' : ''}`}
      style={{ '--stagger': `${Math.min(ranking.rank - 1, 2) * 90}ms` } as CSSProperties}
    >
      <div className="rank-stub">
        <span className="rank-number">{ranking.rank}</span>
        <span className="rank-label">
          {isBest ? t('bestBadge') : t('rankLabel', { rank: ranking.rank })}
        </span>
      </div>

      <div className="card-body">
        <div className="card-head">
          <div className="mandi-id">
            <h3>{name}</h3>
            <p className="mandi-meta">
              {district} <span aria-hidden="true">·</span> {t('approx')} {formatNumber(ranking.distance_km, 0)} km{' '}
              <span aria-hidden="true">·</span> {travel} {t('hoursShort')}
            </p>
          </div>
          <div className="payout-summary">
            <span className="payout-caption">
              {t('youKeep')} · {t('perQuintal')}
            </span>
            <span className="payout-amount">{formatINR(ranking.net_per_q)}</span>
            <span className="payout-total">
              {t('totalFor', {
                qty: trimNumber(advice.request.quantity_quintals, 2),
                total: formatINR(ranking.net_total),
              })}
            </span>
          </div>
        </div>

        <div className="card-price-row">
          <div className="board-price">
            <span className="mini-label">{t('listedPrice')}</span>
            <span className="board-price-value">
              {formatINR(ranking.price_modal_per_q)}
              <small> {t('perQShort')}</small>
            </span>
          </div>
          <div className="price-meta">
            <span>
              {t('priceRange', {
                min: formatINR(ranking.price_min_per_q),
                max: formatINR(ranking.price_max_per_q),
              })}
            </span>
            <span className="date-pill">
              {t('priceDate')}: {formatPriceDate(ranking.price_date, language)}
            </span>
          </div>
        </div>

        <PayoutBar ranking={ranking} t={t} />

        <dl className="ledger">
          <div className="ledger-row">
            <dt>{t('listedPrice')}</dt>
            <dd>+{formatINR(ranking.price_modal_per_q)}</dd>
          </div>
          <div className="ledger-row ledger-deduct">
            <dt>
              {t('spoilage')} <span>{trimNumber(ranking.spoilage_pct, 2)}%</span>
            </dt>
            <dd>−{formatINR(ranking.spoilage_loss_per_q)}</dd>
          </div>
          <div className="ledger-row ledger-deduct">
            <dt>
              {t('transport')}{' '}
              <span>
                {formatNumber(ranking.distance_km, 0)} km × ₹{trimNumber(advice.request.transport_rate, 2)}
              </span>
            </dt>
            <dd>−{formatINR(ranking.transport_per_q)}</dd>
          </div>
          <div className="ledger-row ledger-deduct">
            <dt>
              {t('mandiCharges')}{' '}
              <span>
                {trimNumber(ranking.commission_rate * 100, 2)}% + ₹{trimNumber(ranking.flat_charge_per_q, 0)}
              </span>
            </dt>
            <dd>−{formatINR(ranking.charges_per_q)}</dd>
          </div>
          <div className="ledger-row ledger-total">
            <dt>
              {t('youKeep')} <span>{t('perQuintal')}</span>
            </dt>
            <dd>{formatINR(ranking.net_per_q)}</dd>
          </div>
        </dl>

        <div className="card-actions">
          <button
            type="button"
            className={`card-speak ${isSpeaking ? 'is-speaking' : ''}`}
            onClick={onSpeak}
          >
            {isSpeaking ? <Square size={15} fill="currentColor" /> : <Volume2 size={16} />}
            <span>{isSpeaking ? t('stopSpeaking') : t('speakCard')}</span>
          </button>
        </div>
      </div>
    </article>
  );
}

function AllMandis({
  advice,
  language,
}: {
  advice: AdviceResponse;
  language: Language;
}) {
  const t = translator(language);
  const [open, setOpen] = useState(false);

  useEffect(() => {
    setOpen(false);
  }, [advice.generated_at]);

  const all = [...advice.rankings, ...advice.others];

  return (
    <section className="all-mandis">
      <button
        type="button"
        className="all-mandis-toggle"
        onClick={() => setOpen((value) => !value)}
        aria-expanded={open}
      >
        <span>
          <List size={17} aria-hidden="true" />
          {open ? t('hideAllMandis') : t('allMandis', { count: all.length })}
        </span>
        {open ? <ChevronUp size={18} /> : <ChevronDown size={18} />}
      </button>

      {open && (
        <div className="table-wrap">
          <table className="mandi-table">
            <thead>
              <tr>
                <th>{t('thMandi')}</th>
                <th>{t('thDistance')}</th>
                <th>{t('thBoard')}</th>
                <th>{t('thSpoilage')}</th>
                <th>{t('thCosts')}</th>
                <th>{t('thKeep')}</th>
              </tr>
            </thead>
            <tbody>
              {all.map((row) => (
                <tr key={row.mandi_id} className={row.rank <= 3 ? 'is-top' : ''}>
                  <td>
                    <span className="table-rank">{row.rank}</span>
                    <span className="table-mandi">{mandiName(row, language)}</span>
                  </td>
                  <td>{formatNumber(row.distance_km, 0)} km</td>
                  <td>{formatINR(row.price_modal_per_q)}</td>
                  <td>{trimNumber(row.spoilage_pct, 1)}%</td>
                  <td>{formatINR(row.transport_per_q + row.charges_per_q)}</td>
                  <td className="table-keep">{formatINR(row.net_per_q)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}

export function Results({
  language,
  advice,
  speaking,
  activeSpeech,
  speechNotice,
  onReadSummary,
  onReadCard,
  onStopSpeaking,
}: ResultsProps) {
  const t = translator(language);
  const { insight, rankings, request } = advice;
  const summarySpeaking = speaking && activeSpeech === 'summary';

  return (
    <div className="results">
      <div className="results-head">
        <div>
          <p className="eyebrow">{t('resultsEyebrow')}</p>
          <h2>{t('resultsTitle')}</h2>
          <p className="results-context">
            {t('resultsFor', {
              qty: request.quantity_label,
              crop: request.crop_label,
              village: villageName(request.village, language),
            })}
          </p>
        </div>
        <button
          type="button"
          className={`read-answer ${summarySpeaking ? 'is-speaking' : ''}`}
          onClick={summarySpeaking ? onStopSpeaking : onReadSummary}
        >
          {summarySpeaking ? (
            <Square size={15} fill="currentColor" />
          ) : (
            <Volume2 size={17} />
          )}
          <span>{summarySpeaking ? t('stopSpeaking') : t('readAnswer')}</span>
        </button>
      </div>

      {speechNotice && (
        <p className="speech-error" role="status">
          {speechNotice}
        </p>
      )}

      <div className={`insight-card ${insight.is_listed_price_trap ? 'is-trap' : 'is-good'}`}>
        <span className="insight-icon" aria-hidden="true">
          {insight.is_listed_price_trap ? <TriangleAlert size={19} /> : <BadgeCheck size={19} />}
        </span>
        <div>
          <p className="insight-label">
            {insight.is_listed_price_trap ? t('insightTrap') : t('insightGood')}
          </p>
          <p className="insight-text">{insight.text}</p>
        </div>
      </div>

      <div className="mandi-list">
        {rankings.map((ranking) => (
          <MandiCard
            key={`${advice.generated_at}-${ranking.mandi_id}`}
            ranking={ranking}
            advice={advice}
            language={language}
            isSpeaking={speaking && activeSpeech === ranking.mandi_id}
            onSpeak={() => {
              if (speaking && activeSpeech === ranking.mandi_id) onStopSpeaking();
              else onReadCard(ranking);
            }}
          />
        ))}
      </div>

      <AllMandis advice={advice} language={language} />
    </div>
  );
}

export function EmptyState({ language }: { language: Language }) {
  const t = translator(language);
  const steps = [t('emptyStep1'), t('emptyStep2'), t('emptyStep3')];

  return (
    <div className="empty-state">
      <div className="empty-art" aria-hidden="true">
        <svg viewBox="0 0 260 180" className="route-map">
          <path
            d="M18 142C62 136 60 72 112 76s52 66 124-34"
            fill="none"
            stroke="var(--marigold)"
            strokeWidth="3"
            strokeLinecap="round"
            strokeDasharray="2 9"
          />
          <circle cx="18" cy="142" r="9" fill="var(--ink)" />
          <circle cx="18" cy="142" r="3.5" fill="var(--paper)" />
          <circle cx="236" cy="42" r="12" fill="var(--marigold)" />
          <path
            d="M230 42l4 4 8-8"
            fill="none"
            stroke="var(--ink)"
            strokeWidth="2.4"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
          <rect
            x="76"
            y="20"
            width="108"
            height="42"
            rx="10"
            fill="var(--paper)"
            stroke="var(--ink)"
            strokeOpacity="0.16"
          />
          <rect x="88" y="32" width="52" height="7" rx="3.5" fill="var(--ink)" fillOpacity="0.24" />
          <rect x="88" y="46" width="76" height="6" rx="3" fill="var(--ink)" fillOpacity="0.12" />
          <rect
            x="140"
            y="106"
            width="92"
            height="46"
            rx="10"
            fill="var(--paper)"
            stroke="var(--ink)"
            strokeOpacity="0.16"
          />
          <rect x="152" y="118" width="42" height="7" rx="3.5" fill="var(--green)" />
          <rect x="152" y="132" width="66" height="6" rx="3" fill="var(--ink)" fillOpacity="0.12" />
        </svg>
      </div>
      <p className="eyebrow">{t('resultsEyebrow')}</p>
      <h2>{t('emptyTitle')}</h2>
      <p className="empty-text">{t('emptyText')}</p>
      <ol className="empty-steps">
        {steps.map((step) => (
          <li key={step}>
            <span className="step-dot" aria-hidden="true">
              <Route size={13} />
            </span>
            {step}
          </li>
        ))}
      </ol>
    </div>
  );
}

export function Assumptions({
  language,
  advice,
  meta,
}: {
  language: Language;
  advice: AdviceResponse | null;
  meta: MetaResponse | null;
}) {
  const t = translator(language);
  const rate = advice?.assumptions.transport_rate_per_q_km ?? meta?.defaults.transport_rate ?? 1.5;
  const factor = advice?.assumptions.road_factor ?? 1.28;
  const speed = advice?.assumptions.average_speed_kmh ?? 38;
  const searchRadius = advice?.assumptions.search_radius_km;
  const date = formatPriceDate(advice?.price_date ?? meta?.price_date ?? '2026-12-14', language);
  const live = advice?.live ?? meta?.live ?? false;

  return (
    <section className="assumptions-card">
      <div className="assumptions-head">
        <Info size={17} aria-hidden="true" />
        <h3>{t('assumptionsTitle')}</h3>
      </div>
      <div className="formula-block">
        <span className="mini-label">{t('formulaLabel')}</span>
        <code>{t('formulaText')}</code>
      </div>
      <p>{t('assumptionDistance', { factor, speed })}</p>
      <p>{t('assumptionTransport', { rate: trimNumber(rate, 2) })}</p>
      {searchRadius ? <p>{t('assumptionRadius', { radius: trimNumber(searchRadius, 0) })}</p> : null}
      <p>{t('assumptionNote')}</p>
      <p className={`demo-note ${live ? 'is-live' : ''}`}>
        {live ? t('liveDisclaimer', { date }) : t('demoNote', { date })}
      </p>
    </section>
  );
}
