import React from 'react';
import { Warehouse, CalendarDays, Users, CheckCircle } from 'lucide-react';

export default function DoubleCountTiles({ kpis, t, lang }) {
  // Default values matching seed data if API is loading
  const data = kpis || {
    total_centres: 14,
    active_districts: 11,
    slots_today_available: 394,
    slots_today_booked: 166,
    queue_waiting: 28,
    queue_being_served: 12,
    procured_today_quintals: 3420.5,
    procured_today_farmers: 54
  };

  const tiles = [
    {
      icon: Warehouse,
      title: t.tileCentres,
      sub: t.tileCentresSub,
      num1: data.total_centres,
      label1: lang === 'hi' ? 'केंद्र' : 'Centres',
      num2: data.active_districts,
      label2: lang === 'hi' ? 'जिले' : 'Districts',
      bgColor: 'bg-[#1F5D2E]',
      accentColor: 'text-[#E0A526]'
    },
    {
      icon: CalendarDays,
      title: t.tileSlots,
      sub: t.tileSlotsSub,
      num1: data.slots_today_available,
      label1: lang === 'hi' ? 'रिक्त' : 'Available',
      num2: data.slots_today_booked,
      label2: lang === 'hi' ? 'बुक' : 'Booked',
      bgColor: 'bg-[#2E7D32]',
      accentColor: 'text-white'
    },
    {
      icon: Users,
      title: t.tileQueue,
      sub: t.tileQueueSub,
      num1: data.queue_waiting,
      label1: lang === 'hi' ? 'प्रतीक्षा' : 'Waiting',
      num2: data.queue_being_served,
      label2: lang === 'hi' ? 'प्रक्रियाधीन' : 'Serving',
      bgColor: 'bg-[#6B4A2B]',
      accentColor: 'text-[#E0A526]'
    },
    {
      icon: CheckCircle,
      title: t.tileProcured,
      sub: t.tileProcuredSub,
      num1: Math.round(data.procured_today_quintals),
      label1: lang === 'hi' ? 'क्विंटल' : 'Quintals',
      num2: data.procured_today_farmers,
      label2: lang === 'hi' ? 'भुगतान जारी' : 'Released',
      bgColor: 'bg-[#164522]',
      accentColor: 'text-[#6FA83A]'
    }
  ];

  return (
    <section className="max-w-7xl mx-auto px-4 sm:px-8 -mt-6 sm:-mt-8 relative z-20">
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 sm:gap-4">
        {tiles.map((tile, idx) => {
          const IconComponent = tile.icon;
          return (
            <div
              key={idx}
              className={`${tile.bgColor} text-white rounded p-4 shadow-lg border border-white/20 transition-transform hover:-translate-y-0.5`}
            >
              {/* Tile Header */}
              <div className="flex justify-between items-start mb-2">
                <div>
                  <h3 className="text-xs sm:text-sm font-bold tracking-tight text-[#FAF8F1]">
                    {tile.title}
                  </h3>
                  <span className="text-[10px] text-white/70 block uppercase tracking-wider">
                    {tile.sub}
                  </span>
                </div>
                <div className="p-1.5 rounded bg-black/20 text-[#E0A526]">
                  <IconComponent className="w-4 h-4" />
                </div>
              </div>

              {/* Two-number display like GeM-CPPP */}
              <div className="pt-2 border-t border-white/15 grid grid-cols-2 gap-2 text-center">
                <div className="border-r border-white/15 pr-2">
                  <div className={`text-2xl sm:text-3xl font-black font-serif ${tile.accentColor}`}>
                    {tile.num1.toLocaleString()}
                  </div>
                  <div className="text-[11px] text-white/80 font-medium">
                    {tile.label1}
                  </div>
                </div>
                <div className="pl-2">
                  <div className="text-2xl sm:text-3xl font-black font-serif text-white">
                    {tile.num2.toLocaleString()}
                  </div>
                  <div className="text-[11px] text-white/80 font-medium">
                    {tile.label2}
                  </div>
                </div>
              </div>
            </div>
          );
        })}
      </div>
    </section>
  );
}
