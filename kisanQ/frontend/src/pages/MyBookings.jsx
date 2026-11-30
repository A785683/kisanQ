import React, { useEffect, useState } from 'react';
import { apiUrl } from '../utils/api';
import { Calendar, Package, Clock, AlertCircle, RefreshCw, XCircle } from 'lucide-react';

export default function MyBookings({ lang, farmerUser, onTrack, onNavigateLogin }) {
  const [rows, setRows] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const t = (hi, en) => (lang === 'hi' ? hi : en);

  const load = async () => {
    setLoading(true);
    setError('');
    try {
      const res = await fetch(apiUrl('/api/v1/bookings/my'), {
        headers: { Authorization: `Bearer ${farmerUser?.access_token || ''}` },
      });
      const data = await res.json().catch(() => []);
      if (!res.ok) throw new Error(data.detail || 'Failed to load bookings');
      setRows(Array.isArray(data) ? data : []);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (farmerUser?.access_token) load();
    else setLoading(false);
  }, [farmerUser?.access_token]);

  const cancelBooking = async (b) => {
    if (!window.confirm(t('क्या आप यह बुकिंग निरस्त करना चाहते हैं?', 'Are you sure you want to cancel this booking?'))) {
      return;
    }
    try {
      const res = await fetch(apiUrl(`/api/v1/bookings/${b.id}/cancel`), {
        method: 'POST',
        headers: { Authorization: `Bearer ${farmerUser?.access_token || ''}` },
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(data.detail || 'Cancel failed');
      await load();
    } catch (e) {
      alert(e.message);
    }
  };

  if (!farmerUser) {
    return (
      <div className="max-w-xl mx-auto px-4 py-12 text-center space-y-4">
        <div className="bg-amber-50 border border-amber-300 text-amber-900 rounded p-6 text-sm space-y-3">
          <AlertCircle className="w-8 h-8 text-amber-600 mx-auto" />
          <p className="font-bold">
            {t('अपनी बुकिंग देखने के लिए कृपया किसान लॉगिन करें।', 'Please log in as a farmer to view your bookings.')}
          </p>
          {onNavigateLogin && (
            <button
              type="button"
              onClick={onNavigateLogin}
              className="bg-[#1F5D2E] hover:bg-[#164522] text-white font-bold px-5 py-2 rounded text-xs"
            >
              {t('किसान लॉगिन पर जाएं', 'Go to Farmer Login')}
            </button>
          )}
        </div>
      </div>
    );
  }

  return (
    <div className="max-w-6xl mx-auto px-4 sm:px-8 py-8 space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <div className="text-xs font-bold text-[#2E7D32] uppercase">
            {t('किसान बुकिंग इतिहास', 'Farmer Bookings')}
          </div>
          <h1 className="text-2xl font-bold font-serif text-[#1F5D2E]">
            {t('मेरी बुकिंग', 'My Bookings')}
          </h1>
        </div>
        <button
          type="button"
          onClick={load}
          className="text-sm font-bold text-[#1F5D2E] flex items-center gap-1 hover:underline"
        >
          <RefreshCw className="w-4 h-4" /> {t('रीफ्रेश', 'Refresh')}
        </button>
      </div>

      {error && (
        <div className="bg-red-50 border-l-4 border-red-600 p-3 text-sm text-red-800 flex gap-2">
          <AlertCircle className="w-4 h-4 mt-0.5 flex-shrink-0" />
          <span>{error}</span>
        </div>
      )}

      <div className="bg-white rounded border border-[#B8C7AD] overflow-x-auto">
        <table className="w-full text-sm">
          <thead className="bg-[#EEF4E6] text-[#164522]">
            <tr>
              <th className="p-3 text-left">{t('टोकन', 'Token')}</th>
              <th className="p-3 text-left">{t('मंडी केंद्र', 'Centre')}</th>
              <th className="p-3 text-left">{t('स्लॉट', 'Slot')}</th>
              <th className="p-3 text-left">{t('फसल', 'Crop')}</th>
              <th className="p-3 text-left">{t('स्थिति', 'Status')}</th>
              <th className="p-3 text-left">{t('कार्रवाई', 'Action')}</th>
            </tr>
          </thead>
          <tbody>
            {loading ? (
              <tr>
                <td className="p-4 text-[#5C6558]" colSpan="6">
                  {t('बुकिंग लोड हो रही हैं...', 'Loading bookings...')}
                </td>
              </tr>
            ) : rows.length === 0 ? (
              <tr>
                <td className="p-4 text-[#5C6558]" colSpan="6">
                  {t('कोई बुकिंग नहीं मिली।', 'No bookings found.')}
                </td>
              </tr>
            ) : (
              rows.map((b) => (
                <tr key={b.id} className="border-t border-[#E5ECD9]">
                  <td className="p-3 font-mono font-bold text-[#1F5D2E]">{b.token_number}</td>
                  <td className="p-3">
                    <div className="font-semibold">{b.centre_name_hi}</div>
                    <div className="text-xs text-[#5C6558]">{b.centre_code}</div>
                  </td>
                  <td className="p-3 text-xs">
                    <div>
                      <Calendar className="inline w-3 h-3 mr-1" />
                      {b.slot_date}
                    </div>
                    <div>
                      <Clock className="inline w-3 h-3 mr-1" />
                      {b.slot_time}
                    </div>
                  </td>
                  <td className="p-3">
                    <Package className="inline w-3 h-3 mr-1" />
                    {b.crop} ({b.quantity_quintals} Qtl)
                  </td>
                  <td className="p-3">
                    <span className="px-2 py-0.5 rounded bg-[#EEF4E6] text-[#1F5D2E] text-xs font-bold">
                      {b.status}
                    </span>
                  </td>
                  <td className="p-3 space-x-3">
                    <button
                      type="button"
                      onClick={() => onTrack?.(b.token_number)}
                      className="text-[#1F5D2E] font-bold underline"
                    >
                      {t('ट्रैक करें', 'Track')}
                    </button>
                    {['BOOKED', 'ARRIVED', 'WEIGHED', 'QUALITY_CHECK'].includes(b.status) && (
                      <button
                        type="button"
                        onClick={() => cancelBooking(b)}
                        className="text-red-700 font-bold underline"
                      >
                        <XCircle className="inline w-3 h-3 mr-0.5" />
                        {t('निरस्त करें', 'Cancel')}
                      </button>
                    )}
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
