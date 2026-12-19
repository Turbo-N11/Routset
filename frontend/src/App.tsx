import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { ArrowDown } from 'lucide-react';
import { Header } from './components/Header';
import { CapturePanel } from './components/CapturePanel';
import { Assumptions, EmptyState, Results } from './components/Results';
import { RequestError, fetchAdvice, fetchMeta, parseQuickCapture, toQuintals } from './lib/api';
import { LOCALES, translator } from './lib/i18n';
import { useSpeech } from './lib/speech';
import { formatPriceDate, mandiName, trimNumber } from './lib/format';
import type {
  AdviceResponse,
  Crop,
  Language,
  MetaResponse,
  ParseResponse,
  QuantityUnit,
  Ranking,
} from './types';

interface AdviceRequest {
  crop: Crop;
  quantity_quintals: number;
  village: string;
  transport_rate: number;
  language: Language;
}

interface UiError {
  message: string;
  suggestions: string[];
}

function readStoredLanguage(): Language {
  try {
    const stored = window.localStorage.getItem('routset.language');
    if (stored === 'en' || stored === 'hi' || stored === 'mr') return stored;
  } catch {
    // Storage can be unavailable in private contexts.
  }
  return 'en';
}

function readStoredReadAloud(): boolean {
  try {
    const stored = window.localStorage.getItem('routset.readAloud');
    if (stored === 'off') return false;
  } catch {
    // ignore
  }
  return true;
}

