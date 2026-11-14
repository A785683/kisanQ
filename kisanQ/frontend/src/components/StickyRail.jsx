import React from 'react';
import { Search, Map, Download, PhoneCall } from 'lucide-react';

export default function StickyRail({ onActionClick, lang }) {
  const railItems = [
    { id: 'centres', icon: Search, label: lang === 'hi' ? 'खोज' : 'Search' },
    { id: 'calendar', icon: Map, label: lang === 'hi' ? 'कैलेंडर' : 'Calendar' },
    { id: 'downloads', icon: Download, label: lang === 'hi' ? 'डाउनलोड' : 'Downloads' },
    { id: 'help', icon: PhoneCall, label: lang === 'hi' ? 'हेल्पलाइन' : 'Helpline' }
  ];

  return (
    <div className="hidden xl:flex fixed right-0 top-1/2 -translate-y-1/2 flex-col bg-[#1F5D2E] text-white rounded-l border-y border-l border-[#2E7D32] shadow-xl z-30">
      {railItems.map((item) => {
        const Icon = item.icon;
        return (
          <button
            key={item.id}
            onClick={() => onActionClick(item.id)}
            className="p-2.5 hover:bg-[#E0A526] hover:text-[#1B1F1A] transition-colors flex flex-col items-center justify-center text-[10px] font-bold border-b border-[#2E7D32] last:border-0 group"
            title={item.label}
            aria-label={item.label}
          >
            <Icon className="w-4 h-4 mb-0.5 group-hover:scale-110 transition-transform" />
            <span className="scale-90">{item.label}</span>
          </button>
        );
      })}
    </div>
  );
}
