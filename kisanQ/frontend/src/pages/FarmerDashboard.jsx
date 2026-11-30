import React, { useState, useEffect } from 'react';
import { apiUrl } from '../utils/api';
import {
  User, MapPin, Calendar, Clock, Package, ShieldCheck,
  TrendingUp, CheckCircle2, AlertCircle, RefreshCw, XCircle,
  ExternalLink, ChevronRight, Phone, KeyRound, Languages, ArrowRight
} from 'lucide-react';

const STATUS_CONFIG = {
  BOOKED: { labelHi: 'स्लॉट बुक', labelEn: 'Booked', bg: 'bg-blue-50', text: 'text-blue-700', border: 'border-blue-200' },
  ARRIVED: { labelHi: 'मंडी में उपस्थित', labelEn: 'Arrived at Mandi', bg: 'bg-amber-50', text: 'text-amber-700', border: 'border-amber-200' },
  WEIGHED: { labelHi: 'तौल संपन्न', labelEn: 'Weighed', bg: 'bg-purple-50', text: 'text-purple-700', border: 'border-purple-200' },
  QUALITY_CHECK: { labelHi: 'गुणवत्ता परीक्षण', labelEn: 'Quality Check', bg: 'bg-indigo-50', text: 'text-indigo-700', border: 'border-indigo-200' },
  PROCURED: { labelHi: 'उपार्जित (स्वीकृत)', labelEn: 'Procured', bg: 'bg-emerald-50', text: 'text-emerald-700', border: 'border-emerald-200' },
  PAYMENT: { labelHi: 'भुगतान प्रक्रियाधीन', labelEn: 'Payment In Process', bg: 'bg-green-50', text: 'text-green-800', border: 'border-green-300' },
  CANCELLED: { labelHi: 'निरस्त', labelEn: 'Cancelled', bg: 'bg-red-50', text: 'text-red-700', border: 'border-red-200' },
};

