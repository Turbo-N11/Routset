import type { Crop, CropInfo, Language, Ranking, VillageInfo } from '../types';

const NUMBER_LOCALE = 'en-IN';

export function formatNumber(value: number, fractionDigits = 0): string {
  return new Intl.NumberFormat(NUMBER_LOCALE, {
    minimumFractionDigits: 0,
    maximumFractionDigits: fractionDigits,
  }).format(value);
}

export function formatINR(value: number, fractionDigits = 0): string {
  return `₹${formatNumber(value, fractionDigits)}`;
}

const MONTHS: Record<Language, string[]> = {
  en: ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'],
  hi: [
    'जनवरी',
    'फरवरी',
    'मार्च',
    'अप्रैल',
    'मई',
    'जून',
    'जुलाई',
    'अगस्त',
    'सितंबर',
    'अक्टूबर',
    'नवंबर',
    'दिसंबर',
  ],
  mr: [
    'जानेवारी',
    'फेब्रुवारी',
    'मार्च',
    'एप्रिल',
    'मे',
    'जून',
    'जुलै',
    'ऑगस्ट',
    'सप्टेंबर',
    'ऑक्टोबर',
    'नोव्हेंबर',
    'डिसेंबर',
  ],
};

export function formatPriceDate(date: string, language: Language): string {
  const match = /^(\d{4})-(\d{2})-(\d{2})$/.exec(date);
  if (!match) return date;
  const year = Number(match[1]);
  const month = Number(match[2]);
  const day = Number(match[3]);
  const monthLabel = MONTHS[language][month - 1];
  if (!monthLabel) return date;
  return `${day} ${monthLabel} ${year}`;
}

export function trimNumber(value: number, fractionDigits = 2): string {
  return new Intl.NumberFormat(NUMBER_LOCALE, {
    minimumFractionDigits: 0,
    maximumFractionDigits: fractionDigits,
  }).format(value);
}

export function cropName(crop: Crop, language: Language, crops?: Record<Crop, CropInfo>): string {
  if (crops?.[crop]?.[language]) return crops[crop][language];
  const fallback: Record<Language, Record<Crop, string>> = {
    en: { tomato: 'Tomato', onion: 'Onion', potato: 'Potato' },
    hi: { tomato: 'टमाटर', onion: 'प्याज', potato: 'आलू' },
    mr: { tomato: 'टोमॅटो', onion: 'कांदा', potato: 'बटाटा' },
  };
  return fallback[language][crop];
}

export function mandiName(ranking: Ranking, language: Language): string {
  if (language === 'hi') return ranking.mandi_name_hi;
  if (language === 'mr') return ranking.mandi_name_mr;
  return ranking.mandi_name;
}

export function mandiDistrict(ranking: Ranking, language: Language): string {
  if (language === 'hi') return ranking.district_hi;
  if (language === 'mr') return ranking.district_mr;
  return ranking.district;
}

export function villageName(village: VillageInfo, language: Language): string {
  if (language === 'hi') return village.name_hi;
  if (language === 'mr') return village.name_mr;
  return village.name;
}
