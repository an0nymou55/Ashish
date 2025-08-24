// src/i18n.ts
import i18n from 'i18next';
import { initReactI18next } from 'react-i18next';
import HttpBackend from 'i18next-http-backend';
import LanguageDetector from 'i18next-browser-languagedetector';

// Initialize i18next with HTTP backend to load /locales/<lng>/translation.json in public
i18n
  .use(HttpBackend)
  .use(LanguageDetector)
  .use(initReactI18next)
  .init({
    fallbackLng: 'en',
    debug: false,
    interpolation: { escapeValue: false },
    backend: {
      // Translation files in public/locales/<lng>/translation.json
      loadPath: '/locales/{{lng}}/translation.json'
    },
    supportedLngs: ['en','ar','hi','zh','yue','vi','pa','tl','ne','el','ja']  
  });

export default i18n;


