import React from 'react';
import { Megaphone, FileText, Download, Calendar, CheckCircle2 } from 'lucide-react';

export default function NoticesPage({ lang }) {
  const notices = [
    {
      id: "KQ-NOT-2026-081",
      date: "22 Sep 2026",
      titleHi: "रबी विपणन मौसम 2025-26: न्यूनतम समर्थन मूल्य (MSP) एवं स्लॉट उपार्जन दिशा-निर्देश",
      titleEn: "Rabi Marketing Season 2025-26: MSP and Slot Procurement Guidelines",
      dept: "कृषि एवं किसान कल्याण मंत्रालय",
      isNew: true
    },
    {
      id: "KQ-NOT-2026-079",
      date: "20 Sep 2026",
      titleHi: "उपार्जन केंद्रों पर बायोमेट्रिक एवं ओटीपी आधारित तौल पर्ची सत्यापन अनिवार्य",
      titleEn: "Biometric and OTP-based weighbridge slip verification mandatory at all centres",
      dept: "राज्य नागरिक आपूर्ति निगम",
      isNew: true
    },
    {
      id: "KQ-NOT-2026-074",
      date: "18 Sep 2026",
      titleHi: "दूरदराज के किसानों हेतु 2-तरफा एसएमएस (56161) एवं टोल-फ्री IVR हेल्पलाइन का विस्तार",
      titleEn: "Expansion of 2-way SMS (56161) and toll-free IVR helpline for remote farmers",
      dept: "डिजिटल कृषि मिशन",
      isNew: false
    },
    {
      id: "KQ-NOT-2026-068",
      date: "15 Sep 2026",
      titleHi: "उपार्जित उपज का भुगतान 48 घंटे के भीतर सीधे आधार-संबद्ध बैंक खाते (DBT) में अंतरण",
      titleEn: "Direct Benefit Transfer (DBT) of crop proceeds within 48 hours of quality clearance",
      dept: "खाद्य एवं सार्वजनिक वितरण विभाग",
      isNew: false
    }
  ];

  return (
    <div className="max-w-5xl mx-auto px-4 sm:px-8 py-8">
      <div className="mb-6 border-b border-[#D9E2D2] pb-4">
        <div className="flex items-center gap-2 text-xs font-bold uppercase text-[#2E7D32]">
          <Megaphone className="w-4 h-4 text-[#E0A526]" />
          <span>{lang === 'hi' ? 'आधिकारिक सूचनाएं एवं परिपत्र' : 'Official Circulars & Advisories'}</span>
        </div>
        <h1 className="text-2xl sm:text-3xl font-bold font-serif text-[#1F5D2E] mt-1">
          {lang === 'hi' ? 'सूचनाएं, परिपत्र एवं किसान परामर्श' : 'Notices, Circulars & Advisories'}
        </h1>
        <p className="text-xs sm:text-sm text-[#5C6558] mt-1">
          {lang === 'hi' 
            ? 'उपार्जन सत्र 2025-26 हेतु जारी किए गए आधिकारिक दिशा-निर्देश एवं तकनीकी परिपत्र।'
            : 'Official directives and advisory circulars issued for Rabi procurement 2025-26.'
          }
        </p>
      </div>

      <div className="space-y-3">
        {notices.map((n) => (
          <div
            key={n.id}
            className="bg-white rounded p-4 border border-[#B8C7AD] shadow-xs flex flex-col sm:flex-row justify-between sm:items-center gap-3 hover:border-[#1F5D2E] transition-all"
          >
            <div className="space-y-1">
              <div className="flex items-center gap-2">
                <span className="font-mono text-[10px] font-bold text-[#1F5D2E] bg-[#EEF4E6] px-2 py-0.5 rounded">
                  {n.id}
                </span>
                <span className="text-[11px] text-[#5C6558] font-semibold">{n.date}</span>
                {n.isNew && (
                  <span className="bg-[#E0A526] text-[#1B1F1A] text-[9px] font-extrabold uppercase px-1.5 py-0.2 rounded">
                    NEW
                  </span>
                )}
              </div>
              <h3 className="font-bold text-sm text-[#1B1F1A]">
                {lang === 'hi' ? n.titleHi : n.titleEn}
              </h3>
              <p className="text-xs text-[#5C6558]">{n.dept}</p>
            </div>

            <button
              onClick={() => alert('PDF circular download simulation initiated.')}
              className="self-start sm:self-center flex items-center gap-1.5 bg-[#FAF8F1] hover:bg-[#EEF4E6] text-[#1F5D2E] border border-[#B8C7AD] font-bold text-xs px-3 py-1.5 rounded transition-colors shadow-2xs whitespace-nowrap"
            >
              <Download className="w-3.5 h-3.5" />
              <span>डाउनलोड (PDF)</span>
            </button>
          </div>
        ))}
      </div>
    </div>
  );
}
