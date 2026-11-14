import React from 'react';
import { Phone, Mail, MapPin, Eye, ExternalLink } from 'lucide-react';

export default function Footer({ t, lang, onNavClick }) {
  return (
    <footer className="bg-[#164522] text-[#FAF8F1] pt-12 pb-20 sm:pb-12 border-t-4 border-[#E0A526]">
      <div className="max-w-7xl mx-auto px-4 sm:px-8">
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-8 pb-10 border-b border-[#2E7D32]">
          {/* Col 1: Brand & Ministry Alignment */}
          <div className="space-y-3">
            <div className="flex items-center gap-2">
              <div className="w-8 h-8 rounded bg-white text-[#1F5D2E] font-black flex items-center justify-center text-base border border-[#E0A526]">
                कृQ
              </div>
              <span className="font-serif font-bold text-xl text-white">
                किसान<span className="text-[#E0A526]">Q</span>
              </span>
            </div>
            <p className="text-xs text-[#EEF4E6]/80 leading-relaxed">
              {lang === 'hi' 
                ? 'राष्ट्रीय कृषि उपज स्लॉट उपार्जन एवं पारदर्शी कतार प्रबंधन समाधान। स्मार्ट इंडिया हैकाथॉन 2026 प्रोटोटाइप।'
                : 'National agricultural mandi slot booking and queue transparency system. Smart India Hackathon 2026 prototype.'
              }
            </p>
            <div className="pt-2 text-xs space-y-1">
              <div className="flex items-center gap-2 text-[#E0A526]">
                <Phone className="w-3.5 h-3.5" />
                <span className="font-bold">1800-180-1551 (Toll Free)</span>
              </div>
              <div className="flex items-center gap-2 text-[#EEF4E6]/80">
                <Mail className="w-3.5 h-3.5" />
                <span>support.kisanq@gov.in</span>
              </div>
            </div>
          </div>

          {/* Col 2: Useful Links */}
          <div className="space-y-3 text-xs">
            <h4 className="font-bold text-sm text-[#E0A526] uppercase tracking-wider font-serif">
              {lang === 'hi' ? 'महत्वपूर्ण लिंक्स' : 'Quick Navigation'}
            </h4>
            <ul className="space-y-2 text-[#FAF8F1]/85">
              <li>
                <button onClick={() => onNavClick('home')} className="hover:text-[#E0A526] transition-colors">
                  {t.navHome}
                </button>
              </li>
              <li>
                <button onClick={() => onNavClick('book')} className="hover:text-[#E0A526] transition-colors">
                  {t.navBook}
                </button>
              </li>
              <li>
                <button onClick={() => onNavClick('track')} className="hover:text-[#E0A526] transition-colors">
                  {t.navTrack}
                </button>
              </li>
              <li>
                <button onClick={() => onNavClick('centres')} className="hover:text-[#E0A526] transition-colors">
                  {t.navCentresSearch}
                </button>
              </li>
              <li>
                <button onClick={() => onNavClick('calendar')} className="hover:text-[#E0A526] transition-colors">
                  {t.navSlotCalendar}
                </button>
              </li>
              <li>
                <button onClick={() => onNavClick('dashboard')} className="hover:text-[#E0A526] transition-colors">
                  {t.navDashboard}
                </button>
              </li>
            </ul>
          </div>

          {/* Col 3: Grievance & Legal */}
          <div className="space-y-3 text-xs">
            <h4 className="font-bold text-sm text-[#E0A526] uppercase tracking-wider font-serif">
              {lang === 'hi' ? 'सहायता एवं नीतियां' : 'Help & Policies'}
            </h4>
            <ul className="space-y-2 text-[#FAF8F1]/85">
              <li>
                <button onClick={() => onNavClick('grievance')} className="hover:text-[#E0A526] transition-colors">
                  {t.navGrievance}
                </button>
              </li>
              <li>
                <button onClick={() => onNavClick('sms-guide')} className="hover:text-[#E0A526] transition-colors">
                  {t.navSmsGuide}
                </button>
              </li>
              <li>
                <button onClick={() => onNavClick('ivr-guide')} className="hover:text-[#E0A526] transition-colors">
                  {t.navIvrGuide}
                </button>
              </li>
              <li>
                <button onClick={() => onNavClick('faq')} className="hover:text-[#E0A526] transition-colors">
                  {t.navFaq}
                </button>
              </li>
              <li>
                <button onClick={() => alert(lang === 'hi' ? 'गोपनीयता सूचना: किसान डेटा भारत में एन्क्रिप्टेड रखा जाता है।' : 'Privacy notice: Farmer data encrypted at rest in India.')} className="hover:text-[#E0A526] transition-colors">
                  {lang === 'hi' ? 'गोपनीयता नीति' : 'Privacy Notice'}
                </button>
              </li>
              <li>
                <button onClick={() => onNavClick('simulator')} className="hover:text-[#E0A526] text-[#E0A526] font-bold">
                  {t.navSimulator}
                </button>
              </li>
            </ul>
          </div>

          {/* Col 4: Metadata, Visitor Counter, Compliance */}
          <div className="space-y-3 text-xs bg-[#1F5D2E] p-3.5 rounded border border-[#2E7D32]">
            <h4 className="font-bold text-xs text-[#E0A526] uppercase tracking-wider">
              {lang === 'hi' ? 'पोर्टल विवरण' : 'Portal Metadata'}
            </h4>
            <div className="space-y-2 text-[11px] text-[#EEF4E6]">
              <p>{t.footerLastUpdated}</p>
              <div className="flex items-center gap-1.5 font-mono font-bold bg-[#164522] px-2 py-1 rounded text-[#E0A526] border border-[#2E7D32]">
                <Eye className="w-3.5 h-3.5" />
                <span>{t.footerVisitors}</span>
              </div>
              <p className="opacity-90 leading-tight">
                {t.footerCompatibility}
              </p>
              <div className="pt-1 border-t border-[#2E7D32]">
                <p className="text-[10px] text-[#FAF8F1]/80">
                  {t.footerCredits}
                </p>
              </div>
            </div>
          </div>
        </div>

        {/* SIH 2026 Disclaimer Notice */}
        <div className="pt-6 text-center text-xs text-[#EEF4E6]/70 space-y-1">
          <p className="font-semibold text-[#E0A526]">
            {t.footerDisclaimer}
          </p>
          <p className="text-[11px]">
            {lang === 'hi' ? 'सर्वाधिकार सुरक्षित © 2026 किसानQ | टीम टेक अल्केमिस्ट्स' : 'All Rights Reserved © 2026 KisanQ | Team Tech Alchemists'}
          </p>
        </div>
      </div>
    </footer>
  );
}
