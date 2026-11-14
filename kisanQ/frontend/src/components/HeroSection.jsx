import React from 'react';
import { CalendarCheck, Compass, CheckCircle2 } from 'lucide-react';

export default function HeroSection({ t, onBookClick, onTrackClick, lang }) {
  return (
    <section className="relative bg-[#164522] text-[#FAF8F1] overflow-hidden border-b border-[#2E7D32]">
      {/* Background Image with Warm Agricultural Tone & Spacious Layout */}
      <div className="absolute inset-0 z-0">
        <img
          src="/images/hero_farmer.webp"
          alt={lang === 'hi' ? "खेत में खड़ा भारतीय किसान, प्राकृतिक प्रकाश में" : "Indian farmer standing in lush crop field under natural sunlight"}
          fetchpriority="high"
          className="w-full h-full object-cover object-center photo-warm-tone opacity-35 sm:opacity-40"
        />
        <div className="absolute inset-0 bg-gradient-to-r from-[#164522] via-[#164522]/90 to-transparent sm:to-[#164522]/40"></div>
      </div>

      <div className="relative z-10 max-w-7xl mx-auto px-4 sm:px-8 py-10 sm:py-16 lg:py-20 flex flex-col md:flex-row items-center justify-between gap-8">
        {/* Left Column: Hero Text and CTAs */}
        <div className="max-w-2xl space-y-5">
          <div className="inline-flex items-center gap-2 bg-[#2E7D32]/80 border border-[#6FA83A]/60 px-3 py-1 rounded-full text-xs font-semibold text-[#EEF4E6] shadow-sm">
            <span className="w-2 h-2 rounded-full bg-[#E0A526] animate-pulse"></span>
            <span>{lang === 'hi' ? 'रबी विपणन 2025-26 स्लॉट बुकिंग प्रारंभ' : 'Rabi Marketing 2025-26 Booking Active'}</span>
          </div>

          <h1 className="text-3xl sm:text-5xl lg:text-5xl font-extrabold font-serif text-white tracking-tight leading-tight">
            {t.heroTitle}
          </h1>

          <p className="text-sm sm:text-base text-[#FAF8F1]/90 leading-relaxed font-normal max-w-xl">
            {t.heroSubtitle}
          </p>

          {/* Quick trust metrics */}
          <div className="flex flex-wrap gap-4 pt-1 text-xs text-[#EEF4E6]">
            <div className="flex items-center gap-1.5">
              <CheckCircle2 className="w-4 h-4 text-[#E0A526]" />
              <span>{lang === 'hi' ? 'शून्य डबल-बुकिंग गारंटी' : 'Zero Double Booking'}</span>
            </div>
            <div className="flex items-center gap-1.5">
              <CheckCircle2 className="w-4 h-4 text-[#E0A526]" />
              <span>{lang === 'hi' ? 'लाइव EWMA कतार समय' : 'Live EWMA Wait Times'}</span>
            </div>
            <div className="flex items-center gap-1.5">
              <CheckCircle2 className="w-4 h-4 text-[#E0A526]" />
              <span>{lang === 'hi' ? 'SMS व IVR सुविधा' : 'SMS & IVR Access'}</span>
            </div>
          </div>

          {/* CTAs */}
          <div className="flex flex-col sm:flex-row gap-3 pt-2">
            <button
              onClick={onBookClick}
              className="flex items-center justify-center gap-2 bg-[#E0A526] hover:bg-[#C8911C] text-[#1B1F1A] font-bold text-base px-6 py-3 rounded shadow-md transition-all active:scale-[0.99]"
            >
              <CalendarCheck className="w-5 h-5" />
              <span>{t.heroBtnBook}</span>
            </button>

            <button
              onClick={onTrackClick}
              className="flex items-center justify-center gap-2 bg-[#FAF8F1] hover:bg-[#EEF4E6] text-[#1F5D2E] font-bold text-base px-6 py-3 rounded border-2 border-white transition-all shadow-md active:scale-[0.99]"
            >
              <Compass className="w-5 h-5" />
              <span>{t.heroBtnTrack}</span>
            </button>
          </div>
        </div>

        {/* Right Column: Mini Live Mandi Gate Card */}
        <div className="w-full md:w-80 bg-[#FAF8F1] text-[#1B1F1A] rounded p-4 border border-[#B8C7AD] shadow-lg text-xs space-y-3">
          <div className="flex justify-between items-center border-b border-[#D9E2D2] pb-2">
            <span className="font-bold text-[#1F5D2E] text-sm">
              {lang === 'hi' ? 'लाइव गेट मॉनिटर' : 'Live Mandi Gate Status'}
            </span>
            <span className="inline-flex items-center gap-1 bg-[#2E7D32] text-white px-2 py-0.5 rounded text-[10px] font-bold">
              <span className="w-1.5 h-1.5 rounded-full bg-[#E0A526]"></span>
              LIVE
            </span>
          </div>

          <div className="space-y-2">
            <div className="flex justify-between items-center bg-[#EEF4E6] p-2 rounded">
              <span className="text-[#5C6558]">{lang === 'hi' ? 'वर्तमान टोकन' : 'Current Serving'}</span>
              <span className="font-extrabold text-[#1F5D2E] text-sm font-mono">KQ-IND-26-1042</span>
            </div>
            <div className="flex justify-between items-center bg-[#FAF8F1] p-2 rounded border border-[#D9E2D2]">
              <span className="text-[#5C6558]">{lang === 'hi' ? 'औसत सेवा समय' : 'Avg Service (EWMA)'}</span>
              <span className="font-bold text-[#1B1F1A]">16.4 {lang === 'hi' ? 'मिनट' : 'mins'}</span>
            </div>
            <div className="flex justify-between items-center bg-[#FAF8F1] p-2 rounded border border-[#D9E2D2]">
              <span className="text-[#5C6558]">{lang === 'hi' ? 'कतार में प्रतीक्षारत' : 'Queue Depth'}</span>
              <span className="font-bold text-[#E0A526] text-sm">18 {lang === 'hi' ? 'किसान' : 'Farmers'}</span>
            </div>
          </div>

          <p className="text-[10px] text-[#5C6558] text-center pt-1 border-t border-[#D9E2D2]">
            {lang === 'hi' ? 'इंदौर केंद्रीय कृषि उपज उपार्जन मंडी' : 'Indore Central Procurement Mandi'}
          </p>
        </div>
      </div>
    </section>
  );
}
