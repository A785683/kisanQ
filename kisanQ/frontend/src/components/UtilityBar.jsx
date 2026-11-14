import React from 'react';
import { Phone, Mail, Volume2, Type, Globe } from 'lucide-react';

export default function UtilityBar({ lang, setLang, fontSize, setFontSize, t }) {
  const handleTextSize = (scale) => {
    setFontSize(scale);
    document.documentElement.style.setProperty('--font-scale', scale);
  };

  return (
    <div className="w-full">
      {/* 3px National Tricolor Strip */}
      <div className="h-[3px] w-full flex">
        <div className="h-full w-1/3 bg-[#FF9933]"></div>
        <div className="h-full w-1/3 bg-white"></div>
        <div className="h-full w-1/3 bg-[#138808]"></div>
      </div>

      {/* GeM-CPPP Top Utility Bar */}
      <div className="bg-[#164522] text-[#FAF8F1] text-xs py-1.5 px-4 sm:px-8 border-b border-[#2E7D32]">
        <div className="max-w-7xl mx-auto flex flex-wrap justify-between items-center gap-2">
          {/* Left: Skip to main & Helplines */}
          <div className="flex items-center space-x-3 sm:space-x-4">
            <a href="#main-content" className="sr-only focus:not-sr-only focus:bg-[#E0A526] focus:text-[#1B1F1A] focus:px-2 focus:py-0.5 rounded font-semibold">
              {t.skipToMain}
            </a>
            <span className="flex items-center gap-1">
              <Phone className="w-3.5 h-3.5 text-[#E0A526]" />
              <span className="hidden md:inline">{t.helpline}</span>
              <span className="md:hidden font-bold">1800-180-1551</span>
            </span>
            <span className="hidden lg:flex items-center gap-1 opacity-80">
              <Mail className="w-3.5 h-3.5 text-[#E0A526]" />
              <span>{t.email}</span>
            </span>
          </div>

          {/* Right: Screen Reader, Text Resizing, Language Toggle */}
          <div className="flex items-center space-x-3 sm:space-x-4">
            <button 
              onClick={() => alert(lang === 'hi' ? 'स्क्रीन रीडर सहायता सक्रिय है।' : 'Screen reader accessibility mode active.')}
              className="hidden sm:flex items-center gap-1 hover:text-[#E0A526] transition-colors"
              title={t.screenReader}
              aria-label={t.screenReader}
            >
              <Volume2 className="w-3.5 h-3.5" />
              <span className="hidden lg:inline">{t.screenReader}</span>
            </button>

            {/* Text Resizer */}
            <div className="flex items-center bg-[#1F5D2E] rounded border border-[#2E7D32] px-1 py-0.5 space-x-1" aria-label="Text Size Adjustment">
              <button 
                onClick={() => handleTextSize(0.9)} 
                className={`px-1 rounded text-[11px] font-bold ${fontSize === 0.9 ? 'bg-[#E0A526] text-[#1B1F1A]' : 'hover:text-[#E0A526]'}`}
                title="Decrease Font Size"
              >
                A-
              </button>
              <button 
                onClick={() => handleTextSize(1.0)} 
                className={`px-1 rounded text-[12px] font-bold ${fontSize === 1.0 ? 'bg-[#E0A526] text-[#1B1F1A]' : 'hover:text-[#E0A526]'}`}
                title="Default Font Size"
              >
                A
              </button>
              <button 
                onClick={() => handleTextSize(1.15)} 
                className={`px-1 rounded text-[13px] font-bold ${fontSize === 1.15 ? 'bg-[#E0A526] text-[#1B1F1A]' : 'hover:text-[#E0A526]'}`}
                title="Increase Font Size"
              >
                A+
              </button>
            </div>

            {/* Hindi / English Toggle */}
            <button
              onClick={() => setLang(lang === 'hi' ? 'en' : 'hi')}
              className="flex items-center gap-1.5 bg-[#E0A526] text-[#1B1F1A] font-bold px-2.5 py-0.5 rounded shadow-sm hover:bg-[#C8911C] transition-colors text-xs"
              aria-label="Switch Language"
            >
              <Globe className="w-3.5 h-3.5" />
              <span>{t.langToggle}</span>
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
