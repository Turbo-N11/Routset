import type { CSSProperties, FormEvent, KeyboardEvent } from 'react';
import { ArrowRight, Check, Loader2, Mic, Sparkles, Square } from 'lucide-react';
import type { Crop, CropInfo, Language, MetaResponse, QuantityUnit } from '../types';
import { translator } from '../lib/i18n';
import { cropName, villageName } from '../lib/format';

const FALLBACK_CROPS: Record<Crop, CropInfo> = {
  tomato: { en: 'Tomato', hi: 'टमाटर', mr: 'टोमॅटो', color: '#D9483B' },
  onion: { en: 'Onion', hi: 'प्याज', mr: 'कांदा', color: '#7A4E8C' },
  potato: { en: 'Potato', hi: 'आलू', mr: 'बटाटा', color: '#B98536' },
};

const CROP_ORDER: Crop[] = ['tomato', 'onion', 'potato'];
const UNITS: QuantityUnit[] = ['quintal', 'kg', 'tonne'];

interface CapturePanelProps {
  language: Language;
  meta: MetaResponse | null;
  quickText: string;
  crop: Crop | '';
  quantity: string;
  unit: QuantityUnit;
  village: string;
  transportRate: string;
  submitting: boolean;
  listening: boolean;
  voiceSupported: boolean;
  voiceNotice: string | null;
  error: { message: string; suggestions: string[] } | null;
  onQuickChange: (value: string) => void;
  onQuickSubmit: () => void;
  onCropChange: (crop: Crop) => void;
  onQuantityChange: (value: string) => void;
  onUnitChange: (unit: QuantityUnit) => void;
  onVillageChange: (value: string) => void;
  onTransportRateChange: (value: string) => void;
  onPickSuggestion: (name: string) => void;
  onToggleMic: () => void;
  onSubmit: () => void;
}

