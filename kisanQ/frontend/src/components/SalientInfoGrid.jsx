import React from 'react';
import { IndianRupee, FileCheck, Clock, CreditCard, Download, GraduationCap } from 'lucide-react';

export default function SalientInfoGrid({ t, lang }) {
  const items = [
    {
      icon: IndianRupee,
      title: t.salientMsp,
      desc: t.salientMspSub,
      tag: "Govt MSP 2025-26"
    },
    {
      icon: FileCheck,
      title: t.salientDocs,
      desc: t.salientDocsSub,
      tag: "Mandatory"
    },
    {
      icon: Clock,
      title: t.salientSlots,
      desc: t.salientSlotsSub,
      tag: "Rules"
    },
    {
      icon: CreditCard,
      title: t.salientPayment,
      desc: t.salientPaymentSub,
      tag: "Direct Benefit Transfer"
    },
    {
      icon: Download,
      title: t.salientDownloads,
      desc: t.salientDownloadsSub,
      tag: "Forms & Guides"
    },
    {
      icon: GraduationCap,
      title: t.salientTraining,
      desc: t.salientTrainingSub,
      tag: "Video Tutorials"
    }
  ];

  return (
    <section className="bg-[#EEF4E6] border-y border-[#D9E2D2] py-10 px-4 sm:px-8">
      <div className="max-w-7xl mx-auto">
        <div className="mb-6 flex flex-col sm:flex-row sm:items-end justify-between gap-2 border-b border-[#B8C7AD] pb-3">
          <div>
            <span className="text-xs font-bold uppercase tracking-wider text-[#2E7D32]">
              {lang === 'hi' ? 'महत्वपूर्ण दिशानिर्देश' : 'Official Guidelines'}
            </span>
            <h2 className="text-xl sm:text-2xl font-bold font-serif text-[#1F5D2E]">
              {t.salientTitle}
            </h2>
          </div>
          <span className="text-xs text-[#5C6558]">
            {lang === 'hi' ? 'कृषि एवं किसान कल्याण मंत्रालय के मानकों के अनुसार' : 'Aligned with Ministry of Agriculture standards'}
          </span>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {items.map((item, idx) => {
            const IconComponent = item.icon;
            return (
              <div
                key={idx}
                className="bg-[#FAF8F1] rounded p-4 border border-[#B8C7AD] shadow-xs hover:border-[#1F5D2E] transition-all flex gap-3.5 items-start"
              >
                <div className="w-10 h-10 rounded bg-[#1F5D2E] text-[#E0A526] flex items-center justify-center flex-shrink-0 shadow-xs mt-0.5">
                  <IconComponent className="w-5 h-5" />
                </div>
                <div className="flex-1 min-w-0">
                  <div className="flex items-center justify-between gap-1 mb-1">
                    <h3 className="font-bold text-sm text-[#1B1F1A] truncate">
                      {item.title}
                    </h3>
                    <span className="text-[10px] bg-[#EEF4E6] text-[#2E7D32] px-1.5 py-0.5 rounded font-bold whitespace-nowrap">
                      {item.tag}
                    </span>
                  </div>
                  <p className="text-xs text-[#5C6558] leading-relaxed">
                    {item.desc}
                  </p>
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </section>
  );
}
