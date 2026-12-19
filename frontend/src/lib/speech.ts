import { useCallback, useEffect, useRef, useState } from 'react';
import type { Language } from '../types';
import { fetchSpeech } from './api';
import { LOCALES } from './i18n';

const SILENT_WAV =
  'data:audio/wav;base64,UklGRrQBAABXQVZFZm10IBAAAAABAAEAQB8AAEAfAAABAAgAZGF0YZABAACAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICA';

function chooseVoice(voices: SpeechSynthesisVoice[], language: Language) {
  const code = LOCALES[language];
  const prefix = code.slice(0, 2).toLowerCase();
  const exact = voices.find((voice) => voice.lang?.toLowerCase() === code.toLowerCase());
  const sameLanguage = voices.find((voice) => voice.lang?.toLowerCase().startsWith(prefix));
  const relatedVoice =
    language === 'mr'
      ? voices.find((voice) => voice.lang?.toLowerCase().startsWith('hi'))
      : language === 'hi'
        ? voices.find((voice) => voice.lang?.toLowerCase().startsWith('mr'))
        : undefined;
  return exact ?? sameLanguage ?? relatedVoice ?? voices.find((voice) => voice.default) ?? voices[0];
}

export function useSpeech() {
  const [speaking, setSpeaking] = useState(false);
  const [activeSpeech, setActiveSpeech] = useState<string | null>(null);
  const [failed, setFailed] = useState(false);

  const seqRef = useRef(0);
  const audioRef = useRef<HTMLAudioElement | null>(null);
  const audioUrlRef = useRef<string | null>(null);
  const abortRef = useRef<AbortController | null>(null);
  const utteranceRef = useRef<SpeechSynthesisUtterance | null>(null);
  const voicesRef = useRef<SpeechSynthesisVoice[]>([]);

  const getAudio = useCallback(() => {
    if (!audioRef.current) {
      const audio = new Audio();
      audio.preload = 'auto';
      audio.setAttribute('playsinline', 'true');
      audioRef.current = audio;
    }
    return audioRef.current;
  }, []);

  useEffect(() => {
    if (typeof window === 'undefined' || !('speechSynthesis' in window)) return;
    const synth = window.speechSynthesis;
    const loadVoices = () => {
      voicesRef.current = synth.getVoices();
    };
    loadVoices();
    if (typeof synth.addEventListener === 'function') {
      synth.addEventListener('voiceschanged', loadVoices);
      return () => synth.removeEventListener('voiceschanged', loadVoices);
    }
    synth.onvoiceschanged = loadVoices;
    return () => {
      if (synth.onvoiceschanged === loadVoices) synth.onvoiceschanged = null;
    };
  }, []);

  // Browsers (especially iOS Safari and Android Chrome) only allow audio after a
  // user gesture. Unlock one reusable <audio> element on the first interaction.
  useEffect(() => {
    if (typeof window === 'undefined') return;
    let unlocking = false;
    let unlocked = false;

    const removeListeners = () => {
      window.removeEventListener('pointerdown', unlock, true);
      window.removeEventListener('touchstart', unlock, true);
      window.removeEventListener('touchend', unlock, true);
      window.removeEventListener('click', unlock, true);
      window.removeEventListener('keydown', unlock, true);
    };

    const finishUnlock = () => {
      unlocked = true;
      unlocking = false;
      removeListeners();
    };

    function unlock() {
      if (unlocked || unlocking) return;
      unlocking = true;
      const audio = getAudio();
      try {
        audio.src = SILENT_WAV;
        const playback = audio.play();
        if (!playback) {
          audio.pause();
          finishUnlock();
          return;
        }
        playback
          .then(() => {
            if (audio.getAttribute('src') === SILENT_WAV) {
              audio.pause();
              audio.currentTime = 0;
            }
            finishUnlock();
          })
          .catch(() => {
            // Keep listeners registered so a later click/tap can retry.
            unlocking = false;
          });
      } catch {
        unlocking = false;
      }
      if ('speechSynthesis' in window) window.speechSynthesis.getVoices();
    }

    window.addEventListener('pointerdown', unlock, { capture: true, passive: true });
    window.addEventListener('touchstart', unlock, { capture: true, passive: true });
    window.addEventListener('touchend', unlock, { capture: true, passive: true });
    window.addEventListener('click', unlock, { capture: true });
    window.addEventListener('keydown', unlock, { capture: true });
    return removeListeners;
  }, [getAudio]);

  const stopSpeaking = useCallback(() => {
    seqRef.current += 1;
    abortRef.current?.abort();
    abortRef.current = null;

    const audio = audioRef.current;
    if (audio) {
      audio.onended = null;
      audio.onerror = null;
      audio.pause();
      try {
        audio.currentTime = 0;
      } catch {
        // ignore
      }
    }
    if (audioUrlRef.current) {
      URL.revokeObjectURL(audioUrlRef.current);
      audioUrlRef.current = null;
    }
    if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
      window.speechSynthesis.cancel();
      utteranceRef.current = null;
    }
    setSpeaking(false);
    setActiveSpeech(null);
    setFailed(false);
  }, []);

  const finish = useCallback((seq: number) => {
    if (seqRef.current !== seq) return;
    setSpeaking(false);
    setActiveSpeech(null);
  }, []);

  const speakNative = useCallback(
    (text: string, language: Language, speechId: string, seq: number) => {
      if (
        typeof window === 'undefined' ||
        !('speechSynthesis' in window) ||
        typeof window.SpeechSynthesisUtterance === 'undefined'
      ) {
        setSpeaking(false);
        setActiveSpeech(null);
        setFailed(true);
        return;
      }

      const synth = window.speechSynthesis;
      const utterance = new window.SpeechSynthesisUtterance(text);
      const code = LOCALES[language];
      utterance.lang = code;
      utterance.rate = language === 'en' ? 1 : 0.92;
      utterance.pitch = 1;

      const voices = voicesRef.current.length ? voicesRef.current : synth.getVoices();
      if (voices.length) utterance.voice = chooseVoice(voices, language);

      utterance.onend = () => {
        if (utteranceRef.current === utterance) utteranceRef.current = null;
        finish(seq);
      };
      utterance.onerror = () => {
        if (utteranceRef.current === utterance) utteranceRef.current = null;
        if (seqRef.current !== seq) return;
        setSpeaking(false);
        setActiveSpeech(null);
        setFailed(true);
      };

      utteranceRef.current = utterance;
      setSpeaking(true);
      setActiveSpeech(speechId);
      if (synth.paused) synth.resume();
      // Chrome can drop an utterance queued immediately after cancel().
      window.setTimeout(() => {
        if (seqRef.current !== seq) return;
        try {
          synth.speak(utterance);
        } catch {
          if (seqRef.current === seq) {
            setSpeaking(false);
            setActiveSpeech(null);
            setFailed(true);
          }
        }
      }, 60);
    },
    [finish],
  );

  const speakText = useCallback(
    (text: string, language: Language, speechId: string) => {
      const cleaned = text.trim();
      if (!cleaned) return;
      stopSpeaking();
      const seq = seqRef.current + 1;
      seqRef.current = seq;
      setFailed(false);
      setSpeaking(true);
      setActiveSpeech(speechId);

      const controller = new AbortController();
      abortRef.current = controller;

      fetchSpeech(cleaned, language, controller.signal)
        .then((blob) => {
          if (seqRef.current !== seq) return;
          const audio = getAudio();
          const url = URL.createObjectURL(blob);
          if (audioUrlRef.current) URL.revokeObjectURL(audioUrlRef.current);
          audioUrlRef.current = url;

          audio.onended = () => {
            if (seqRef.current === seq) finish(seq);
          };
          audio.onerror = () => {
            if (seqRef.current === seq) speakNative(cleaned, language, speechId, seq);
          };
          audio.src = url;
          const playback = audio.play();
          if (playback) {
            playback.catch(() => {
              if (seqRef.current === seq) speakNative(cleaned, language, speechId, seq);
            });
          }
        })
        .catch((error) => {
          if (error?.name === 'AbortError' || seqRef.current !== seq) return;
          speakNative(cleaned, language, speechId, seq);
        });
    },
    [finish, getAudio, speakNative, stopSpeaking],
  );

  useEffect(() => {
    return () => {
      seqRef.current += 1;
      abortRef.current?.abort();
      const audio = audioRef.current;
      if (audio) {
        audio.pause();
        audio.onended = null;
        audio.onerror = null;
      }
      if (audioUrlRef.current) URL.revokeObjectURL(audioUrlRef.current);
      if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
        window.speechSynthesis.cancel();
      }
    };
  }, []);

  return { speaking, activeSpeech, failed, speakText, stopSpeaking };
}