export function CapturePanel({
  language,
  meta,
  quickText,
  crop,
  quantity,
  unit,
  village,
  transportRate,
  submitting,
  listening,
  voiceSupported,
  voiceNotice,
  error,
  onQuickChange,
  onQuickSubmit,
  onCropChange,
  onQuantityChange,
  onUnitChange,
  onVillageChange,
  onTransportRateChange,
  onPickSuggestion,
  onToggleMic,
  onSubmit,
}: CapturePanelProps) {
  const t = translator(language);
  const crops = meta?.crops ?? FALLBACK_CROPS;
  const examples = [t('example1'), t('example2'), t('example3')];
  const unitLabels: Record<QuantityUnit, string> = {
    quintal: t('unitQuintals'),
    kg: t('unitKg'),
    tonne: t('unitTonne'),
  };

  const handleQuickKeyDown = (event: KeyboardEvent<HTMLTextAreaElement>) => {
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault();
      if (!submitting) onQuickSubmit();
    }
  };

  const handleFormSubmit = (event: FormEvent) => {
    event.preventDefault();
    if (!submitting) onSubmit();
  };

  return (
    <aside className="capture" id="capture">
      <div className="capture-board">
        <div className="board-topline">
          <span className="step-chip">{t('captureStep')}</span>
          <span className="board-signal" aria-hidden="true">
            <i />
            <i />
            <i />
            <i />
          </span>
        </div>
        <h2 className="board-title">{t('captureTitle')}</h2>
        <p className="board-help">{t('captureHelp')}</p>

        <label className="quick-label" htmlFor="quick-capture">
          {t('quickLabel')}
        </label>
        <textarea
          id="quick-capture"
          className="quick-input"
          value={quickText}
          onChange={(event) => onQuickChange(event.target.value)}
          onKeyDown={handleQuickKeyDown}
          placeholder={t('quickPlaceholder')}
          rows={2}
          autoComplete="off"
          spellCheck={false}
          enterKeyHint="send"
        />

        <div className="example-row">
          <span className="example-label">
            <Sparkles size={13} aria-hidden="true" />
            {t('quickExamples')}
          </span>
          <div className="example-chips">
            {examples.map((example) => (
              <button
                key={example}
                type="button"
                className="example-chip"
                onClick={() => onQuickChange(example)}
              >
                {example}
              </button>
            ))}
          </div>
        </div>

        <div className="voice-row">
          <button
            type="button"
            className={`mic-button ${listening ? 'is-listening' : ''}`}
            onClick={onToggleMic}
            disabled={!voiceSupported}
            aria-pressed={listening}
          >
            {listening ? <Square size={17} fill="currentColor" /> : <Mic size={19} />}
            <span>{listening ? t('micStop') : t('micIdle')}</span>
          </button>
          <p className="voice-status" aria-live="polite">
            {!voiceSupported
              ? t('micUnsupported')
              : listening
                ? t('micListening')
                : voiceNotice ?? t('captureHelp')}
          </p>
        </div>
      </div>

      <div className="capture-perforation" aria-hidden="true" />

      <form className="capture-form" onSubmit={handleFormSubmit}>
        <div className="paper-heading">
          <span className="step-chip step-chip-light">{t('confirmStep')}</span>
          <h3>{t('confirmTitle')}</h3>
          <p>{t('confirmHelp')}</p>
        </div>

        <fieldset className="field crop-field">
          <legend>{t('cropLabel')}</legend>
          <div className="crop-options">
            {CROP_ORDER.map((item) => {
              const selected = crop === item;
              return (
                <button
                  key={item}
                  type="button"
                  className={`crop-option ${selected ? 'is-selected' : ''}`}
                  style={{ '--crop-color': crops[item].color } as CSSProperties}
                  aria-pressed={selected}
                  onClick={() => onCropChange(item)}
                >
                  <span className="crop-dot" aria-hidden="true" />
                  {cropName(item, language, crops)}
                  {selected && <Check size={15} aria-hidden="true" />}
                </button>
              );
            })}
          </div>
        </fieldset>

        <div className="form-grid">
          <label className="field">
            <span className="field-label">{t('quantityLabel')}</span>
            <div className="quantity-control">
              <input
                type="number"
                inputMode="decimal"
                min="0"
                step="any"
                value={quantity}
                onChange={(event) => onQuantityChange(event.target.value)}
                placeholder="2"
                aria-label={t('quantityLabel')}
                enterKeyHint="next"
              />
              <select
                value={unit}
                onChange={(event) => onUnitChange(event.target.value as QuantityUnit)}
                aria-label={t('unitLabel')}
              >
                {UNITS.map((item) => (
                  <option key={item} value={item}>
                    {unitLabels[item]}
                  </option>
                ))}
              </select>
            </div>
          </label>

          <label className="field">
            <span className="field-label">{t('villageLabel')}</span>
            <input
              type="text"
              value={village}
              onChange={(event) => onVillageChange(event.target.value)}
              placeholder={t('villagePlaceholder')}
              list="village-options"
              autoComplete="off"
              aria-label={t('villageLabel')}
              enterKeyHint="search"
            />
            <datalist id="village-options">
              {(meta?.villages ?? []).map((item) => (
                <option key={item.id} value={villageName(item, language)} />
              ))}
            </datalist>
          </label>
        </div>

        <details className="assumptions-edit">
          <summary>{t('detailsSummary')}</summary>
          <div className="assumption-body">
            <label className="field">
              <span className="field-label">{t('transportLabel')}</span>
              <input
                type="number"
                inputMode="decimal"
                min="0"
                step="0.1"
                value={transportRate}
                onChange={(event) => onTransportRateChange(event.target.value)}
              />
              <span className="field-hint">{t('transportHint')}</span>
            </label>
          </div>
        </details>

        {error && (
          <div className="form-error" role="alert">
            <p>{error.message}</p>
            {error.suggestions.length > 0 && (
              <div className="suggestion-row">
                <span>{t('errorSuggestions')}</span>
                {error.suggestions.map((suggestion) => (
                  <button
                    key={suggestion}
                    type="button"
                    onClick={() => onPickSuggestion(suggestion)}
                  >
                    {suggestion}
                  </button>
                ))}
              </div>
            )}
          </div>
        )}

        <button type="submit" className="submit-button" disabled={submitting}>
          {submitting ? (
            <Loader2 size={19} className="spin" aria-hidden="true" />
          ) : (
            <ArrowRight size={19} aria-hidden="true" />
          )}
          <span>{submitting ? t('submitting') : t('submit')}</span>
        </button>
      </form>
    </aside>
  );
}
