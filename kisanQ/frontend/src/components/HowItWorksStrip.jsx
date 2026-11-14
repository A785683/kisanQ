import React from 'react';
import { CalendarCheck, Truck, Scale, ShieldCheck, FileCheck2, IndianRupee, ArrowRight } from 'lucide-react';

export default function HowItWorksStrip({ t, lang }) {
  const stepIcons = [CalendarCheck, Truck, Scale, ShieldCheck, FileCheck2, IndianRupee];

  return (
    <section className="bg-[#1F5D2E] text-white py-12 px-4 sm:px-8 border-y border-[#164522]">
      <div className="max-w-7xl mx-auto">
        <div className="text-center max-w-xl mx-auto mb-10">
          <h2 className="text-2xl sm:text-3xl font-bold font-serif text-[#FAF8F1]">
            {t.howTitle}
          </h2>
          <p className="text-xs sm:text-sm text-[#EEF4E6] opacity-90 mt-1">
            {t.howSubtitle}
          </p>
        </div>

        {/* 6 Step Cards with Large Icons for Low-Literacy Users */}
        <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-3 sm:gap-4 relative">
          {t.steps.map((step, idx) => {
            const IconComp = stepIcons[idx % stepIcons.length];
            return (
              <div
                key={idx}
                className="bg-[#164522] rounded p-4 border border-[#2E7D32] flex flex-col items-center text-center shadow-md relative group hover:border-[#E0A526] transition-all"
              >
                {/* Step Number Circle */}
                <div className="w-7 h-7 rounded-full bg-[#E0A526] text-[#1B1F1A] font-extrabold text-xs flex items-center justify-center mb-3 shadow-xs">
                  {step.num}
                </div>

                {/* Large Icon */}
                <div className="w-12 h-12 rounded-full bg-[#2E7D32]/60 text-[#FAF8F1] flex items-center justify-center mb-2.5 group-hover:scale-110 transition-transform">
                  <IconComp className="w-6 h-6 text-[#E0A526]" />
                </div>

                <h3 className="font-bold text-xs sm:text-sm text-[#FAF8F1] mb-1">
                  {step.title}
                </h3>
                <p className="text-[11px] text-[#EEF4E6]/80 leading-snug">
                  {step.desc}
                </p>
              </div>
            );
          })}
        </div>
      </div>
    </section>
  );
}
