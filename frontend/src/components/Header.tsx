import { Volume2, VolumeX } from 'lucide-react';
import type { Language } from '../types';
import { LANGUAGE_LABELS, translator } from '../lib/i18n';

interface HeaderProps {
  language: Language;
  onLanguageChange: (language: Language) => void;
  readAloud: boolean;
  onToggleReadAloud: () => void;
  speechAvailable: boolean;
}

export function Header({
  language,
  onLanguageChange,
  readAloud,
  onToggleReadAloud,
  speechAvailable,
}: HeaderProps) {
  const t = translator(language);

  return (
    <header className="topbar">
      <div className="topbar-inner">
        <div className="brand">
          <svg className="brand-mark" viewBox="0 0 44 44" aria-hidden="true">
            <rect width="44" height="44" rx="13" fill="var(--ink)" />
            <path
              d="M9 30c6-1 7-9 13-9 5 0 6 5 11 4"
              fill="none"
              stroke="var(--marigold)"
              strokeWidth="2.6"
              strokeLinecap="round"
              strokeDasharray="1 6.5"
            />
            <circle cx="9" cy="30" r="4" fill="var(--canvas)" stroke="var(--ink)" strokeWidth="2" />
            <circle cx="33" cy="25" r="5" fill="var(--marigold)" />
          </svg>
          <div className="brand-text">
            <span className="brand-name">Routset</span>
            <span className="brand-tag">{t('brandTag')}</span>
          </div>
        </div>

        <div className="topbar-controls">
          <button
            type="button"
            className={`read-toggle ${readAloud ? 'is-on' : ''}`}
            onClick={onToggleReadAloud}
            disabled={!speechAvailable}
            aria-pressed={readAloud}
            title={speechAvailable ? undefined : 'Speech is not available in this browser'}
          >
            {readAloud ? <Volume2 size={17} /> : <VolumeX size={17} />}
            <span>{t('navRead')}</span>
            <span className="toggle-track" aria-hidden="true">
              <span className="toggle-dot" />
            </span>
          </button>

          <div className="language-switch" role="group" aria-label="Language">
            {LANGUAGE_LABELS.map((item) => (
              <button
                key={item.code}
                type="button"
                className={language === item.code ? 'is-active' : ''}
                aria-pressed={language === item.code}
                onClick={() => onLanguageChange(item.code)}
              >
                {item.label}
              </button>
            ))}
          </div>
        </div>
      </div>
    </header>
  );
}
