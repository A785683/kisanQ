import React, { useState, useEffect } from 'react';
import { apiUrl } from '../utils/api';
import { Calendar, Warehouse, CheckCircle2, ChevronRight } from 'lucide-react';

export default function SlotCalendar({ onSelectCentreDate, lang }) {
  const [centres, setCentres] = useState([]);
  const [selectedCentreId, setSelectedCentreId] = useState('');
  const [calendarData, setCalendarData] = useState([]);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    fetch(apiUrl('/api/v1/centres'))
      .then((r) => r.json())
      .then((data) => {
        setCentres(data);
        if (data.length > 0) setSelectedCentreId(data[0].id);
      })
      .catch(console.error);
  }, []);

  useEffect(() => {
    if (!selectedCentreId) return;
    setLoading(true);
    fetch(apiUrl(`/api/v1/slots/calendar?centre_id=${selectedCentreId}&days=7`))
      .then((r) => r.json())
      .then((data) => setCalendarData(data))
      .catch(console.error)
      .finally(() => setLoading(false));
  }, [selectedCentreId]);

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-8 py-8">
      <div className="mb-6 border-b border-[#D9E2D2] pb-4">
        <div className="flex items-center gap-2 text-xs font-bold uppercase text-[#2E7D32]">
          <Calendar className="w-4 h-4 text-[#E0A526]" />
          <span>{lang === 'hi' ? 'क्षमता एवं उपलब्धता मैट्रिक्स' : 'Capacity & Availability Matrix'}</span>
        </div>
        <h1 className="text-2xl sm:text-3xl font-bold font-serif text-[#1F5D2E] mt-1">
          {lang === 'hi' ? '7-दिवसीय स्लॉट कैलेंडर' : '7-Day Slot Calendar'}
        </h1>
        <p className="text-xs sm:text-sm text-[#5C6558] mt-1">
          {lang === 'hi'
            ? 'आगामी 7 दिनों के लिए केंद्र-वार उपलब्ध स्लॉट क्षमता का अग्रिम अवलोकन।'
            : 'Advance overview of daily slot allocations and remaining quota across centres.'
          }
        </p>
      </div>

      {/* Centre Selector */}
      <div className="bg-[#FAF8F1] rounded p-4 border border-[#D9E2D2] mb-6 flex flex-col sm:flex-row items-center gap-3">
        <label className="text-xs font-bold text-[#1B1F1A] whitespace-nowrap flex items-center gap-1.5">
          <Warehouse className="w-4 h-4 text-[#1F5D2E]" />
          <span>{lang === 'hi' ? 'उपार्जन केंद्र चुनें' : 'Select Mandi Centre'}:</span>
        </label>
        <select
          value={selectedCentreId}
          onChange={(e) => setSelectedCentreId(e.target.value)}
          className="w-full sm:w-auto flex-1 bg-white border border-[#B8C7AD] rounded p-2 text-xs font-bold text-[#1F5D2E]"
        >
          {centres.map((c) => (
            <option key={c.id} value={c.id}>
              {c.code} - {c.name_hi} ({c.district})
            </option>
          ))}
        </select>
      </div>

      {loading ? (
        <div className="text-center py-12 text-[#5C6558] text-sm">
          <div className="w-8 h-8 border-3 border-[#1F5D2E] border-t-transparent rounded-full animate-spin mx-auto mb-2"></div>
          {lang === 'hi' ? 'कैलेंडर लोड हो रहा है...' : 'Loading calendar data...'}
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
          {calendarData.map((day) => {
            const dateObj = new Date(day.date);
            const dayName = dateObj.toLocaleDateString(lang === 'hi' ? 'hi-IN' : 'en-US', { weekday: 'short' });
            const utilPct = day.total_capacity > 0 ? Math.round((day.total_booked / day.total_capacity) * 100) : 0;

            return (
              <div
                key={day.date}
                className="bg-white rounded p-4 border border-[#B8C7AD] shadow-xs space-y-3 hover:border-[#1F5D2E] transition-all"
              >
                <div className="flex justify-between items-center border-b border-[#D9E2D2] pb-2">
                  <div>
                    <span className="text-[10px] font-bold uppercase text-[#2E7D32] block">
                      {dayName}
                    </span>
                    <span className="font-bold text-sm text-[#1B1F1A]">
                      {dateObj.toLocaleDateString(lang === 'hi' ? 'hi-IN' : 'en-US', { day: 'numeric', month: 'short' })}
                    </span>
                  </div>
                  <span className={`text-[10px] px-2 py-0.5 rounded font-bold ${
                    day.available > 0 ? 'bg-[#EEF4E6] text-[#2E7D32]' : 'bg-red-100 text-red-700'
                  }`}>
                    {day.available > 0 ? `${day.available} रिक्त` : 'पूर्ण (Full)'}
                  </span>
                </div>

                {/* Progress bar */}
                <div>
                  <div className="flex justify-between text-[11px] text-[#5C6558] mb-1">
                    <span>{lang === 'hi' ? 'बुक किया गया' : 'Booked'}</span>
                    <span>{day.total_booked} / {day.total_capacity} ({utilPct}%)</span>
                  </div>
                  <div className="w-full bg-gray-200 h-2 rounded-full overflow-hidden">
                    <div
                      className={`h-full ${utilPct > 90 ? 'bg-red-500' : 'bg-[#2E7D32]'}`}
                      style={{ width: `${utilPct}%` }}
                    ></div>
                  </div>
                </div>

                {/* Slot Details */}
                <div className="space-y-1.5 pt-1">
                  {day.slots.map((s, idx) => (
                    <div key={idx} className="flex justify-between text-[11px] bg-[#FAF8F1] p-1.5 rounded border border-[#E5ECD9]">
                      <span className="text-[#5C6558] font-mono">{s.time}</span>
                      <span className={`font-bold ${s.available > 0 ? 'text-[#1F5D2E]' : 'text-red-600'}`}>
                        {s.available > 0 ? `${s.available} slots` : 'Full'}
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
