import React, { useState, useEffect } from 'react';
import { apiUrl } from '../utils/api';
import {
  Phone, User, MapPin, Languages, ShieldCheck, KeyRound,
  AlertCircle, CheckCircle2, LogIn, UserPlus, RefreshCw
} from 'lucide-react';

const INDIAN_STATES = [
  'Madhya Pradesh', 'Uttar Pradesh', 'Rajasthan', 'Maharashtra', 'Bihar',
  'Punjab', 'Haryana', 'Gujarat', 'Karnataka', 'Telangana',
  'Andhra Pradesh', 'Tamil Nadu', 'West Bengal', 'Odisha', 'Chhattisgarh', 'Jharkhand'
];

export default function FarmerAuth({ lang, onAuthSuccess, initialMode = 'login' }) {
  const [mode, setMode] = useState(initialMode); // 'login' | 'signup' | 'otp'
  const [otpPurpose, setOtpPurpose] = useState('login'); // 'login' | 'signup'
  const [stepPhone, setStepPhone] = useState('');
  const [otp, setOtp] = useState('');
  const [devOtp, setDevOtp] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [info, setInfo] = useState('');
  const [cooldown, setCooldown] = useState(0);
  const [form, setForm] = useState({
    name: '',
    phone: '',
    state: 'Madhya Pradesh',
    district: 'Indore',
    tehsil: '',
    village: '',
    pin_code: '',
    language_pref: lang || 'hi',
  });

  useEffect(() => {
    setMode(initialMode);
    setError('');
    setInfo('');
  }, [initialMode]);

  useEffect(() => {
    if (cooldown <= 0) return;
    const timer = setInterval(() => setCooldown((c) => Math.max(0, c - 1)), 1000);
    return () => clearInterval(timer);
  }, [cooldown]);

  const t = (hi, en) => (lang === 'hi' ? hi : en);
  const cleanPhone = (v) => (v || '').replace(/\D/g, '').slice(0, 10);

  const handleOtpResponse = (data, phone, purpose) => {
    setStepPhone(phone);
    setOtpPurpose(purpose);
    setMode('otp');
    setCooldown(60);
    if (data.debug_otp) {
      setDevOtp(data.debug_otp);
    } else {
      setDevOtp('');
    }
    if (data.delivery_mode === 'mock_development') {
      setInfo(
        t(
          `मोबाइल नंबर ${data.phone_masked} के लिए 6-अंकीय OTP जनरेट किया गया। (विकास सिम्युलेटर मोड: आप ऊपर "SMS / IVR सिम्युलेटर" में भी आने वाले SMS देख सकते हैं)`,
          `6-digit OTP generated for ${data.phone_masked}. (Development Simulator Mode: view incoming SMS in "SMS / IVR Simulator" tab)`
        )
      );
    } else {
      setInfo(
        t(
          `OTP आपके मोबाइल नंबर ${data.phone_masked} पर SMS द्वारा भेजा गया है।`,
          `OTP has been sent via SMS to ${data.phone_masked}.`
        )
      );
    }
  };

  const requestLoginOtp = async (phone, isResend = false) => {
    setLoading(true);
    setError('');
    setInfo('');
    try {
      const res = await fetch(apiUrl('/api/v1/auth/request-otp'), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ phone, purpose: isResend ? undefined : 'login' }),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(data.detail || 'OTP request failed');
      handleOtpResponse(data, phone, isResend ? otpPurpose : 'login');
    } catch (e) {
      setError(e.message || t('OTP भेजने में त्रुटि हुई।', 'Failed to request OTP.'));
    } finally {
      setLoading(false);
    }
  };

  const handleSignup = async (e) => {
    e.preventDefault();
    setError('');
    setInfo('');
    const phone = cleanPhone(form.phone);
    if (form.name.trim().length < 2) {
      return setError(t('कृपया कम से कम 2 अक्षरों का पूरा नाम दर्ज करें।', 'Full name must be at least 2 characters.'));
    }
    if (phone.length !== 10) {
      return setError(t('कृपया 10 अंकों का वैध मोबाइल नंबर दर्ज करें।', 'Enter a valid 10-digit mobile number.'));
    }
    if (!form.state.trim() || !form.district.trim() || !form.tehsil.trim() || !form.village.trim()) {
      return setError(t('राज्य, जिला, तहसील और ग्राम सभी आवश्यक हैं।', 'State, district, tehsil and village are required.'));
    }
    if (!/^\d{6}$/.test(form.pin_code)) {
      return setError(t('कृपया 6 अंकों का वैध पिन कोड दर्ज करें।', 'Enter a valid 6-digit PIN code.'));
    }

    setLoading(true);
    try {
      const res = await fetch(apiUrl('/api/v1/auth/farmer/register'), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name: form.name.trim(),
          phone,
          state: form.state.trim(),
          district: form.district.trim(),
          tehsil: form.tehsil.trim(),
          village: form.village.trim(),
          pin_code: form.pin_code,
          language_pref: form.language_pref || lang || 'hi',
        }),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(data.detail || 'Registration failed');
      handleOtpResponse(data, phone, 'signup');
    } catch (e) {
      setError(e.message || t('पंजीकरण विफल रहा।', 'Registration failed.'));
    } finally {
      setLoading(false);
    }
  };

  const handleLogin = async (e) => {
    e.preventDefault();
    setError('');
    setInfo('');
    const phone = cleanPhone(form.phone);
    if (phone.length !== 10) {
      return setError(t('कृपया 10 अंकों का वैध मोबाइल नंबर दर्ज करें।', 'Enter a valid 10-digit mobile number.'));
    }
    await requestLoginOtp(phone, false);
  };

  const handleVerify = async (e) => {
    e.preventDefault();
    setError('');
    setInfo('');
    const otpClean = (otp || '').replace(/\D/g, '');
    if (otpClean.length < 4) {
      return setError(t('कृपया वैध OTP दर्ज करें।', 'Enter a valid OTP.'));
    }
    setLoading(true);
    try {
      const payload = {
        phone: stepPhone,
        otp: otpClean,
      };
      if (otpPurpose === 'signup') {
        payload.name = form.name.trim();
        payload.state = form.state;
        payload.district = form.district;
        payload.tehsil = form.tehsil.trim();
        payload.village = form.village.trim();
        payload.pin_code = form.pin_code;
        payload.language_pref = form.language_pref || lang || 'hi';
      }
      const res = await fetch(apiUrl('/api/v1/auth/verify-otp'), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(data.detail || 'OTP verification failed');
      setInfo(t('सत्यापन सफल रहा!', 'Verification successful!'));
      onAuthSuccess?.(data, otpPurpose === 'signup' ? form.language_pref : undefined);
    } catch (e) {
      setError(e.message || t('OTP सत्यापन विफल रहा।', 'OTP verification failed.'));
    } finally {
      setLoading(false);
    }
  };

  const inputCls =
    'w-full bg-[#FAF8F1] border border-[#B8C7AD] rounded p-2.5 text-sm focus:ring-2 focus:ring-[#1F5D2E] focus:outline-none';

  return (
    <div className="max-w-3xl mx-auto px-4 sm:px-8 py-8">
      <div className="bg-white rounded-lg border border-[#B8C7AD] shadow-md overflow-hidden">
        <div className="bg-gradient-to-r from-[#1F5D2E] to-[#164522] text-white p-6">
          <div className="text-xs font-bold text-[#E0A526] uppercase tracking-wider">
            {t('किसान प्रमाणीकरण', 'Farmer Authentication')}
          </div>
          <h1 className="text-2xl font-bold font-serif mt-1">
            {mode === 'signup'
              ? t('किसान पंजीकरण (Sign Up)', 'Farmer Sign Up')
              : mode === 'otp'
                ? t('OTP सत्यापन', 'OTP Verification')
                : t('किसान लॉगिन', 'Farmer Login')}
          </h1>
          <p className="text-xs text-[#EEF4E6]/85 mt-1">
            {t(
              'सुरक्षित SMS OTP आधारित किसान खाता एवं स्लॉट बुकिंग प्रबंधन।',
              'Secure SMS OTP-based farmer account and slot booking access.'
            )}
          </p>
        </div>

        <div className="p-5 sm:p-6 space-y-5">
          {error && (
            <div className="bg-red-50 border-l-4 border-red-600 p-3 text-sm text-red-800 flex items-start gap-2 rounded-r">
              <AlertCircle className="w-4 h-4 mt-0.5 flex-shrink-0" />
              <span>{error}</span>
            </div>
          )}
          {info && (
            <div className="bg-green-50 border-l-4 border-green-600 p-3 text-sm text-green-800 flex items-start gap-2 rounded-r">
              <CheckCircle2 className="w-4 h-4 mt-0.5 flex-shrink-0" />
              <span>{info}</span>
            </div>
          )}

          {mode !== 'otp' && (
            <div className="flex gap-2 text-sm font-bold">
              <button
                type="button"
                onClick={() => {
                  setMode('login');
                  setError('');
                  setInfo('');
                }}
                className={`px-4 py-2 rounded border transition-colors ${mode === 'login'
                    ? 'bg-[#1F5D2E] text-white border-[#1F5D2E]'
                    : 'bg-white text-[#1F5D2E] border-[#B8C7AD] hover:bg-[#EEF4E6]'
                  }`}
              >
                <LogIn className="inline w-4 h-4 mr-1" />
                {t('लॉगिन', 'Login')}
              </button>
              <button
                type="button"
                onClick={() => {
                  setMode('signup');
                  setError('');
                  setInfo('');
                }}
                className={`px-4 py-2 rounded border transition-colors ${mode === 'signup'
                    ? 'bg-[#1F5D2E] text-white border-[#1F5D2E]'
                    : 'bg-white text-[#1F5D2E] border-[#B8C7AD] hover:bg-[#EEF4E6]'
                  }`}
              >
                <UserPlus className="inline w-4 h-4 mr-1" />
                {t('नया पंजीकरण', 'Sign Up')}
              </button>
            </div>
          )}

          {mode === 'login' && (
            <form onSubmit={handleLogin} className="space-y-4">
              <div>
                <label htmlFor="login-phone" className="block text-sm font-bold text-[#1B1F1A] mb-1">
                  <Phone className="inline w-4 h-4 mr-1 text-[#1F5D2E]" />
                  {t('पंजीकृत मोबाइल नंबर', 'Registered Mobile Number')}
                </label>
                <input
                  id="login-phone"
                  type="tel"
                  className={inputCls}
                  value={form.phone}
                  onChange={(e) => setForm({ ...form, phone: cleanPhone(e.target.value) })}
                  placeholder="9876543210"
                  maxLength={10}
                  required
                />
              </div>
              <button
                type="submit"
                disabled={loading}
                className="w-full bg-[#E0A526] hover:bg-[#C8911C] text-[#1B1F1A] font-bold py-3 rounded flex items-center justify-center gap-2 transition-colors shadow-sm"
              >
                {loading ? (
                  <span className="w-4 h-4 border-2 border-[#1B1F1A] border-t-transparent rounded-full animate-spin" />
                ) : (
                  <>
                    <KeyRound className="w-4 h-4" />
                    <span>{t('OTP भेजें', 'Send OTP')}</span>
                  </>
                )}
              </button>
            </form>
          )}

          {mode === 'signup' && (
            <form onSubmit={handleSignup} className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div className="sm:col-span-2">
                <label htmlFor="signup-name" className="block text-sm font-bold mb-1">
                  <User className="inline w-4 h-4 mr-1 text-[#1F5D2E]" />
                  {t('किसान का पूरा नाम', 'Full Name')} *
                </label>
                <input
                  id="signup-name"
                  className={inputCls}
                  value={form.name}
                  onChange={(e) => setForm({ ...form, name: e.target.value })}
                  placeholder={t('उदा: रामरतन पाटीदार', 'e.g. Ramlal Patel')}
                  required
                />
              </div>
              <div>
                <label htmlFor="signup-phone" className="block text-sm font-bold mb-1">
                  <Phone className="inline w-4 h-4 mr-1 text-[#1F5D2E]" />
                  {t('मोबाइल नंबर', 'Mobile Number')} *
                </label>
                <input
                  id="signup-phone"
                  type="tel"
                  className={inputCls}
                  value={form.phone}
                  onChange={(e) => setForm({ ...form, phone: cleanPhone(e.target.value) })}
                  placeholder="9876543210"
                  maxLength={10}
                  required
                />
              </div>
              <div>
                <label htmlFor="signup-lang" className="block text-sm font-bold mb-1">
                  <Languages className="inline w-4 h-4 mr-1 text-[#1F5D2E]" />
                  {t('पसंदीदा भाषा', 'Preferred Language')} *
                </label>
                <select
                  id="signup-lang"
                  className={inputCls}
                  value={form.language_pref}
                  onChange={(e) => setForm({ ...form, language_pref: e.target.value })}
                >
                  <option value="hi">हिन्दी (Hindi)</option>
                  <option value="en">English</option>
                </select>
              </div>
              <div>
                <label htmlFor="signup-state" className="block text-sm font-bold mb-1">
                  <MapPin className="inline w-4 h-4 mr-1 text-[#1F5D2E]" />
                  {t('राज्य', 'State')} *
                </label>
                <select
                  id="signup-state"
                  className={inputCls}
                  value={form.state}
                  onChange={(e) => setForm({ ...form, state: e.target.value })}
                >
                  {INDIAN_STATES.map((s) => (
                    <option key={s} value={s}>
                      {s}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label htmlFor="signup-district" className="block text-sm font-bold mb-1">
                  {t('जिला', 'District')} *
                </label>
                <input
                  id="signup-district"
                  className={inputCls}
                  value={form.district}
                  onChange={(e) => setForm({ ...form, district: e.target.value })}
                  required
                />
              </div>
              <div>
                <label htmlFor="signup-tehsil" className="block text-sm font-bold mb-1">
                  {t('तहसील', 'Tehsil')} *
                </label>
                <input
                  id="signup-tehsil"
                  className={inputCls}
                  value={form.tehsil}
                  onChange={(e) => setForm({ ...form, tehsil: e.target.value })}
                  placeholder={t('उदा: देपालपुर', 'e.g. Depalpur')}
                  required
                />
              </div>
              <div>
                <label htmlFor="signup-village" className="block text-sm font-bold mb-1">
                  {t('ग्राम / गांव', 'Village')} *
                </label>
                <input
                  id="signup-village"
                  className={inputCls}
                  value={form.village}
                  onChange={(e) => setForm({ ...form, village: e.target.value })}
                  placeholder={t('उदा: हातोद', 'e.g. Hatod')}
                  required
                />
              </div>
              <div>
                <label htmlFor="signup-pin" className="block text-sm font-bold mb-1">
                  {t('पिन कोड', 'PIN Code')} *
                </label>
                <input
                  id="signup-pin"
                  className={inputCls}
                  value={form.pin_code}
                  onChange={(e) =>
                    setForm({ ...form, pin_code: e.target.value.replace(/\D/g, '').slice(0, 6) })
                  }
                  placeholder="452001"
                  maxLength={6}
                  required
                />
              </div>
              <div className="sm:col-span-2 pt-1">
                <button
                  type="submit"
                  disabled={loading}
                  className="w-full bg-[#E0A526] hover:bg-[#C8911C] text-[#1B1F1A] font-bold py-3 rounded flex items-center justify-center gap-2 transition-colors shadow-sm"
                >
                  {loading ? (
                    <span className="w-4 h-4 border-2 border-[#1B1F1A] border-t-transparent rounded-full animate-spin" />
                  ) : (
                    <>
                      <ShieldCheck className="w-4 h-4" />
                      <span>{t('पंजीकरण करें और OTP प्राप्त करें', 'Register & Get OTP')}</span>
                    </>
                  )}
                </button>
              </div>
            </form>
          )}

          {mode === 'otp' && (
            <form onSubmit={handleVerify} className="space-y-4 max-w-md">
              <div className="text-sm text-[#5C6558]">
                {t('OTP भेजा गया:', 'OTP sent to:')}{' '}
                <span className="font-bold font-mono text-[#1F5D2E]">XXXXXX{stepPhone.slice(-4)}</span>
              </div>

              {devOtp && (
                <div className="bg-emerald-50 border border-emerald-300 text-emerald-900 rounded p-3 text-xs flex items-center justify-between shadow-xs">
                  <div>
                    <span className="font-semibold">{t('विकास मोड OTP: ', 'Dev Mode OTP: ')}</span>
                    <span className="font-mono font-bold text-sm tracking-wider bg-white px-2 py-0.5 rounded border border-emerald-200">{devOtp}</span>
                  </div>
                  <button
                    type="button"
                    onClick={() => setOtp(devOtp)}
                    className="bg-[#1F5D2E] hover:bg-[#164522] text-white text-[11px] font-bold px-2.5 py-1 rounded transition-colors"
                  >
                    {t('OTP भरें', 'Fill OTP')}
                  </button>
                </div>
              )}
              <div>
                <label htmlFor="otp-input" className="block text-sm font-bold mb-1">
                  <KeyRound className="inline w-4 h-4 mr-1 text-[#1F5D2E]" />
                  {t('6-अंकीय OTP दर्ज करें', 'Enter 6-digit OTP')}
                </label>
                <input
                  id="otp-input"
                  className={inputCls + ' font-mono tracking-[0.3em] text-lg'}
                  value={otp}
                  onChange={(e) => setOtp(e.target.value.replace(/\D/g, '').slice(0, 8))}
                  maxLength={8}
                  placeholder="••••••"
                  required
                />
              </div>
              <div className="flex gap-2">
                <button
                  type="submit"
                  disabled={loading}
                  className="flex-1 bg-[#1F5D2E] hover:bg-[#164522] text-white font-bold py-3 rounded transition-colors"
                >
                  {loading ? t('सत्यापित हो रहा है...', 'Verifying...') : t('OTP सत्यापित करें', 'Verify OTP')}
                </button>
                <button
                  type="button"
                  disabled={loading || cooldown > 0}
                  onClick={() => requestLoginOtp(stepPhone, true)}
                  className="px-4 py-3 border border-[#B8C7AD] rounded font-bold text-[#1F5D2E] disabled:opacity-50 flex items-center gap-1"
                >
                  <RefreshCw className="w-3.5 h-3.5" />
                  <span>{cooldown > 0 ? `${cooldown}s` : t('पुनः भेजें', 'Resend')}</span>
                </button>
              </div>
              <button
                type="button"
                onClick={() => {
                  setMode('login');
                  setOtp('');
                  setError('');
                  setInfo('');
                }}
                className="text-xs text-[#5C6558] underline"
              >
                {t('मोबाइल नंबर बदलें', 'Change mobile number')}
              </button>
            </form>
          )}
        </div>
      </div>
    </div>
  );
}