export default function App() {
  const [language, setLanguage] = useState<Language>(readStoredLanguage);
  const [readAloud, setReadAloud] = useState<boolean>(readStoredReadAloud);
  const [meta, setMeta] = useState<MetaResponse | null>(null);

  const [quickText, setQuickText] = useState('');
  const [quickDirty, setQuickDirty] = useState(false);
  const [crop, setCrop] = useState<Crop | ''>('');
  const [quantity, setQuantity] = useState('');
  const [unit, setUnit] = useState<QuantityUnit>('quintal');
  const [village, setVillage] = useState('');
  const [transportRate, setTransportRate] = useState('1.5');

  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<UiError | null>(null);
  const [advice, setAdvice] = useState<AdviceResponse | null>(null);

  const [listening, setListening] = useState(false);
  const [voiceNotice, setVoiceNotice] = useState<string | null>(null);

  const t = useMemo(() => translator(language), [language]);
  const {
    speaking,
    activeSpeech,
    failed: speechFailed,
    speakText,
    stopSpeaking,
  } = useSpeech();

  const readAloudRef = useRef(readAloud);
  readAloudRef.current = readAloud;
  const languageRef = useRef(language);
  languageRef.current = language;

  const recognitionRef = useRef<any>(null);
  const lastRequestRef = useRef<AdviceRequest | null>(null);

  // Server-generated audio works in browsers without Web Speech synthesis.
  const speechAvailable = typeof window !== 'undefined';
  const voiceSupported =
    typeof window !== 'undefined' &&
    Boolean((window as any).SpeechRecognition || (window as any).webkitSpeechRecognition);

  useEffect(() => {
    let cancelled = false;
    fetchMeta()
      .then((data) => {
        if (cancelled) return;
        setMeta(data);
        setTransportRate((current) => (current === '1.5' ? String(data.defaults.transport_rate) : current));
      })
      .catch(() => {
        if (cancelled) return;
        setError({ message: translator(languageRef.current)('serverDown'), suggestions: [] });
      });
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    document.documentElement.lang = language;
  }, [language]);

  useEffect(() => {
    return () => {
      if (recognitionRef.current) {
        try {
          recognitionRef.current.abort();
        } catch {
          // ignore
        }
      }
    };
  }, []);

  const applyError = useCallback(
    (err: unknown) => {
      const translatorForLang = translator(languageRef.current);
      if (err instanceof RequestError) {
        if (err.message.includes('Cannot reach')) {
          setError({ message: translatorForLang('serverDown'), suggestions: [] });
        } else if (err.suggestions.length > 0) {
          setError({ message: translatorForLang('villageUnknown'), suggestions: err.suggestions });
        } else {
          setError({ message: err.message, suggestions: [] });
        }
      } else {
        setError({ message: translatorForLang('errorGeneric'), suggestions: [] });
      }
    },
    [],
  );

  const applyParse = useCallback((parsed: ParseResponse) => {
    setCrop(parsed.crop ?? '');
    setQuantity(
      parsed.quantity_original !== null && parsed.quantity_original !== undefined
        ? String(parsed.quantity_original)
        : parsed.quantity_quintals !== null && parsed.quantity_quintals !== undefined
          ? String(parsed.quantity_quintals)
          : '',
    );
    setUnit(parsed.unit ?? 'quintal');
    setVillage(parsed.village ?? '');
  }, []);

  const resolveRate = useCallback(
    (): number => {
      const parsed = Number(transportRate);
      if (Number.isFinite(parsed) && parsed >= 0) return parsed;
      return meta?.defaults.transport_rate ?? 1.5;
    },
    [transportRate, meta],
  );

  const finishAdvice = useCallback(
    (result: AdviceResponse, request: AdviceRequest, autoSpeak: boolean) => {
      setAdvice(result);
      lastRequestRef.current = request;
      if (autoSpeak && readAloudRef.current) {
        speakText(result.speech_text, result.request.language, 'summary');
      }
    },
    [speakText],
  );

  const parseAndAdvise = useCallback(
    async (text: string) => {
      stopSpeaking();
      setSubmitting(true);
      setError(null);
      setVoiceNotice(null);
      try {
        const parsed = await parseQuickCapture(text, languageRef.current);
        applyParse(parsed);
        setQuickDirty(false);

        const missing =
          !parsed.crop ||
          parsed.quantity_quintals === null ||
          parsed.quantity_quintals === undefined ||
          parsed.quantity_quintals <= 0 ||
          !parsed.village;
        if (missing) {
          setError({ message: translator(languageRef.current)('errorMissing'), suggestions: [] });
          return;
        }

        const request: AdviceRequest = {
          crop: parsed.crop as Crop,
          quantity_quintals: parsed.quantity_quintals as number,
          village: parsed.village as string,
          transport_rate: resolveRate(),
          language: languageRef.current,
        };
        const result = await fetchAdvice(request);
        finishAdvice(result, request, true);
      } catch (err) {
        applyError(err);
      } finally {
        setSubmitting(false);
      }
    },
    [applyError, applyParse, finishAdvice, resolveRate, stopSpeaking],
  );

  const submitFromForm = useCallback(async () => {
    setError(null);
    setVoiceNotice(null);
    const qty = Number(quantity);
    if (!crop || !quantity.trim() || !village.trim()) {
      setError({ message: t('errorMissing'), suggestions: [] });
      return;
    }
    if (!Number.isFinite(qty) || qty <= 0) {
      setError({ message: t('quantityUnitError'), suggestions: [] });
      return;
    }
    const request: AdviceRequest = {
      crop,
      quantity_quintals: toQuintals(qty, unit),
      village: village.trim(),
      transport_rate: resolveRate(),
      language,
    };
    stopSpeaking();
    setSubmitting(true);
    try {
      const result = await fetchAdvice(request);
      finishAdvice(result, request, true);
    } catch (err) {
      applyError(err);
    } finally {
      setSubmitting(false);
    }
  }, [applyError, crop, finishAdvice, language, quantity, resolveRate, stopSpeaking, t, unit, village]);

  const handleSubmit = useCallback(() => {
    if (submitting) return;
    if (quickText.trim() && quickDirty) {
      void parseAndAdvise(quickText.trim());
    } else {
      void submitFromForm();
    }
  }, [parseAndAdvise, quickDirty, quickText, submitFromForm, submitting]);

  const handleQuickChange = useCallback((value: string) => {
    setQuickText(value);
    setQuickDirty(true);
    setError(null);
    setVoiceNotice(null);
  }, []);

  const markFormEdited = useCallback(() => {
    setQuickDirty(false);
    setError(null);
  }, []);

  const handleCropChange = useCallback(
    (value: Crop) => {
      markFormEdited();
      setCrop(value);
    },
    [markFormEdited],
  );

  const handleQuantityChange = useCallback(
    (value: string) => {
      markFormEdited();
      setQuantity(value);
    },
    [markFormEdited],
  );

  const handleUnitChange = useCallback(
    (value: QuantityUnit) => {
      markFormEdited();
      setUnit(value);
    },
    [markFormEdited],
  );

  const handleVillageChange = useCallback(
    (value: string) => {
      markFormEdited();
      setVillage(value);
    },
    [markFormEdited],
  );

  const handleTransportRateChange = useCallback((value: string) => {
    setTransportRate(value);
  }, []);

  const handlePickSuggestion = useCallback((name: string) => {
    setVillage(name);
    setQuickDirty(false);
    setError(null);
  }, []);

  const toggleMic = useCallback(() => {
    if (!voiceSupported) return;
    if (listening) {
      try {
        recognitionRef.current?.stop();
      } catch {
        // ignore
      }
      return;
    }
    stopSpeaking();
    setError(null);
    setVoiceNotice(null);

    const SpeechRecognitionCtor =
      (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
    const recognition = new SpeechRecognitionCtor();
    recognition.lang = LOCALES[languageRef.current];
    recognition.interimResults = true;
    recognition.continuous = false;
    recognition.maxAlternatives = 1;

    let finalText = '';
    let latestText = '';
    let hadError = false;

    recognition.onstart = () => {
      setListening(true);
    };
    recognition.onresult = (event: any) => {
      let interim = '';
      let final = '';
      for (let i = event.resultIndex; i < event.results.length; i += 1) {
        const result = event.results[i];
        const transcript = result[0]?.transcript ?? '';
        if (result.isFinal) final += transcript;
        else interim += transcript;
      }
      if (final) finalText += final;
      latestText = `${finalText}${interim}`.trim();
      if (latestText) {
        setQuickText(latestText);
        setQuickDirty(true);
      }
    };
    recognition.onerror = (event: any) => {
      hadError = true;
      setListening(false);
      recognitionRef.current = null;
      const code = event?.error;
      if (code === 'not-allowed' || code === 'service-not-allowed') {
        setVoiceNotice(translator(languageRef.current)('micPermission'));
      } else if (code !== 'aborted') {
        setVoiceNotice(translator(languageRef.current)('micError'));
      }
    };
    recognition.onend = () => {
      setListening(false);
      recognitionRef.current = null;
      if (!hadError) {
        const text = (finalText || latestText).trim();
        if (text) void parseAndAdvise(text);
      }
    };

    recognitionRef.current = recognition;
    try {
      recognition.start();
    } catch {
      recognitionRef.current = null;
      setListening(false);
      setVoiceNotice(t('micError'));
    }
  }, [listening, parseAndAdvise, stopSpeaking, t, voiceSupported]);

  const handleLanguageChange = useCallback(
    (next: Language) => {
      if (next === language) return;
      if (recognitionRef.current) {
        try {
          recognitionRef.current.abort();
        } catch {
          // ignore
        }
        recognitionRef.current = null;
        setListening(false);
      }
      stopSpeaking();
      setLanguage(next);
      setVoiceNotice(null);
      setError(null);
      try {
        window.localStorage.setItem('routset.language', next);
      } catch {
        // ignore
      }
    },
    [language, stopSpeaking],
  );

  useEffect(() => {
    const last = lastRequestRef.current;
    if (!last) return;
    if (advice && advice.request.language === language) return;
    let cancelled = false;
    fetchAdvice({ ...last, language })
      .then((result) => {
        if (!cancelled) setAdvice(result);
      })
      .catch(() => {
        // Keep the previous-language result if the refresh fails.
      });
    return () => {
      cancelled = true;
    };
    // Refetch when the interface language changes so spoken answers follow.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [language]);

  const handleToggleReadAloud = useCallback(() => {
    const next = !readAloudRef.current;
    readAloudRef.current = next;
    setReadAloud(next);
    if (!next) stopSpeaking();
    try {
      window.localStorage.setItem('routset.readAloud', next ? 'on' : 'off');
    } catch {
      // ignore
    }
  }, [stopSpeaking]);

  const handleReadSummary = useCallback(() => {
    if (!advice) return;
    speakText(advice.speech_text, advice.request.language, 'summary');
  }, [advice, speakText]);

  const handleReadCard = useCallback(
    (ranking: Ranking) => {
      if (!advice) return;
      const cardText = t('cardSpeech', {
        mandi: mandiName(ranking, language),
        net: Math.round(ranking.net_per_q),
        total: Math.round(ranking.net_total),
        qty: trimNumber(advice.request.quantity_quintals, 2),
        price: Math.round(ranking.price_modal_per_q),
        spoilage: trimNumber(ranking.spoilage_pct, 2),
        transport: Math.round(ranking.transport_per_q),
        charges: Math.round(ranking.charges_per_q),
      });
      speakText(cardText, language, ranking.mandi_id);
    },
    [advice, language, speakText, t],
  );

  const mandiCount = meta?.mandi_count ?? meta?.mandis.length ?? 15;
  const villageCount = meta?.villages.length ?? 41;
  const cropCount = meta ? Object.keys(meta.crops).length : 3;
  const priceDate = formatPriceDate(meta?.price_date ?? '2026-12-14', language);

  return (
    <div className="app-shell">
      <Header
        language={language}
        onLanguageChange={handleLanguageChange}
        readAloud={readAloud}
        onToggleReadAloud={handleToggleReadAloud}
        speechAvailable={speechAvailable}
      />

      <main className="page">
        <section className="hero">
          <div className="hero-copy">
            <p className="eyebrow">{t('heroEyebrow')}</p>
            <h1>
              <span>{t('heroTitleA')}</span>{' '}
              <em className="hero-em">{t('heroTitleEm')}</em>
            </h1>
            <p className="hero-sub">{t('heroSub')}</p>
          </div>

          <aside className="snapshot-card" aria-label={t('snapshotLabel')}>
            <div className="snapshot-head">
              <span className="snapshot-label">{t('snapshotLabel')}</span>
              <span className={`demo-chip ${meta?.live ? 'is-live' : ''}`}>
                {meta?.live ? t('liveChip') : t('demoChip')}
              </span>
            </div>
            <div className="snapshot-grid">
              <div>
                <strong>{mandiCount}</strong>
                <span>{t('snapshotMandis')}</span>
              </div>
              <div>
                <strong>{villageCount}</strong>
                <span>{t('snapshotVillages')}</span>
              </div>
              <div>
                <strong>{cropCount}</strong>
                <span>{t('snapshotCrops')}</span>
              </div>
            </div>
            <div className="snapshot-foot">
              <span>
                {t('snapshotDate')}: <b>{priceDate}</b>
              </span>
              <span>{meta?.live ? t('liveNote') : t('snapshotNote')}</span>
            </div>
          </aside>
        </section>

        <section className="workspace">
          <div className="capture-column">
            <CapturePanel
              language={language}
              meta={meta}
              quickText={quickText}
              crop={crop}
              quantity={quantity}
              unit={unit}
              village={village}
              transportRate={transportRate}
              submitting={submitting}
              listening={listening}
              voiceSupported={voiceSupported}
              voiceNotice={voiceNotice}
              error={error}
              onQuickChange={handleQuickChange}
              onQuickSubmit={handleSubmit}
              onCropChange={handleCropChange}
              onQuantityChange={handleQuantityChange}
              onUnitChange={handleUnitChange}
              onVillageChange={handleVillageChange}
              onTransportRateChange={handleTransportRateChange}
              onPickSuggestion={handlePickSuggestion}
              onToggleMic={toggleMic}
              onSubmit={handleSubmit}
            />
          </div>

          <div className="results-column">
            {advice ? (
              <Results
                language={language}
                advice={advice}
                speaking={speaking}
                activeSpeech={activeSpeech}
                speechNotice={speechFailed ? t('speechError') : null}
                onReadSummary={handleReadSummary}
                onReadCard={handleReadCard}
                onStopSpeaking={stopSpeaking}
              />
            ) : (
              <EmptyState language={language} />
            )}
            <Assumptions language={language} advice={advice} meta={meta} />
          </div>
        </section>

        <footer className="site-footer">
          <span>{t('footer')}</span>
          <a href="#capture" className="back-to-top">
            <ArrowDown size={14} style={{ transform: 'rotate(180deg)' }} aria-hidden="true" />
            {t('captureStep')}
          </a>
        </footer>
      </main>
    </div>
  );
}
