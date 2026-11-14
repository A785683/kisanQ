import React, { useState, useEffect } from 'react';
import { Megaphone, ChevronRight } from 'lucide-react';

export default function AnnouncementTicker({ t }) {
  const [index, setIndex] = useState(0);
  const [paused, setPaused] = useState(false);

  useEffect(() => {
    if (paused) return;
    const timer = setInterval(() => {
      setIndex((prev) => (prev + 1) % t.tickerItems.length);
    }, 5500);
    return () => clearInterval(timer);
  }, [paused, t.tickerItems.length]);

  return (
    <div 
      className="bg-[#FAF8F1] border-b border-[#D9E2D2] py-2 px-4 sm:px-8 text-xs select-none"
      onMouseEnter={() => setPaused(true)}
      onMouseLeave={() => setPaused(false)}
    >
      <div className="max-w-7xl mx-auto flex items-center gap-3">
        {/* Megaphone Badge */}
        <div className="flex items-center gap-1.5 bg-[#1F5D2E] text-white px-2.5 py-1 rounded font-bold text-[11px] uppercase tracking-wider flex-shrink-0 shadow-xs">
          <Megaphone className="w-3.5 h-3.5 text-[#E0A526] animate-pulse" />
          <span>{t.tickerLabel}</span>
        </div>

        {/* Ticker Content */}
        <div className="flex-1 overflow-hidden relative h-5 flex items-center">
          <p className="text-[#1B1F1A] font-medium transition-all duration-500 ease-in-out truncate">
            {t.tickerItems[index]}
          </p>
        </div>

        {/* Next notice toggle */}
        <button 
          onClick={() => setIndex((index + 1) % t.tickerItems.length)}
          className="text-[#5C6558] hover:text-[#1F5D2E] p-0.5 rounded flex-shrink-0"
          title="Next Notice"
          aria-label="Next Notice"
        >
          <ChevronRight className="w-4 h-4" />
        </button>
      </div>
    </div>
  );
}