export default function FarmerDashboard({
  lang,
  farmerUser,
  onNavigateTab,
  onTrackToken,
  onLogout,
  onProfileUpdated,
}) {
  const [activeSubTab, setActiveSubTab] = useState('bookings'); // 'bookings' | 'profile' | 'guidelines'
  const [profile, setProfile] = useState(null);
  const [bookings, setBookings] = useState([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState('');
  const [successMsg, setSuccessMsg] = useState('');

  // Profile Edit State
  const [savingProfile, setSavingProfile] = useState(false);
  const [editForm, setEditForm] = useState({
    name: '',
    state: '',
    district: '',
    tehsil: '',
    village: '',
    pin_code: '',
    language_pref: 'hi',
  });

  // Mobile Change State
  const [showPhoneModal, setShowPhoneModal] = useState(false);
  const [newPhone, setNewPhone] = useState('');
  const [phoneOtp, setPhoneOtp] = useState('');
  const [phoneStep, setPhoneStep] = useState('input'); // 'input' | 'otp'
  const [phoneLoading, setPhoneLoading] = useState(false);
  const [phoneDevOtp, setPhoneDevOtp] = useState('');

  const t = (hi, en) => (lang === 'hi' ? hi : en);

  const authHeaders = () => ({
    'Content-Type': 'application/json',
    Authorization: `Bearer ${farmerUser?.access_token || ''}`,
  });

  const loadData = async () => {
    if (!farmerUser?.access_token) return;
    setError('');
    try {
      const [profRes, bookRes] = await Promise.all([
        fetch(apiUrl('/api/v1/farmers/me'), { headers: authHeaders() }),
        fetch(apiUrl('/api/v1/bookings/my'), { headers: authHeaders() }),
      ]);

      if (profRes.ok) {
        const profData = await profRes.json();
        setProfile(profData);
        setEditForm({
          name: profData.name || '',
          state: profData.state || 'Madhya Pradesh',
          district: profData.district || 'Indore',
          tehsil: profData.tehsil || '',
          village: profData.village || '',
          pin_code: profData.pin_code || '',
          language_pref: profData.language_pref || 'hi',
        });
      }

      if (bookRes.ok) {
        const bookData = await bookRes.json();
        setBookings(Array.isArray(bookData) ? bookData : []);
      }
    } catch (e) {
      setError(e.message || t('डेटा लोड करने में त्रुटि हुई।', 'Failed to load dashboard data.'));
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [farmerUser?.access_token]);

  const handleRefresh = () => {
    setRefreshing(true);
    loadData();
  };

  // Cancel Booking
  const handleCancelBooking = async (b) => {
    if (!window.confirm(t(
      `क्या आप टोकन ${b.token_number} की बुकिंग निरस्त करना चाहते हैं?`,
      `Are you sure you want to cancel booking for token ${b.token_number}?`
    ))) {
      return;
    }
    try {
      const res = await fetch(apiUrl(`/api/v1/bookings/${b.id}/cancel`), {
        method: 'POST',
        headers: authHeaders(),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(data.detail || 'Cancel failed');
      setSuccessMsg(t('बुकिंग सफलतापूर्वक निरस्त कर दी गई है।', 'Booking cancelled successfully.'));
      setTimeout(() => setSuccessMsg(''), 4000);
      loadData();
    } catch (e) {
      alert(e.message);
    }
  };

  // Save Profile Changes
  const handleSaveProfile = async (e) => {
    e.preventDefault();
    setSavingProfile(true);
    setError('');
    setSuccessMsg('');
    try {
      const res = await fetch(apiUrl('/api/v1/farmers/me'), {
        method: 'PATCH',
        headers: authHeaders(),
        body: JSON.stringify(editForm),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(data.detail || 'Failed to update profile');
      setProfile(data);
      setSuccessMsg(t('प्रोफ़ाइल सफलतापूर्वक अपडेट हो गई!', 'Profile updated successfully!'));
      setTimeout(() => setSuccessMsg(''), 4000);
      onProfileUpdated?.(data);
    } catch (e) {
      setError(e.message);
    } finally {
      setSavingProfile(false);
    }
  };

  // Change Phone Request
  const handleRequestPhoneChange = async (e) => {
    e.preventDefault();
    const clean = newPhone.replace(/\D/g, '').slice(0, 10);
    if (clean.length !== 10) {
      alert(t('कृपया 10 अंकों का वैध मोबाइल नंबर दर्ज करें।', 'Enter a valid 10-digit mobile number.'));
      return;
    }
    setPhoneLoading(true);
    try {
      const res = await fetch(apiUrl('/api/v1/farmers/request-phone-change'), {
        method: 'POST',
        headers: authHeaders(),
        body: JSON.stringify({ new_phone: clean }),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(data.detail || 'Request failed');
      if (data.debug_otp) setPhoneDevOtp(data.debug_otp);
      setPhoneStep('otp');
    } catch (e) {
      alert(e.message);
    } finally {
      setPhoneLoading(false);
    }
  };

  // Verify Phone Change
  const handleVerifyPhoneChange = async (e) => {
    e.preventDefault();
    const cleanOtp = phoneOtp.replace(/\D/g, '');
    if (cleanOtp.length < 4) {
      alert(t('कृपया वैध OTP दर्ज करें।', 'Enter a valid OTP.'));
      return;
    }
    setPhoneLoading(true);
    try {
      const res = await fetch(apiUrl('/api/v1/farmers/verify-phone-change'), {
        method: 'POST',
        headers: authHeaders(),
        body: JSON.stringify({ new_phone: newPhone.replace(/\D/g, '').slice(0, 10), otp: cleanOtp }),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(data.detail || 'Verification failed');
      setSuccessMsg(t('मोबाइल नंबर सफलतापूर्वक बदल दिया गया है!', 'Mobile number updated successfully!'));
      setShowPhoneModal(false);
      setPhoneStep('input');
      setNewPhone('');
      setPhoneOtp('');
      setPhoneDevOtp('');
      loadData();
    } catch (e) {
      alert(e.message);
    } finally {
      setPhoneLoading(false);
    }
  };

  // Stats calculation
  const activeBookings = bookings.filter((b) => !['PROCURED', 'PAYMENT', 'CANCELLED'].includes(b.status));
  const completedBookings = bookings.filter((b) => ['PROCURED', 'PAYMENT'].includes(b.status));
  const totalQuintals = bookings
    .filter((b) => b.status !== 'CANCELLED')
    .reduce((sum, b) => sum + (parseFloat(b.quantity_quintals) || 0), 0);

  if (loading) {
    return (
      <div className="max-w-6xl mx-auto px-4 py-16 text-center space-y-3">
        <RefreshCw className="w-8 h-8 text-[#1F5D2E] animate-spin mx-auto" />
        <p className="text-sm font-semibold text-[#5C6558]">
          {t('किसान डैशबोर्ड लोड हो रहा है...', 'Loading Farmer Dashboard...')}
        </p>
      </div>
    );
  }

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6 space-y-6">
      {/* 1. Header Banner */}
      <div className="bg-gradient-to-r from-[#1B4D27] via-[#1F5D2E] to-[#164522] rounded-xl shadow-md text-white p-6 sm:p-8 relative overflow-hidden">
        <div className="absolute right-0 top-0 bottom-0 w-1/3 bg-white/5 pointer-events-none transform skew-x-12" />
        
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 relative z-10">
          <div className="space-y-1">
            <div className="inline-flex items-center gap-2 bg-[#E0A526] text-[#1B1F1A] text-xs font-black uppercase px-2.5 py-0.5 rounded tracking-wide">
              <ShieldCheck className="w-3.5 h-3.5" />
              <span>{t('सत्यापित किसान पोर्टल', 'Verified Farmer Portal')}</span>
            </div>
            <h1 className="text-2xl sm:text-3xl font-extrabold font-serif">
              {t('नमस्ते, ', 'Welcome, ')}
              <span className="text-[#E0A526]">{profile?.name || farmerUser?.username || t('किसान मित्र', 'Farmer')}</span>
            </h1>
            <p className="text-xs sm:text-sm text-[#EEF4E6]/90 flex flex-wrap items-center gap-3 pt-1">
              <span><strong>{t('किसान आईडी: ', 'Farmer ID: ')}</strong>KQ-FARM-{profile?.id || farmerUser?.farmer_id || '001'}</span>
              <span>•</span>
              <span><strong>{t('मोबाइल: ', 'Phone: ')}</strong>{profile?.phone_masked || farmerUser?.phone || 'XXXXXX'}</span>
              <span>•</span>
              <span className="flex items-center gap-1">
                <MapPin className="w-3.5 h-3.5 text-[#E0A526]" />
                {profile?.district || 'Indore'}, {profile?.state || 'Madhya Pradesh'}
              </span>
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2.5">
            <button
              onClick={handleRefresh}
              disabled={refreshing}
              className="bg-white/10 hover:bg-white/20 border border-white/20 text-white px-3.5 py-2 rounded-lg text-xs font-bold flex items-center gap-1.5 transition-all"
            >
              <RefreshCw className={`w-3.5 h-3.5 ${refreshing ? 'animate-spin' : ''}`} />
              <span>{t('रिफ्रेश', 'Refresh')}</span>
            </button>
            <button
              onClick={() => onNavigateTab?.('book')}
              className="bg-[#E0A526] hover:bg-[#C8911C] text-[#1B1F1A] px-4 py-2 rounded-lg text-xs font-black flex items-center gap-1.5 shadow-sm transition-all"
            >
              <Package className="w-4 h-4" />
              <span>{t('नया स्लॉट बुक करें', 'Book New Slot')}</span>
            </button>
          </div>
        </div>
      </div>

      {/* Notifications / Alerts */}
      {successMsg && (
        <div className="bg-emerald-50 border border-emerald-300 text-emerald-900 rounded-lg p-3 text-xs sm:text-sm flex items-center gap-2 shadow-xs">
          <CheckCircle2 className="w-4 h-4 text-emerald-600 flex-shrink-0" />
          <span>{successMsg}</span>
        </div>
      )}
      {error && (
        <div className="bg-red-50 border border-red-300 text-red-900 rounded-lg p-3 text-xs sm:text-sm flex items-center gap-2 shadow-xs">
          <AlertCircle className="w-4 h-4 text-red-600 flex-shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* 2. Key Metrics Tiles */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="bg-white border border-[#D9E2D2] rounded-xl p-4 shadow-xs">
          <div className="text-xs font-bold text-[#5C6558] uppercase flex items-center justify-between">
            <span>{t('सक्रिय बुकिंग', 'Active Bookings')}</span>
            <span className="w-2 h-2 rounded-full bg-blue-500 animate-pulse" />
          </div>
          <div className="text-2xl sm:text-3xl font-black text-[#1F5D2E] mt-1 font-mono">
            {activeBookings.length}
          </div>
          <div className="text-[11px] text-[#5C6558] mt-1">
            {t('मंडी आगमन एवं कतार में', 'In queue or awaiting slot')}
          </div>
        </div>

        <div className="bg-white border border-[#D9E2D2] rounded-xl p-4 shadow-xs">
          <div className="text-xs font-bold text-[#5C6558] uppercase flex items-center justify-between">
            <span>{t('उपार्जन संपन्न', 'Procured Slots')}</span>
            <CheckCircle2 className="w-4 h-4 text-emerald-600" />
          </div>
          <div className="text-2xl sm:text-3xl font-black text-emerald-700 mt-1 font-mono">
            {completedBookings.length}
          </div>
          <div className="text-[11px] text-[#5C6558] mt-1">
            {t('तौल व गुणवत्ता स्वीकृत', 'Weighed & quality cleared')}
          </div>
        </div>

        <div className="bg-white border border-[#D9E2D2] rounded-xl p-4 shadow-xs">
          <div className="text-xs font-bold text-[#5C6558] uppercase flex items-center justify-between">
            <span>{t('कुल उपज मात्रा', 'Total Crop Quantity')}</span>
            <TrendingUp className="w-4 h-4 text-[#E0A526]" />
          </div>
          <div className="text-2xl sm:text-3xl font-black text-[#1B1F1A] mt-1 font-mono">
            {totalQuintals.toFixed(1)} <span className="text-sm font-normal text-[#5C6558]">{t('क्विंटल', 'Qtl')}</span>
          </div>
          <div className="text-[11px] text-[#5C6558] mt-1">
            {t('अबतक बुक की गई उपज', 'Cumulative booked volume')}
          </div>
        </div>

        <div className="bg-white border border-[#D9E2D2] rounded-xl p-4 shadow-xs">
          <div className="text-xs font-bold text-[#5C6558] uppercase flex items-center justify-between">
            <span>{t('टोकन ट्रैकिंग', 'Live Token Track')}</span>
            <Clock className="w-4 h-4 text-indigo-600" />
          </div>
          <div className="text-sm font-bold text-[#1F5D2E] mt-1">
            {activeBookings[0] ? activeBookings[0].token_number : t('कोई सक्रिय टोकन नहीं', 'No active token')}
          </div>
          <button
            onClick={() => {
              if (activeBookings[0]) {
                onTrackToken?.(activeBookings[0].token_number);
              } else {
                onNavigateTab?.('track');
              }
            }}
            className="text-xs font-bold text-[#1F5D2E] hover:underline flex items-center gap-1 mt-1"
          >
            <span>{t('स्थिति जांचें', 'Track Status')}</span>
            <ArrowRight className="w-3 h-3" />
          </button>
        </div>
      </div>

      {/* 3. Sub-Navigation Tabs */}
      <div className="flex border-b border-[#D9E2D2] space-x-6 text-sm font-bold">
        <button
          onClick={() => setActiveSubTab('bookings')}
          className={`pb-3 flex items-center gap-2 border-b-2 transition-all ${
            activeSubTab === 'bookings'
              ? 'border-[#1F5D2E] text-[#1F5D2E]'
              : 'border-transparent text-[#5C6558] hover:text-[#1B1F1A]'
          }`}
        >
          <Calendar className="w-4 h-4" />
          <span>{t('मेरी बुकिंग्स (स्लॉट्स)', 'My Bookings')}</span>
          <span className="bg-[#D9E2D2] text-[#1B1F1A] text-[10px] font-black px-1.5 py-0.2 rounded-full">
            {bookings.length}
          </span>
        </button>

        <button
          onClick={() => setActiveSubTab('profile')}
          className={`pb-3 flex items-center gap-2 border-b-2 transition-all ${
            activeSubTab === 'profile'
              ? 'border-[#1F5D2E] text-[#1F5D2E]'
              : 'border-transparent text-[#5C6558] hover:text-[#1B1F1A]'
          }`}
        >
          <User className="w-4 h-4" />
          <span>{t('प्रोफ़ाइल एवं सुरक्षा', 'Profile & Security')}</span>
        </button>

        <button
          onClick={() => setActiveSubTab('guidelines')}
          className={`pb-3 flex items-center gap-2 border-b-2 transition-all ${
            activeSubTab === 'guidelines'
              ? 'border-[#1F5D2E] text-[#1F5D2E]'
              : 'border-transparent text-[#5C6558] hover:text-[#1B1F1A]'
          }`}
        >
          <ExternalLink className="w-4 h-4" />
          <span>{t('उपार्जन निर्देश व SMS कोड', 'Procurement & SMS Guide')}</span>
        </button>
      </div>

      {/* 4. Tab Content */}
      {/* SUB-TAB 1: My Bookings */}
      {activeSubTab === 'bookings' && (
        <div className="space-y-4">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
            <div>
              <h2 className="text-lg font-bold font-serif text-[#1F5D2E]">
                {t('आपकी सभी उपार्जन बुकिंग्स', 'Your Mandi Procurement Bookings')}
              </h2>
              <p className="text-xs text-[#5C6558]">
                {t('प्रत्येक स्लॉट की अद्यतन स्थिति, अनुमानित समय एवं डिजिटल पर्ची।', 'Live slot status, wait ETA and weighbridge slip details.')}
              </p>
            </div>
            <button
              onClick={() => onNavigateTab?.('book')}
              className="bg-[#1F5D2E] hover:bg-[#164522] text-white text-xs font-bold px-4 py-2 rounded-lg flex items-center gap-1.5 self-start sm:self-auto shadow-xs"
            >
              <Package className="w-4 h-4 text-[#E0A526]" />
              <span>{t('+ नया स्लॉट जोड़ें', '+ Book New Slot')}</span>
            </button>
          </div>

          {bookings.length === 0 ? (
            <div className="bg-white border border-[#D9E2D2] rounded-xl p-10 text-center space-y-3">
              <Calendar className="w-10 h-10 text-[#5C6558]/50 mx-auto" />
              <h3 className="text-base font-bold text-[#1B1F1A]">
                {t('अबतक कोई बुकिंग नहीं मिली', 'No Bookings Found Yet')}
              </h3>
              <p className="text-xs text-[#5C6558] max-w-md mx-auto">
                {t(
                  'आपने अभी तक किसी मंडी उपार्जन केंद्र पर स्लॉट बुक नहीं किया है। अपनी उपज बेचने के लिए आसान ऑनलाइन स्लॉट बुक करें।',
                  'You have not booked any mandi slots yet. Choose your nearest centre and reserve a convenient slot.'
                )}
              </p>
              <button
                onClick={() => onNavigateTab?.('book')}
                className="bg-[#1F5D2E] hover:bg-[#164522] text-white text-xs font-bold px-5 py-2.5 rounded-lg inline-flex items-center gap-1.5 shadow-sm"
              >
                <span>{t('पहला स्लॉट बुक करें', 'Book First Slot')}</span>
                <ArrowRight className="w-3.5 h-3.5" />
              </button>
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {bookings.map((b) => {
                const conf = STATUS_CONFIG[b.status] || {
                  labelHi: b.status,
                  labelEn: b.status,
                  bg: 'bg-gray-50',
                  text: 'text-gray-700',
                  border: 'border-gray-200',
                };
                const canCancel = ['BOOKED', 'ARRIVED'].includes(b.status);

                return (
                  <div
                    key={b.id || b.token_number}
                    className="bg-white border border-[#D9E2D2] rounded-xl p-5 shadow-xs hover:border-[#1F5D2E]/50 transition-all space-y-4"
                  >
                    <div className="flex items-start justify-between gap-2 border-b border-[#EEF4E6] pb-3">
                      <div>
                        <div className="text-[10px] font-black uppercase text-[#5C6558]">
                          {t('टोकन संख्या', 'Token Number')}
                        </div>
                        <div className="text-lg font-black font-mono text-[#1F5D2E] tracking-tight">
                          {b.token_number}
                        </div>
                        {b.booking_code && (
                          <div className="text-[11px] font-mono text-[#5C6558]">
                            Code: {b.booking_code}
                          </div>
                        )}
                      </div>
                      <span className={`text-[11px] font-bold px-2.5 py-1 rounded-full border ${conf.bg} ${conf.text} ${conf.border}`}>
                        {t(conf.labelHi, conf.labelEn)}
                      </span>
                    </div>

                    <div className="grid grid-cols-2 gap-3 text-xs">
                      <div>
                        <span className="text-[#5C6558] block text-[11px]">{t('उपार्जन केंद्र', 'Procurement Centre')}</span>
                        <strong className="text-[#1B1F1A] font-serif block">
                          {lang === 'hi' ? b.centre_name_hi : b.centre_name_en}
                        </strong>
                        <span className="text-[10px] text-[#5C6558] font-mono">{b.centre_code}</span>
                      </div>
                      <div>
                        <span className="text-[#5C6558] block text-[11px]">{t('स्लॉट दिनांक व समय', 'Slot Date & Time')}</span>
                        <strong className="text-[#1B1F1A] block">{b.slot_date}</strong>
                        <span className="text-[11px] text-[#5C6558]">{b.slot_time}</span>
                      </div>
                      <div>
                        <span className="text-[#5C6558] block text-[11px]">{t('फसल एवं उपज', 'Crop & Volume')}</span>
                        <strong className="text-[#1B1F1A] block">{b.crop}</strong>
                        <span className="text-[11px] text-[#1F5D2E] font-bold">{b.quantity_quintals} {t('क्विंटल', 'Qtl')}</span>
                      </div>
                      <div>
                        <span className="text-[#5C6558] block text-[11px]">{t('प्रतीक्षा समय (ETA)', 'Queue Wait')}</span>
                        <span className="font-bold text-[#1B1F1A] block font-mono">
                          {b.eta_minutes > 0 ? `~${Math.round(b.eta_minutes)} ${t('मिनट', 'min')}` : t('कतार मुक्त', 'On schedule')}
                        </span>
                      </div>
                    </div>

                    <div className="flex items-center justify-end gap-2 pt-2 border-t border-[#EEF4E6]">
                      <button
                        type="button"
                        onClick={() => onTrackToken?.(b.token_number)}
                        className="bg-[#FAF8F1] hover:bg-[#EEF4E6] text-[#1F5D2E] border border-[#1F5D2E] px-3.5 py-1.5 rounded text-xs font-bold transition-all flex items-center gap-1"
                      >
                        <Clock className="w-3.5 h-3.5" />
                        <span>{t('ट्रैक करें', 'Track Live')}</span>
                      </button>
                      {canCancel && (
                        <button
                          type="button"
                          onClick={() => handleCancelBooking(b)}
                          className="bg-red-50 hover:bg-red-100 text-red-700 border border-red-200 px-3 py-1.5 rounded text-xs font-bold transition-all flex items-center gap-1"
                        >
                          <XCircle className="w-3.5 h-3.5" />
                          <span>{t('रद्द करें', 'Cancel')}</span>
                        </button>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      )}

      {/* SUB-TAB 2: Profile & Security */}
      {activeSubTab === 'profile' && (
        <div className="bg-white border border-[#D9E2D2] rounded-xl p-6 sm:p-8 shadow-xs space-y-6">
          <div>
            <h2 className="text-xl font-bold font-serif text-[#1F5D2E]">
              {t('किसान प्रोफ़ाइल एवं संपर्क विवरण', 'Farmer Profile & Contact Details')}
            </h2>
            <p className="text-xs text-[#5C6558] mt-0.5">
              {t('उपार्जन पर्ची एवं एसएमएस अलर्ट इसी पते व मोबाइल पर प्रेषित किए जाते हैं।', 'Mandi gate pass and SMS alerts are registered to these verified details.')}
            </p>
          </div>

          <form onSubmit={handleSaveProfile} className="space-y-4">
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs sm:text-sm">
              <div>
                <label className="block font-bold text-[#1B1F1A] mb-1">
                  {t('पूरा नाम (आधार अनुसार)', 'Full Name')} *
                </label>
                <input
                  type="text"
                  value={editForm.name}
                  onChange={(e) => setEditForm({ ...editForm, name: e.target.value })}
                  className="w-full bg-[#FAF8F1] border border-[#B8C7AD] rounded p-2.5 focus:ring-2 focus:ring-[#1F5D2E] focus:outline-none"
                  required
                />
              </div>

              <div>
                <label className="block font-bold text-[#1B1F1A] mb-1">
                  {t('मोबाइल नंबर', 'Mobile Number')}
                </label>
                <div className="flex gap-2">
                  <input
                    type="text"
                    disabled
                    value={profile?.phone_masked || ''}
                    className="flex-1 bg-gray-100 border border-gray-300 rounded p-2.5 text-gray-600 font-mono"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPhoneModal(true)}
                    className="bg-[#1F5D2E] hover:bg-[#164522] text-white px-3.5 py-2 rounded text-xs font-bold whitespace-nowrap"
                  >
                    {t('नंबर बदलें', 'Change Phone')}
                  </button>
                </div>
              </div>

              <div>
                <label className="block font-bold text-[#1B1F1A] mb-1">
                  {t('राज्य', 'State')} *
                </label>
                <input
                  type="text"
                  value={editForm.state}
                  onChange={(e) => setEditForm({ ...editForm, state: e.target.value })}
                  className="w-full bg-[#FAF8F1] border border-[#B8C7AD] rounded p-2.5 focus:ring-2 focus:ring-[#1F5D2E] focus:outline-none"
                  required
                />
              </div>

              <div>
                <label className="block font-bold text-[#1B1F1A] mb-1">
                  {t('जिला', 'District')} *
                </label>
                <input
                  type="text"
                  value={editForm.district}
                  onChange={(e) => setEditForm({ ...editForm, district: e.target.value })}
                  className="w-full bg-[#FAF8F1] border border-[#B8C7AD] rounded p-2.5 focus:ring-2 focus:ring-[#1F5D2E] focus:outline-none"
                  required
                />
              </div>

              <div>
                <label className="block font-bold text-[#1B1F1A] mb-1">
                  {t('तहसील', 'Tehsil')}
                </label>
                <input
                  type="text"
                  value={editForm.tehsil}
                  onChange={(e) => setEditForm({ ...editForm, tehsil: e.target.value })}
                  placeholder={t('उदा: देपालपुर', 'e.g. Depalpur')}
                  className="w-full bg-[#FAF8F1] border border-[#B8C7AD] rounded p-2.5 focus:ring-2 focus:ring-[#1F5D2E] focus:outline-none"
                />
              </div>

              <div>
                <label className="block font-bold text-[#1B1F1A] mb-1">
                  {t('ग्राम / गांव', 'Village')}
                </label>
                <input
                  type="text"
                  value={editForm.village}
                  onChange={(e) => setEditForm({ ...editForm, village: e.target.value })}
                  placeholder={t('उदा: हातोद', 'e.g. Hatod')}
                  className="w-full bg-[#FAF8F1] border border-[#B8C7AD] rounded p-2.5 focus:ring-2 focus:ring-[#1F5D2E] focus:outline-none"
                />
              </div>

              <div>
                <label className="block font-bold text-[#1B1F1A] mb-1">
                  {t('पिन कोड', 'PIN Code')}
                </label>
                <input
                  type="text"
                  maxLength={6}
                  value={editForm.pin_code}
                  onChange={(e) => setEditForm({ ...editForm, pin_code: e.target.value.replace(/\D/g, '') })}
                  className="w-full bg-[#FAF8F1] border border-[#B8C7AD] rounded p-2.5 focus:ring-2 focus:ring-[#1F5D2E] focus:outline-none"
                />
              </div>

              <div>
                <label className="block font-bold text-[#1B1F1A] mb-1">
                  {t('पसंदीदा भाषा', 'Preferred Language')}
                </label>
                <select
                  value={editForm.language_pref}
                  onChange={(e) => setEditForm({ ...editForm, language_pref: e.target.value })}
                  className="w-full bg-[#FAF8F1] border border-[#B8C7AD] rounded p-2.5 focus:ring-2 focus:ring-[#1F5D2E] focus:outline-none"
                >
                  <option value="hi">हिंदी (Hindi)</option>
                  <option value="en">English</option>
                </select>
              </div>
            </div>

            <div className="pt-4 flex items-center justify-between border-t border-[#EEF4E6]">
              <button
                type="button"
                onClick={onLogout}
                className="text-xs font-bold text-red-700 hover:underline"
              >
                {t('लॉगआउट करें', 'Logout Account')}
              </button>

              <button
                type="submit"
                disabled={savingProfile}
                className="bg-[#1F5D2E] hover:bg-[#164522] text-white px-6 py-2.5 rounded-lg text-xs font-bold transition-all shadow-sm flex items-center gap-1.5"
              >
                {savingProfile ? (
                  <RefreshCw className="w-4 h-4 animate-spin" />
                ) : (
                  <CheckCircle2 className="w-4 h-4 text-[#E0A526]" />
                )}
                <span>{savingProfile ? t('सुरक्षित किया जा रहा है...', 'Saving...') : t('विवरण सुरक्षित करें', 'Save Profile')}</span>
              </button>
            </div>
          </form>
        </div>
      )}

      {/* SUB-TAB 3: Procurement Guidelines & Shortcodes */}
      {activeSubTab === 'guidelines' && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div className="bg-white border border-[#D9E2D2] rounded-xl p-6 shadow-xs space-y-4">
            <h3 className="text-base font-bold font-serif text-[#1F5D2E] flex items-center gap-2">
              <Package className="w-5 h-5 text-[#E0A526]" />
              <span>{t('मंडी उपार्जन प्रक्रिया', 'Mandi Procurement Steps')}</span>
            </h3>
            <ol className="text-xs sm:text-sm text-[#1B1F1A] space-y-3 list-decimal list-inside leading-relaxed">
              <li><strong>स्लॉट बुकिंग:</strong> अपनी सुविधानुसार दिनांक व 2-घंटे का स्लॉट आरक्षित करें।</li>
              <li><strong>मंडी आगमन:</strong> निर्धारित स्लॉट समय से 15 मिनट पूर्व मंडी गेट पर पहुंचें।</li>
              <li><strong>डिजिटल तौल:</strong> इलेक्ट्रॉनिक धर्मकांटा पर वाहन का वजन करवाएं।</li>
              <li><strong>गुणवत्ता परीक्षण (FAQ):</strong> मानक नमी एवं दाना गुणवत्ता जांच की पुष्टि प्राप्त करें।</li>
              <li><strong>DBT भुगतान:</strong> उपार्जन पूर्ण होने के 48 घंटे में राशि सीधे आपके आधार-संबद्ध बैंक खाते में।</li>
            </ol>
          </div>

          <div className="bg-white border border-[#D9E2D2] rounded-xl p-6 shadow-xs space-y-4">
            <h3 className="text-base font-bold font-serif text-[#1F5D2E] flex items-center gap-2">
              <Phone className="w-5 h-5 text-[#E0A526]" />
              <span>{t('SMS (56161) एवं हेल्पलाइन', 'SMS & Toll-Free Assistance')}</span>
            </h3>
            <div className="text-xs space-y-2 text-[#5C6558]">
              <p>बिना इंटरनेट साधारण फोन से SMS भेजकर टोकन स्थिति जांचें:</p>
              <div className="bg-[#FAF8F1] border border-[#B8C7AD] p-3 rounded font-mono text-xs text-[#1F5D2E]">
                STATUS &lt;TOKEN_NUMBER&gt; लिखकर <strong>56161</strong> पर भेजें
              </div>
              <div className="bg-[#FAF8F1] border border-[#B8C7AD] p-3 rounded font-mono text-xs text-[#1F5D2E]">
                CANCEL &lt;TOKEN_NUMBER&gt; लिखकर <strong>56161</strong> पर भेजें
              </div>
              <p className="pt-2 font-bold text-[#1F5D2E]">
                टोल-फ्री किसान हेल्पलाइन: 1800-180-1551 (प्रातः 6 से रात्रि 10 बजे)
              </p>
            </div>
          </div>
        </div>
      )}

      {/* Change Phone Modal */}
      {showPhoneModal && (
        <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-xl max-w-md w-full p-6 shadow-2xl space-y-4 border border-[#B8C7AD]">
            <div className="flex items-center justify-between border-b border-[#D9E2D2] pb-3">
              <h3 className="text-lg font-bold font-serif text-[#1F5D2E]">
                {t('मोबाइल नंबर परिवर्तन', 'Change Mobile Number')}
              </h3>
              <button
                onClick={() => {
                  setShowPhoneModal(false);
                  setPhoneStep('input');
                  setNewPhone('');
                  setPhoneOtp('');
                  setPhoneDevOtp('');
                }}
                className="text-gray-400 hover:text-gray-600 text-lg font-bold"
              >
                ✕
              </button>
            </div>

            {phoneStep === 'input' ? (
              <form onSubmit={handleRequestPhoneChange} className="space-y-4">
                <p className="text-xs text-[#5C6558]">
                  {t(
                    'नया 10-अंकीय मोबाइल नंबर दर्ज करें। सत्यापन हेतु उस नंबर पर OTP भेजा जाएगा।',
                    'Enter your new 10-digit mobile number. An OTP will be sent to verify ownership.'
                  )}
                </p>
                <div>
                  <label className="block text-xs font-bold text-[#1B1F1A] mb-1">
                    {t('नया मोबाइल नंबर', 'New Mobile Number')} *
                  </label>
                  <input
                    type="tel"
                    maxLength={10}
                    value={newPhone}
                    onChange={(e) => setNewPhone(e.target.value.replace(/\D/g, ''))}
                    placeholder="9876543210"
                    className="w-full bg-[#FAF8F1] border border-[#B8C7AD] rounded p-2.5 text-sm font-mono focus:ring-2 focus:ring-[#1F5D2E] focus:outline-none"
                    required
                  />
                </div>
                <button
                  type="submit"
                  disabled={phoneLoading}
                  className="w-full bg-[#1F5D2E] hover:bg-[#164522] text-white py-2.5 rounded font-bold text-xs"
                >
                  {phoneLoading ? t('OTP भेजा जा रहा है...', 'Sending OTP...') : t('OTP प्राप्त करें', 'Get OTP')}
                </button>
              </form>
            ) : (
              <form onSubmit={handleVerifyPhoneChange} className="space-y-4">
                <p className="text-xs text-[#5C6558]">
                  {t('मोबाइल नंबर', 'Mobile')} <strong>XXXXXX{newPhone.slice(-4)}</strong> {t('पर भेजा गया OTP दर्ज करें:', 'enter received OTP:')}
                </p>
                {phoneDevOtp && (
                  <div className="bg-emerald-50 border border-emerald-300 text-emerald-900 rounded p-2 text-xs flex justify-between items-center">
                    <span>Dev Mode OTP: <strong>{phoneDevOtp}</strong></span>
                    <button
                      type="button"
                      onClick={() => setPhoneOtp(phoneDevOtp)}
                      className="text-emerald-700 underline font-bold"
                    >
                      Fill
                    </button>
                  </div>
                )}
                <div>
                  <label className="block text-xs font-bold text-[#1B1F1A] mb-1">
                    {t('6-अंकीय OTP', '6-digit OTP')} *
                  </label>
                  <input
                    type="text"
                    maxLength={8}
                    value={phoneOtp}
                    onChange={(e) => setPhoneOtp(e.target.value.replace(/\D/g, ''))}
                    className="w-full bg-[#FAF8F1] border border-[#B8C7AD] rounded p-2.5 text-sm font-mono tracking-widest text-center"
                    placeholder="••••••"
                    required
                  />
                </div>
                <div className="flex gap-2">
                  <button
                    type="submit"
                    disabled={phoneLoading}
                    className="flex-1 bg-[#1F5D2E] hover:bg-[#164522] text-white py-2.5 rounded font-bold text-xs"
                  >
                    {phoneLoading ? t('सत्यापित हो रहा है...', 'Verifying...') : t('सत्यापित करें एवं बदलें', 'Verify & Update')}
                  </button>
                </div>
              </form>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
