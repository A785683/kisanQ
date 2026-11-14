import React from 'react';
import { Home, Warehouse, CalendarPlus, Compass, MoreHorizontal } from 'lucide-react';

export default function MobileBottomNav({ currentTab, setCurrentTab, lang }) {
  const items = [
    { id: 'home', icon: Home, label: lang === 'hi' ? 'होम' : 'Home' },
    { id: 'centres', icon: Warehouse, label: lang === 'hi' ? 'केंद्र' : 'Centres' },
    { id: 'book', icon: CalendarPlus, label: lang === 'hi' ? 'स्लॉट बुक' : 'Book', isRaised: true },
    { id: 'track', icon: Compass, label: lang === 'hi' ? 'ट्रैक' : 'Track' },
    { id: 'simulator', icon: MoreHorizontal, label: lang === 'hi' ? 'सिम्युलेटर' : 'Phone' }
  ];

  return (
    <div className="lg:hidden fixed bottom-0 inset-x-0 bg-[#FAF8F1] border-t border-[#D9E2D2] z-40 shadow-lg pb-[env(safe-area-inset-bottom)]">
      <div className="flex justify-around items-center h-14 px-2">
        {items.map((item) => {
          const Icon = item.icon;
          const isActive = currentTab === item.id;

          if (item.isRaised) {
            return (
              <button
                key={item.id}
                onClick={() => setCurrentTab(item.id)}
                className="relative -top-3 flex flex-col items-center group focus:outline-none"
                aria-label={item.label}
              >
                <div className="w-12 h-12 rounded-full bg-[#E0A526] text-[#1B1F1A] flex items-center justify-center shadow-lg border-2 border-white group-active:scale-95 transition-transform">
                  <Icon className="w-6 h-6" />
                </div>
                <span className="text-[10px] font-extrabold text-[#1F5D2E] mt-0.5">
                  {item.label}
                </span>
              </button>
            );
          }

          return (
            <button
              key={item.id}
              onClick={() => setCurrentTab(item.id)}
              className={`flex flex-col items-center justify-center flex-1 py-1 focus:outline-none transition-colors ${
                isActive ? 'text-[#1F5D2E] font-bold' : 'text-[#5C6558] hover:text-[#1F5D2E]'
              }`}
              aria-label={item.label}
            >
              <Icon className="w-5 h-5 mb-0.5" />
              <span className="text-[10px] tracking-tight">{item.label}</span>
            </button>
          );
        })}
      </div>
    </div>
  );
}
