import React, { useState, useEffect } from 'react';
import { apiUrl } from '../utils/api';
import {
  Search, Compass, Clock, CheckCircle2, AlertTriangle,
  XCircle, Calendar, ArrowRight, ShieldCheck, Truck, Scale, FileCheck2, IndianRupee
} from 'lucide-react';

export default function TrackStatus({ initialToken, lang, farmerUser }) {
  const [tokenInput, setTokenInput] = useState(initialToken || '');
  const [phoneLast4, setPhoneLast4] = useState('');
  const [loading, setLoading] = useState(false);
  const [bookingData, setBookingData] = useState(null);
  const [timeline, setTimeline] = useState([]);
  const [error, setError] = useState('');
  const [etaRemaining, setEtaRemaining] = useState(0);

  const STAGES = [
    { key: 'BOOKED', labelHi: 'स्लॉट बुक', labelEn: 'Booked', icon: Calendar },
    { key: 'ARRIVED', labelHi: 'मंडी में आगमन', labelEn: 'Arrived', icon: Truck },
    { key: 'WEIGHED', labelHi: 'तौल संपन्न', labelEn: 'Weighed', icon: Scale },
    { key: 'QUALITY_CHECK', labelHi: 'गुणवत्ता जांच', labelEn: 'Quality Check', icon: ShieldCheck },
    { key: 'PROCURED', labelHi: 'उपार्जित', labelEn: 'Procured', icon: FileCheck2 },
    { key: 'PAYMENT', labelHi: 'भुगतान जारी', labelEn: 'Payment Released', icon: IndianRupee }
  ];

  useEffect(() => {
    if (initialToken) {
      setTokenInput(initialToken);
      handleSearch(initialToken);
    }
  }, [initialToken]);

  // Live countdown timer
  useEffect(() => {
    if (etaRemaining <= 0) return;
    const interval = setInterval(() => {
      setEtaRemaining((prev) => Math.max(0, prev - 1));
    }, 60000); // decrement each minute
    return () => clearInterval(interval);
  }, [etaRemaining]);

  const handleSearch = async (queryToken) => {
    const q = (queryToken || tokenInput).trim().toUpperCase();
    if (!q) return;

    setLoading(true);
    setError('');
    try {
      const headers = {};
      if (farmerUser?.access_token) headers['Authorization'] = `Bearer ${farmerUser.access_token}`;
      const qs = phoneLast4.trim() ? `?phone_last4=${encodeURIComponent(phoneLast4.trim())}` : '';
      const res = await fetch(apiUrl(`/api/v1/bookings/track/${encodeURIComponent(q)}${qs}`), { headers });
      const data = await res.json();
      if (!res.ok) {
        throw new Error(data.detail || 'Token not found');
      }
      setBookingData(data.booking);
      setTimeline(data.timeline || []);
      setEtaRemaining(Math.round(data.booking.eta_minutes || 20));
    } catch (err) {
      setError(err.message);
      setBookingData(null);
    } finally {
      setLoading(false);
    }
  };

  const handleCancelBooking = async () => {
    if (!bookingData) return;
    if (!window.confirm(lang === 'hi' ? 'क्या आप इस बुकिंग को निरस्त करना चाहते हैं?' : 'Are you sure you want to cancel this booking?')) return;

    try {
      const res = await fetch(
        apiUrl(`/api/v1/bookings/${bookingData.id}/cancel?token_or_code=${encodeURIComponent(bookingData.token_number)}`),
        { method: 'POST' }
      );
      if (res.ok) {
        alert(lang === 'hi' ? 'बुकिंग सफलतापूर्वक निरस्त कर दी गई है।' : 'Booking cancelled successfully.');
        handleSearch(bookingData.token_number);
      }
    } catch (e) {
      alert('Cancellation failed: ' + e.message);
    }
  };

  const getCurrentStageIndex = () => {
    if (!bookingData) return 0;
    if (bookingData.status === 'CANCELLED') return -1;
    const idx = STAGES.findIndex((s) => s.key === bookingData.status);
    return idx >= 0 ? idx : 0;
  };

  const currentIdx = getCurrentStageIndex();

  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-8 py-8">
      {/* Title */}
      <div className="mb-6 border-b border-[#D9E2D2] pb-4">
        <div className="flex items-center gap-2 text-xs font-bold uppercase text-[#2E7D32]">
          <Compass className="w-4 h-4 text-[#E0A526]" />
          <span>{lang === 'hi' ? 'वास्तविक समय स्थिति ट्रैकिंग' : 'Real-time Status Tracker'}</span>
        </div>
        <h1 className="text-2xl sm:text-3xl font-bold font-serif text-[#1F5D2E] mt-1">
          {lang === 'hi' ? 'टोकन स्थिति एवं लाइव प्रतीक्षा समय' : 'Track Token & Live Mandi ETA'}
        </h1>
        <p className="text-xs sm:text-sm text-[#5C6558] mt-1">
          {lang === 'hi'
            ? 'अपना टोकन नंबर (उदा: KQ-IND-26-1000) अथवा बुकिंग कोड दर्ज कर मंडी कतार स्थिति देखें।'
            : 'Enter your Token Number or Booking Code to monitor your progress in the queue.'
          }
        </p>
      </div>

      {/* Search Input Box */}
      <div className="bg-white rounded p-4 border border-[#B8C7AD] shadow-xs mb-6">
        <form onSubmit={(e) => { e.preventDefault(); handleSearch(); }} className="flex flex-col sm:flex-row gap-2">
          <div className="relative flex-1">
            <Search className="w-4 h-4 absolute left-3 top-3 text-[#5C6558]" />
            <input
              type="text"
              value={tokenInput}
              onChange={(e) => setTokenInput(e.target.value.toUpperCase())}
              placeholder={lang === 'hi' ? 'टोकन नंबर या बुकिंग कोड दर्ज करें' : 'Enter Token Number or Booking Code'}
              className="w-full bg-[#FAF8F1] border border-[#B8C7AD] rounded pl-9 pr-3 py-2.5 text-xs font-mono font-bold uppercase tracking-wider focus:ring-2 focus:ring-[#1F5D2E]"
              required
            />
          </div>
          {!farmerUser && (
            <input
              type="tel"
              maxLength={4}
              value={phoneLast4}
              onChange={(e) => setPhoneLast4(e.target.value.replace(/\D/g, '').slice(0, 4))}
              placeholder={lang === 'hi' ? 'मोबाइल के अंतिम 4 अंक' : 'Mobile last 4 digits'}
              className="sm:w-44 bg-[#FAF8F1] border border-[#B8C7AD] rounded px-3 py-2.5 text-xs font-mono font-bold focus:ring-2 focus:ring-[#1F5D2E]"
            />
          )}
          <button
            type="submit"
            disabled={loading}
            className="bg-[#1F5D2E] hover:bg-[#164522] text-white font-bold text-xs px-6 py-2.5 rounded shadow-xs transition-colors flex items-center gap-1.5"
          >
            {loading ? (
              <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin"></div>
            ) : (
              <>
                <Compass className="w-4 h-4 text-[#E0A526]" />
                <span>{lang === 'hi' ? 'खोजें' : 'Track'}</span>
              </>
            )}
          </button>
        </form>
      </div>

      {error && (
        <div className="bg-red-50 border-l-4 border-red-600 p-4 rounded text-xs text-red-800 mb-6 flex items-center gap-2">
          <AlertTriangle className="w-4 h-4 text-red-600 flex-shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {bookingData && (
        <div className="space-y-6">
          {/* Main Status & ETA Banner */}
          <div className={`rounded p-6 shadow-md border ${bookingData.status === 'CANCELLED'
              ? 'bg-red-50 border-red-300 text-red-900'
              : 'bg-[#1F5D2E] text-white border-[#164522]'
            }`}>
            <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
              <div>
                <span className="text-xs text-[#E0A526] font-bold uppercase tracking-wider">
                  {lang === 'hi' ? 'वर्तमान टोकन' : 'Active Token Number'}
                </span>
                <h2 className="text-2xl sm:text-3xl font-black font-mono mt-0.5">
                  {bookingData.token_number}
                </h2>
                <p className="text-xs text-[#FAF8F1]/80 mt-1">
                  {bookingData.farmer_name} | {bookingData.crop} ({bookingData.quantity_quintals} Qtl)
                </p>
              </div>

              {/* ETA Display Card */}
              {bookingData.status !== 'CANCELLED' && bookingData.status !== 'PAYMENT' && (
                <div className="bg-[#164522] border border-[#2E7D32] rounded p-3 text-center sm:text-right min-w-[170px]">
                  <div className="flex items-center justify-center sm:justify-end gap-1 text-[#E0A526] text-xs font-bold">
                    <Clock className="w-3.5 h-3.5 animate-spin" />
                    <span>{lang === 'hi' ? 'अनुमानित प्रतीक्षा (EWMA)' : 'Estimated Wait Time'}</span>
                  </div>
                  <div className="text-3xl font-black font-mono text-white mt-1">
                    ~{etaRemaining} <span className="text-xs font-sans font-normal text-[#EEF4E6]">{lang === 'hi' ? 'मिनट' : 'mins'}</span>
                  </div>
                  <div className="text-[10px] text-[#EEF4E6]/70 mt-0.5">
                    {lang === 'hi' ? 'ताजा तौल गति पर आधारित' : 'Based on real-time throughput'}
                  </div>
                </div>
              )}
            </div>
          </div>

          {/* 6-Stage Visual Progress Timeline */}
          <div className="bg-white rounded p-6 border border-[#B8C7AD] shadow-xs">
            <h3 className="font-bold text-sm text-[#1B1F1A] mb-6 flex items-center justify-between">
              <span>{lang === 'hi' ? 'उपार्जन यात्रा (6 चरण)' : 'Procurement Journey (6 Stages)'}</span>
              <span className="text-xs bg-[#EEF4E6] text-[#2E7D32] px-2 py-0.5 rounded font-bold font-mono">
                Status: {bookingData.status}
              </span>
            </h3>

            {/* Desktop Timeline */}
            <div className="hidden sm:grid grid-cols-6 gap-2 text-center relative">
              {STAGES.map((st, i) => {
                const IconC = st.icon;
                const isPassed = currentIdx >= i && bookingData.status !== 'CANCELLED';
                const isCurrent = currentIdx === i && bookingData.status !== 'CANCELLED';

                return (
                  <div key={st.key} className="flex flex-col items-center relative">
                    {/* Connecting Line */}
                    {i < STAGES.length - 1 && (
                      <div className={`absolute top-4 left-1/2 w-full h-1 -z-0 ${currentIdx > i ? 'bg-[#2E7D32]' : 'bg-gray-200'
                        }`}></div>
                    )}

                    <div className={`w-9 h-9 rounded-full flex items-center justify-center z-10 transition-all ${isCurrent
                        ? 'bg-[#E0A526] text-[#1B1F1A] ring-4 ring-[#FAF8F1] shadow-md font-bold'
                        : isPassed
                          ? 'bg-[#2E7D32] text-white shadow-xs'
                          : 'bg-gray-100 text-gray-400 border border-gray-300'
                      }`}>
                      <IconC className="w-4 h-4" />
                    </div>

                    <span className={`text-[11px] font-bold mt-2 ${isCurrent ? 'text-[#1F5D2E]' : isPassed ? 'text-[#1B1F1A]' : 'text-gray-400'
                      }`}>
                      {lang === 'hi' ? st.labelHi : st.labelEn}
                    </span>
                  </div>
                );
              })}
            </div>

            {/* Mobile Vertical Timeline */}
            <div className="sm:hidden space-y-3">
              {STAGES.map((st, i) => {
                const IconC = st.icon;
                const isPassed = currentIdx >= i && bookingData.status !== 'CANCELLED';
                const isCurrent = currentIdx === i && bookingData.status !== 'CANCELLED';

                return (
                  <div key={st.key} className="flex items-center gap-3">
                    <div className={`w-8 h-8 rounded-full flex items-center justify-center flex-shrink-0 ${isCurrent
                        ? 'bg-[#E0A526] text-[#1B1F1A] font-bold ring-2 ring-[#1F5D2E]'
                        : isPassed
                          ? 'bg-[#2E7D32] text-white'
                          : 'bg-gray-100 text-gray-400 border border-gray-300'
                      }`}>
                      <IconC className="w-4 h-4" />
                    </div>
                    <div className="flex-1">
                      <span className={`text-xs font-bold ${isCurrent ? 'text-[#1F5D2E]' : isPassed ? 'text-[#1B1F1A]' : 'text-gray-400'
                        }`}>
                        {lang === 'hi' ? st.labelHi : st.labelEn}
                      </span>
                    </div>
                    {isCurrent && (
                      <span className="text-[10px] bg-[#E0A526] text-[#1B1F1A] font-bold px-1.5 py-0.5 rounded">
                        Active
                      </span>
                    )}
                  </div>
                );
              })}
            </div>
          </div>

          {/* Details Grid */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div className="bg-white rounded p-4 border border-[#B8C7AD] text-xs space-y-2">
              <h4 className="font-bold text-[#1F5D2E] text-xs uppercase tracking-wider border-b border-[#D9E2D2] pb-1">
                {lang === 'hi' ? 'स्लॉट एवं केंद्र विवरण' : 'Mandi & Slot Details'}
              </h4>
              <div className="flex justify-between">
                <span className="text-[#5C6558]">{lang === 'hi' ? 'उपार्जन केंद्र' : 'Centre'}:</span>
                <span className="font-bold text-right">{bookingData.centre_name_hi}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-[#5C6558]">{lang === 'hi' ? 'केंद्र कोड' : 'Centre Code'}:</span>
                <span className="font-mono font-bold text-[#1F5D2E]">{bookingData.centre_code}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-[#5C6558]">{lang === 'hi' ? 'आवंटित समय' : 'Time Window'}:</span>
                <span className="font-bold">{bookingData.slot_date} ({bookingData.slot_time})</span>
              </div>
            </div>

            <div className="bg-white rounded p-4 border border-[#B8C7AD] text-xs space-y-2">
              <h4 className="font-bold text-[#1F5D2E] text-xs uppercase tracking-wider border-b border-[#D9E2D2] pb-1">
                {lang === 'hi' ? 'किसान एवं फसल विवरण' : 'Farmer & Crop Details'}
              </h4>
              <div className="flex justify-between">
                <span className="text-[#5C6558]">{lang === 'hi' ? 'पंजीकृत किसान' : 'Farmer Name'}:</span>
                <span className="font-bold">{bookingData.farmer_name}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-[#5C6558]">{lang === 'hi' ? 'फसल' : 'Crop'}:</span>
                <span className="font-bold">{bookingData.crop}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-[#5C6558]">{lang === 'hi' ? 'मात्रा' : 'Quantity'}:</span>
                <span className="font-bold">{bookingData.quantity_quintals} {lang === 'hi' ? 'क्विंटल' : 'Qtl'}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-[#5C6558]">{lang === 'hi' ? 'एसएमएस मोबाइल' : 'Alert Mobile'}:</span>
                <span className="font-mono">{bookingData.phone_masked}</span>
              </div>
            </div>
          </div>

          {/* Audit Trail / Timeline Events */}
          {timeline.length > 0 && (
            <div className="bg-white rounded p-4 border border-[#B8C7AD] text-xs">
              <h4 className="font-bold text-[#1F5D2E] text-xs uppercase tracking-wider border-b border-[#D9E2D2] pb-2 mb-3">
                {lang === 'hi' ? 'ऑडिट लॉग एवं स्थिति इतिहास' : 'Audit Trail & Event History'}
              </h4>
              <div className="space-y-2.5">
                {timeline.map((ev) => (
                  <div key={ev.id} className="flex items-start justify-between border-b border-[#F4F6F0] pb-2 last:border-0">
                    <div>
                      <div className="font-bold text-[#1B1F1A] flex items-center gap-1.5">
                        <span>{ev.to_status}</span>
                        {ev.is_manual && (
                          <span className="bg-amber-100 text-amber-900 text-[10px] px-1 rounded font-normal">
                            Manual entry ({ev.manual_reason || 'Staff'})
                          </span>
                        )}
                      </div>
                      <p className="text-[#5C6558] text-[11px] mt-0.5">{ev.note}</p>
                    </div>
                    <span className="text-[10px] text-[#5C6558] font-mono whitespace-nowrap pl-2">
                      {new Date(ev.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Actions: Cancel Booking */}
          {bookingData.status === 'BOOKED' && (
            <div className="pt-2 flex justify-end">
              <button
                onClick={handleCancelBooking}
                className="text-xs text-red-700 hover:text-red-900 font-bold border border-red-300 hover:bg-red-50 px-3 py-1.5 rounded transition-colors"
              >
                {lang === 'hi' ? 'स्लॉट निरस्त करें (Cancel)' : 'Cancel Booking'}
              </button>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
