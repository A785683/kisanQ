import React from 'react';
import { ArrowRight, BookOpen, Video, FileText, Mail } from 'lucide-react';

export default function AboutSection({ t, lang, onReadMore }) {
  const cards = [
    {
      icon: BookOpen,
      title: lang === 'hi' ? 'किसानQ कार्यप्रणाली नियमावली' : 'Operating Guidelines Manual',
      desc: lang === 'hi' ? 'उपार्जन केंद्रों पर स्लॉट आवंटन, बायोमेट्रिक प्रमाणीकरण एवं कतार प्रबंधन की मानक संचालन प्रक्रिया (SOP)।' : 'Standard Operating Procedures (SOP) for slot allocation, biometric verification, and queue control.',
      category: lang === 'hi' ? 'दस्तावेज़' : 'Document'
    },
    {
      icon: Video,
      title: lang === 'hi' ? 'वीडियो प्रशिक्षण मॉड्यूल' : 'Video Training Module',
      desc: lang === 'hi' ? 'मोबाइल से स्लॉट बुक करने और एसएमएस कमांड का उपयोग करने पर 3 मिनट का दृश्य-श्रव्य मार्गदर्शन।' : '3-minute audio-visual walkthrough on booking slots via mobile phone and 2-way SMS commands.',
      category: lang === 'hi' ? 'प्रशिक्षण' : 'Training'
    },
    {
      icon: FileText,
      title: lang === 'hi' ? 'मंडी सचिव एवं स्टाफ निर्देशिका' : 'Mandi Staff Instructions',
      desc: lang === 'hi' ? 'ऑफ़लाइन मोड सिंक, मैन्युअल प्रविष्टि और धर्मकांटा तौल दर्ज करने हेतु केंद्र प्रभारियों के लिए दिशा-निर्देश।' : 'Protocols for staff operators regarding offline data caching, manual status logging, and scale entries.',
      category: lang === 'hi' ? 'प्रशासन' : 'Staff Admin'
    },
    {
      icon: Mail,
      title: lang === 'hi' ? 'कृषि समाचार एवं मंडी बुलेटिन' : 'Agri News & Mandi Bulletin',
      desc: lang === 'hi' ? 'दैनिक उपार्जन आंकड़े, आगामी नीलामी तिथियां एवं मौसम परामर्श सीधे अपने फोन पर प्राप्त करें।' : 'Daily procurement volumes, upcoming mandi auction schedules, and agro-climatic advisories.',
      category: lang === 'hi' ? 'बुलेटिन' : 'Newsletter'
    }
  ];

  return (
    <section className="max-w-7xl mx-auto px-4 sm:px-8 py-14">
      {/* About KisanQ with Photo 2 */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-center pb-12 border-b border-[#D9E2D2]">
        <div className="lg:col-span-7 space-y-4">
          <div className="inline-block bg-[#EEF4E6] text-[#1F5D2E] text-xs font-bold px-3 py-1 rounded">
            {lang === 'hi' ? 'राष्ट्रीय डिजिटल उपार्जन पहल' : 'National Digital Agri Initiative'}
          </div>
          <h2 className="text-2xl sm:text-3xl font-bold font-serif text-[#1F5D2E]">
            {t.aboutTitle}
          </h2>
          <p className="text-sm text-[#1B1F1A] leading-relaxed">
            {t.aboutP1}
          </p>
          <p className="text-sm text-[#5C6558] leading-relaxed">
            {t.aboutP2}
          </p>
          <div className="pt-2">
            <span className="text-xs font-bold text-[#6B4A2B] block">
              {lang === 'hi' ? 'विकसित: टेक अल्केमिस्ट्स (स्मार्ट इंडिया हैकाथॉन 2026)' : 'Engineered by Team Tech Alchemists (SIH 2026)'}
            </span>
          </div>
        </div>

        {/* Photo 2 (About Section): Hands holding harvested wheat grains with warm tone */}
        <div className="lg:col-span-5">
          <div className="relative rounded overflow-hidden shadow-lg border-2 border-[#D9E2D2]">
            <img
              src="/images/mandi_weighing.webp"
              alt={lang === 'hi' ? "किसान के हाथों में सुनहरी कटी हुई गेहूं की फसल, प्राकृतिक प्रकाश में" : "Hands holding harvested golden wheat grains under natural light"}
              loading="lazy"
              className="w-full h-72 sm:h-80 object-cover photo-warm-tone"
            />
            <div className="absolute bottom-0 inset-x-0 bg-gradient-to-t from-black/80 to-transparent p-3 text-white text-xs">
              <p className="font-semibold">
                {lang === 'hi' ? 'उपार्जन हेतु तैयार उच्च गुणवत्ता रबी उपज' : 'High quality Fair Average Quality (FAQ) grain'}
              </p>
              <p className="text-[10px] text-[#FAF8F1]/80">
                {lang === 'hi' ? 'फोटो: वास्तविक भारतीय मंडी दृश्य' : 'Photo: Authentic harvest grain'}
              </p>
            </div>
          </div>
        </div>
      </div>

      {/* Info Cards with 'Read More' */}
      <div className="pt-10">
        <div className="mb-6 flex justify-between items-end border-b border-[#D9E2D2] pb-2">
          <div>
            <h3 className="text-lg sm:text-xl font-bold font-serif text-[#1F5D2E]">
              {lang === 'hi' ? 'संसाधन एवं प्रशिक्षण सामग्री' : 'Resources & Training Material'}
            </h3>
            <span className="text-xs text-[#5C6558]">
              {lang === 'hi' ? 'विस्तृत जानकारी हेतु डाउनलोड व पठन सामग्री' : 'Technical circulars and farmer advisories'}
            </span>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
          {cards.map((card, idx) => {
            const IconC = card.icon;
            return (
              <div
                key={idx}
                className="bg-[#FAF8F1] rounded p-4 border border-[#D9E2D2] shadow-xs flex flex-col justify-between hover:border-[#1F5D2E] transition-all group"
              >
                <div>
                  <div className="flex justify-between items-center mb-3">
                    <div className="w-9 h-9 rounded bg-[#EEF4E6] text-[#1F5D2E] flex items-center justify-center">
                      <IconC className="w-4 h-4" />
                    </div>
                    <span className="text-[10px] uppercase font-bold text-[#2E7D32] bg-[#EEF4E6] px-2 py-0.5 rounded">
                      {card.category}
                    </span>
                  </div>
                  <h4 className="font-bold text-sm text-[#1B1F1A] mb-1.5 line-clamp-2">
                    {card.title}
                  </h4>
                  <p className="text-xs text-[#5C6558] leading-relaxed line-clamp-3">
                    {card.desc}
                  </p>
                </div>

                <div className="pt-4 mt-3 border-t border-[#D9E2D2]">
                  <button
                    onClick={() => alert(`${card.title}: ${lang === 'hi' ? 'पीडीएफ प्रपत्र शीघ्र उपलब्ध होगा।' : 'Official document preview available in resources.'}`)}
                    className="flex items-center gap-1.5 text-xs font-bold text-[#1F5D2E] hover:text-[#E0A526] transition-colors group-hover:translate-x-0.5"
                  >
                    <span>{lang === 'hi' ? 'अधिक पढ़ें' : 'Read More'}</span>
                    <ArrowRight className="w-3.5 h-3.5" />
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </section>
  );
}
