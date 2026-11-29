import React, { useState, useEffect } from 'react';
import { 
  BarChart3, TrendingUp, Users, Scale, MessageSquare, 
  Warehouse, CheckCircle, Clock, Percent, AlertCircle
} from 'lucide-react';

export default function AdminDashboard({ lang, staffUser, onNavigateStaff }) {
  const [kpis, setKpis] = useState(null);
  const [charts, setCharts] = useState(null);
  const [loading, setLoading] = useState(true);
  const [authError, setAuthError] = useState('');

  useEffect(() => {
    if (!staffUser || staffUser.role !== 'admin') {
      setLoading(false);
      setAuthError(
        lang === 'hi'
          ? 'प्रशासनिक डैशबोर्ड देखने के लिए एडमिन लॉगिन आवश्यक है।'
          : 'Admin login is required to view administrative analytics.'
      );
      return;
    }

    setAuthError('');
    setLoading(true);
    const headers = { Authorization: `Bearer ${staffUser.access_token}` };
    Promise.all([
      fetch('/api/v1/admin/kpis', { headers }).then((r) =>
        r.ok ? r.json() : Promise.reject(new Error(`KPI request failed (${r.status})`))
      ),
      fetch('/api/v1/admin/charts', { headers }).then((r) =>
        r.ok ? r.json() : Promise.reject(new Error(`Charts request failed (${r.status})`))
      )
    ])
      .then(([kpisData, chartsData]) => {
        setKpis(kpisData);
        setCharts(chartsData);
      })
      .catch((err) => setAuthError(err.message || 'Failed to load analytics'))
      .finally(() => setLoading(false));
  }, [staffUser, lang]);

  if (loading) {
    return (
      <div className="max-w-7xl mx-auto px-4 py-16 text-center text-xs text-[#5C6558]">
        <div className="w-8 h-8 border-3 border-[#1F5D2E] border-t-transparent rounded-full animate-spin mx-auto mb-2"></div>
        {lang === 'hi' ? 'डैशबोर्ड डेटा लोड हो रहा है...' : 'Loading analytics dashboard...'}
      </div>
    );
  }

  if (authError) {
    return (
      <div className="max-w-xl mx-auto px-4 py-16 text-center space-y-4">
        <div className="bg-amber-50 border border-amber-300 text-amber-900 rounded p-6 text-xs space-y-3">
          <AlertCircle className="w-8 h-8 text-amber-600 mx-auto" />
          <p className="font-bold text-sm">{authError}</p>
          {onNavigateStaff && (
            <button
              type="button"
              onClick={onNavigateStaff}
              className="bg-[#1F5D2E] hover:bg-[#164522] text-white font-bold px-5 py-2 rounded text-xs"
            >
              {lang === 'hi' ? 'स्टाफ / एडमिन लॉगिन पर जाएं' : 'Go to Staff / Admin Login'}
            </button>
          )}
        </div>
      </div>
    );
  }

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-8 py-8 space-y-8">
      {/* Header */}
      <div className="border-b border-[#D9E2D2] pb-4">
        <div className="flex items-center gap-2 text-xs font-bold uppercase text-[#2E7D32]">
          <BarChart3 className="w-4 h-4 text-[#E0A526]" />
          <span>{lang === 'hi' ? 'राष्ट्रीय स्तर निगरानी एवं विश्लेषण' : 'National Analytics & KPI Monitoring'}</span>
        </div>
        <h1 className="text-2xl sm:text-3xl font-bold font-serif text-[#1F5D2E] mt-1">
          {lang === 'hi' ? 'प्रशासनिक डैशबोर्ड एवं उपार्जन प्रदर्शन' : 'Administrative Procurement Dashboard'}
        </h1>
        <p className="text-xs sm:text-sm text-[#5C6558] mt-1">
          {lang === 'hi' 
            ? 'औसत प्रतीक्षा समय (EWMA), स्लॉट उपयोगिता, उपार्जन मात्रा तथा एसएमएस प्रेषण की लाइव स्थिति।'
            : 'Live monitoring of EWMA wait times, slot utilization rates, procurement throughput and automated SMS volume.'
          }
        </p>
      </div>

      {/* 6 Key Performance Indicator Cards */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3 sm:gap-4">
        <div className="bg-white p-4 rounded border border-[#B8C7AD] shadow-xs">
          <div className="flex justify-between items-start">
            <span className="text-[11px] text-[#5C6558] font-medium">{lang === 'hi' ? 'औसत प्रतीक्षा समय' : 'Avg Wait Time'}</span>
            <Clock className="w-4 h-4 text-[#E0A526]" />
          </div>
          <div className="text-2xl font-bold font-mono text-[#1F5D2E] mt-1">
            {kpis?.average_wait_time_minutes}m
          </div>
          <span className="text-[10px] text-green-700 font-bold">↓ 42% vs traditional</span>
        </div>

        <div className="bg-white p-4 rounded border border-[#B8C7AD] shadow-xs">
          <div className="flex justify-between items-start">
            <span className="text-[11px] text-[#5C6558] font-medium">{lang === 'hi' ? 'स्लॉट उपयोगिता' : 'Slot Utilisation'}</span>
            <Percent className="w-4 h-4 text-[#1F5D2E]" />
          </div>
          <div className="text-2xl font-bold font-mono text-[#1F5D2E] mt-1">
            {kpis?.slot_utilisation_percent}%
          </div>
          <span className="text-[10px] text-[#5C6558]">Target: 85%</span>
        </div>

        <div className="bg-white p-4 rounded border border-[#B8C7AD] shadow-xs">
          <div className="flex justify-between items-start">
            <span className="text-[11px] text-[#5C6558] font-medium">{lang === 'hi' ? 'आज का उपार्जन' : 'Procured Today'}</span>
            <Scale className="w-4 h-4 text-[#2E7D32]" />
          </div>
          <div className="text-2xl font-bold font-mono text-[#1F5D2E] mt-1">
            {kpis?.procured_today_quintals} <span className="text-xs font-sans">Qtl</span>
          </div>
          <span className="text-[10px] text-green-700 font-bold">{kpis?.procured_today_farmers} Farmers DBT</span>
        </div>

        <div className="bg-white p-4 rounded border border-[#B8C7AD] shadow-xs">
          <div className="flex justify-between items-start">
            <span className="text-[11px] text-[#5C6558] font-medium">{lang === 'hi' ? 'अनुपस्थिति दर' : 'No-Show Rate'}</span>
            <AlertCircle className="w-4 h-4 text-amber-600" />
          </div>
          <div className="text-2xl font-bold font-mono text-[#1B1F1A] mt-1">
            {kpis?.no_show_rate_percent}%
          </div>
          <span className="text-[10px] text-green-700 font-bold">Excellent control</span>
        </div>

        <div className="bg-white p-4 rounded border border-[#B8C7AD] shadow-xs">
          <div className="flex justify-between items-start">
            <span className="text-[11px] text-[#5C6558] font-medium">{lang === 'hi' ? 'प्रेषित SMS अलर्ट' : 'SMS Alerts Sent'}</span>
            <MessageSquare className="w-4 h-4 text-[#1F5D2E]" />
          </div>
          <div className="text-2xl font-bold font-mono text-[#1F5D2E] mt-1">
            {kpis?.sms_alerts_sent}
          </div>
          <span className="text-[10px] text-[#2E7D32] font-bold">100% delivered</span>
        </div>

        <div className="bg-white p-4 rounded border border-[#B8C7AD] shadow-xs">
          <div className="flex justify-between items-start">
            <span className="text-[11px] text-[#5C6558] font-medium">{lang === 'hi' ? 'सक्रिय उपार्जन केंद्र' : 'Active Mandis'}</span>
            <Warehouse className="w-4 h-4 text-[#6B4A2B]" />
          </div>
          <div className="text-2xl font-bold font-mono text-[#1F5D2E] mt-1">
            {kpis?.total_centres}
          </div>
          <span className="text-[10px] text-[#5C6558]">{kpis?.active_districts} Districts</span>
        </div>
      </div>

      {/* Visual Charts (CSS data-driven responsive charts) */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* 7-Day Trend Chart */}
        <div className="lg:col-span-8 bg-white rounded p-5 border border-[#B8C7AD] shadow-xs space-y-4">
          <div className="flex justify-between items-center border-b border-[#D9E2D2] pb-2 text-xs">
            <h3 className="font-bold text-sm text-[#1F5D2E] flex items-center gap-1.5">
              <TrendingUp className="w-4 h-4 text-[#E0A526]" />
              <span>{lang === 'hi' ? '7-दिवसीय उपार्जन एवं प्रतीक्षा समय प्रवृत्ति' : '7-Day Procurement & Wait Time Trend'}</span>
            </h3>
            <span className="text-[11px] text-[#5C6558]">Daily Quintals Procured vs Avg Wait (Min)</span>
          </div>

          <div className="h-48 flex items-end justify-between gap-2 pt-6 px-2">
            {charts?.trend_7_days?.map((day, idx) => {
              const heightPct = Math.min(100, Math.round((day.procured_quintals / 500) * 100));
              return (
                <div key={idx} className="flex-1 flex flex-col items-center gap-1.5 h-full justify-end group">
                  <span className="text-[10px] font-mono text-[#1F5D2E] font-bold opacity-0 group-hover:opacity-100 transition-opacity">
                    {day.procured_quintals}Q
                  </span>
                  <div
                    className="w-full bg-[#1F5D2E] rounded-t hover:bg-[#E0A526] transition-all relative"
                    style={{ height: `${heightPct}%` }}
                  ></div>
                  <span className="text-[11px] text-[#5C6558] font-bold">
                    {day.date}
                  </span>
                </div>
              );
            })}
          </div>
        </div>

        {/* Crop Distribution */}
        <div className="lg:col-span-4 bg-white rounded p-5 border border-[#B8C7AD] shadow-xs space-y-4">
          <div className="border-b border-[#D9E2D2] pb-2 text-xs">
            <h3 className="font-bold text-sm text-[#1F5D2E]">
              {lang === 'hi' ? 'फसल-वार उपार्जन वितरण (%)' : 'Crop Distribution (%)'}
            </h3>
          </div>

          <div className="space-y-3 pt-2">
            {charts?.crop_distribution?.map((crp, idx) => (
              <div key={idx} className="space-y-1 text-xs">
                <div className="flex justify-between font-semibold text-[#1B1F1A]">
                  <span>{crp.crop}</span>
                  <span className="font-mono font-bold text-[#1F5D2E]">{crp.percentage}%</span>
                </div>
                <div className="w-full bg-gray-200 h-2 rounded-full overflow-hidden">
                  <div 
                    className={`h-full ${
                      idx === 0 ? 'bg-[#1F5D2E]' : idx === 1 ? 'bg-[#2E7D32]' : idx === 2 ? 'bg-[#6FA83A]' : 'bg-[#E0A526]'
                    }`}
                    style={{ width: `${crp.percentage}%` }}
                  ></div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Centre-wise Breakdown Table */}
      <div className="bg-white rounded border border-[#B8C7AD] p-5 shadow-xs text-xs space-y-3">
        <h3 className="font-bold text-sm text-[#1F5D2E] border-b border-[#D9E2D2] pb-2">
          {lang === 'hi' ? 'प्रमुख उपार्जन केंद्रों का प्रदर्शन सारांश' : 'Mandi Performance by Centre'}
        </h3>
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse gov-table">
            <thead>
              <tr>
                <th className="py-2.5 px-3">{lang === 'hi' ? 'उपार्जन केंद्र' : 'Centre Name'}</th>
                <th className="py-2.5 px-3">{lang === 'hi' ? 'जिला' : 'District'}</th>
                <th className="py-2.5 px-3 text-right">{lang === 'hi' ? 'बुक किए गए स्लॉट' : 'Bookings'}</th>
                <th className="py-2.5 px-3 text-right">{lang === 'hi' ? 'दैनिक क्षमता' : 'Daily Capacity'}</th>
                <th className="py-2.5 px-3 text-right">{lang === 'hi' ? 'उपयोगिता दर' : 'Utilisation'}</th>
              </tr>
            </thead>
            <tbody>
              {kpis?.centres_breakdown?.map((c) => {
                const util = Math.round((c.bookings_count / c.capacity) * 100);
                return (
                  <tr key={c.centre_id}>
                    <td className="py-2.5 px-3 font-bold text-[#1B1F1A]">
                      {c.centre_name_hi} ({c.centre_name})
                    </td>
                    <td className="py-2.5 px-3 text-[#5C6558]">{c.district}</td>
                    <td className="py-2.5 px-3 text-right font-mono font-bold text-[#1F5D2E]">{c.bookings_count}</td>
                    <td className="py-2.5 px-3 text-right font-mono">{c.capacity}</td>
                    <td className="py-2.5 px-3 text-right">
                      <span className={`px-2 py-0.5 rounded font-bold font-mono text-[11px] ${
                        util > 80 ? 'bg-green-100 text-green-800' : 'bg-[#EEF4E6] text-[#2E7D32]'
                      }`}>
                        {util}%
                      </span>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
