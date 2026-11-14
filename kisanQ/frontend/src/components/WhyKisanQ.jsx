import React from 'react';
import { CheckCircle2, Shield, Clock, Smartphone, Server, HeartHandshake, Award } from 'lucide-react';

export default function WhyKisanQ({ t, lang }) {
  const icons = [Award, Clock, Smartphone, Server, Shield, HeartHandshake];

  return (
    <section className="max-w-7xl mx-auto px-4 sm:px-8 py-12 sm:py-14">
      <div className="text-center max-w-2xl mx-auto mb-10">
        <span className="text-xs font-bold uppercase tracking-wider text-[#2E7D32]">
          {lang === 'hi' ? 'किसानों के हित में समर्पित' : 'Dedicated to Farmers'}
        </span>
        <h2 className="text-2xl sm:text-3xl font-bold font-serif text-[#1F5D2E] mt-1">
          {t.whyTitle}
        </h2>
        <div className="w-16 h-1 bg-[#E0A526] mx-auto mt-3 rounded-full"></div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
        {t.whyPoints.map((point, idx) => {
          const IconComponent = icons[idx % icons.length];
          return (
            <div
              key={idx}
              className="bg-[#FAF8F1] rounded p-5 border border-[#D9E2D2] shadow-xs hover:shadow-md hover:border-[#2E7D32] transition-all relative overflow-hidden group"
            >
              {/* Subtle accent bar */}
              <div className="absolute top-0 left-0 w-1.5 h-full bg-[#1F5D2E] group-hover:bg-[#E0A526] transition-colors"></div>

              <div className="flex items-start gap-3.5 pl-2">
                <div className="p-2 rounded bg-[#EEF4E6] text-[#1F5D2E] group-hover:bg-[#1F5D2E] group-hover:text-white transition-colors flex-shrink-0">
                  <IconComponent className="w-5 h-5" />
                </div>
                <div>
                  <h3 className="font-bold text-base text-[#1B1F1A] mb-1.5 flex items-center gap-1.5">
                    {point.title}
                  </h3>
                  <p className="text-xs text-[#5C6558] leading-relaxed">
                    {point.desc}
                  </p>
                </div>
              </div>
            </div>
          );
        })}
      </div>
    </section>
  );
}
