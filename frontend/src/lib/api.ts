import type {
  AdviceResponse,
  Crop,
  Language,
  MetaResponse,
  ParseResponse,
  QuantityUnit,
} from '../types';

export class RequestError extends Error {
  suggestions: string[];

  constructor(message: string, suggestions: string[] = []) {
    super(message);
    this.name = 'RequestError';
    this.suggestions = suggestions;
  }
}

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(path, options);
  } catch {
    throw new RequestError('Cannot reach the Routset server. Is the backend running?');
  }

  let data: unknown = null;
  try {
    data = await response.json();
  } catch {
    data = null;
  }

  if (!response.ok) {
    const body = data as { detail?: unknown; suggestions?: string[] } | null;
    const detail = body?.detail;
    if (typeof detail === 'string') {
      throw new RequestError(detail, body?.suggestions ?? []);
    }
    if (detail && typeof detail === 'object') {
      const nested = detail as { detail?: unknown; suggestions?: string[] };
      const message = typeof nested.detail === 'string' ? nested.detail : 'Something went wrong.';
      throw new RequestError(message, nested.suggestions ?? body?.suggestions ?? []);
    }
    throw new RequestError('Something went wrong. Please try again.');
  }

  return data as T;
}

export function fetchMeta(): Promise<MetaResponse> {
  return request<MetaResponse>('/api/meta');
}

export function parseQuickCapture(text: string, language: Language): Promise<ParseResponse> {
  return request<ParseResponse>('/api/parse', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ text, language }),
  });
}

export function fetchAdvice(input: {
  crop: Crop;
  quantity_quintals: number;
  village: string;
  transport_rate: number;
  language: Language;
}): Promise<AdviceResponse> {
  return request<AdviceResponse>('/api/advise', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(input),
  });
}

export async function fetchSpeech(
  text: string,
  language: Language,
  signal?: AbortSignal,
): Promise<Blob> {
  let response: Response;
  try {
    response = await fetch('/api/speech', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text, language }),
      signal,
    });
  } catch (error) {
    if (signal?.aborted) throw error;
    throw new RequestError('Speech audio is unavailable.');
  }
  if (!response.ok) throw new RequestError('Speech audio is unavailable.');
  return response.blob();
}

export function toQuintals(value: number, unit: QuantityUnit): number {
  if (unit === 'kg') return value / 100;
  if (unit === 'tonne') return value * 10;
  return value;
}
