import React from 'react';
import { Search, CalendarCheck, Compass, Calendar, MessageSquare, AlertCircle } from 'lucide-react';

export default function QuickActionsRow({ onActionClick, t, lang }) {
  const actions = [
    { id: 'centres', icon: Search, label: t.qaSearch, sub: lang === 'hi' ? 'निकटतम मंडी' : 'Nearby Mandi' },
    { id: 'book', icon: CalendarCheck, label: t.qaBook, sub: lang === 'hi' ? 'समय चुनें' : 'Choose Time', primary: true },
    { id: 'track', icon: Compass, label: t.qaTrack, sub: lang === 'hi' ? 'टोकन खोजें' : 'Check Status' },
    { id: 'calendar', icon: Calendar, label: t.qaCalendar, sub: lang === 'hi' ? '7-दिवसीय स्लॉट' : '7-Day View' },
    { id: 'sms-guide', icon: MessageSquare, label: t.qaSms, sub: lang === 'hi' ? 'साधारण फोन' : 'Feature Phone' },
    { id: 'grievance', icon: AlertCircle, label: t.qaGrievance, sub: lang === 'hi' ? 'त्वरित समाधान' : '48h Resolution' }
  ];

  return (
    <section className="max-w-7xl mx-auto px-4 sm:px-8 py-8 sm:py-10">
      <div className="mb-4 flex items-center justify-between border-b border-[#D9E2D2] pb-2">
        <h2 className="text-lg sm:text-xl font-bold font-serif text-[#1F5D2E]">
          {lang === 'hi' ? 'त्वरित नागरिक सेवाएं' : 'Quick Citizen Services'}
        </h2>
        <span className="text-xs text-[#5C6558]">
          {lang === 'hi' ? 'एक क्लिक पर सभी आवश्यक सेवाएं' : 'One-click access to essentials'}
        </span>
      </div>

      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3 sm:gap-4">
        {actions.map((act) => {
          const IconComp = act.icon;
          return (
            <button
              key={act.id}
              onClick={() => onActionClick(act.id)}
              className={`flex flex-col items-center justify-center p-4 rounded text-center transition-all border shadow-xs hover:shadow-md ${
                act.primary 
                  ? 'bg-[#E0A526] text-[#1B1F1A] border-[#C8911C] hover:bg-[#C8911C]' 
                  : 'bg-[#FFFFFF] text-[#1B1F1A] border-[#D9E2D2] hover:bg-[#EEF4E6] hover:border-[#2E7D32]'
              }`}
            >
              <div className={`w-11 h-11 rounded-full flex items-center justify-center mb-2.5 ${
                act.primary ? 'bg-black/15 text-[#1B1F1A]' : 'bg-[#EEF4E6] text-[#1F5D2E]'
              }`}>
                <IconComp className="w-5 h-5" />
              </div>
              <span className="font-bold text-xs sm:text-sm tracking-tight line-clamp-1">
                {act.label}
              </span>
              <span className={`text-[10px] mt-0.5 ${act.primary ? 'text-black/80 font-medium' : 'text-[#5C6558]'}`}>
                {act.sub}
              </span>
            </button>
          );
        })}
      </div>
    </section>
  );
}
