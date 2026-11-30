import React, { useEffect, useState } from 'react';
import { apiUrl } from '../utils/api';
import {
  User, MapPin, Languages, Save, Phone, AlertCircle,
  CheckCircle2, KeyRound, ShieldCheck
} from 'lucide-react';

export default function FarmerProfile({
  lang,
  farmerUser,
  onProfileUpdated,
  onTokenUpdated,
  onNavigateLogin,
}) {
  const [profile, setProfile] = useState(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const [ok, setOk] = useState('');

  const [changingPhone, setChangingPhone] = useState(false);
  const [newPhone, setNewPhone] = useState('');
  const [phoneOtp, setPhoneOtp] = useState('');
  const [phoneStep, setPhoneStep] = useState('input');
  const [phoneLoading, setPhoneLoading] = useState(false);
  const [phoneMsg, setPhoneMsg] = useState('');

  const t = (hi, en) => (lang === 'hi' ? hi : en);
  const authHeaders = () => ({
    'Content-Type': 'application/json',
    Authorization: `Bearer ${farmerUser?.access_token || ''}`,
  });

  const load = async () => {
    setLoading(true);
    setError('');
    try {
      const res = await fetch(apiUrl('/api/v1/farmers/me'), { headers: authHeaders() });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(data.detail || 'Failed to load profile');
      setProfile(data);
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

  const save = async (e) => {
    e.preventDefault();
    setSaving(true);
    setError('');
    setOk('');
    try {
      const payload = {
        name: profile.name,
        state: profile.state,
        district: profile.district,
        tehsil: profile.tehsil,
        village: profile.village,
        pin_code: profile.pin_code,
        language_pref: profile.language_pref,
      };
      const res = await fetch(apiUrl('/api/v1/farmers/me'), {
        method: 'PATCH',
        headers: authHeaders(),
        body: JSON.stringify(payload),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(data.detail || 'Profile update failed');
      setProfile(data);
      setOk(t('????????? ??????????? ????? ?? ???', 'Profile updated successfully.'));
      onProfileUpdated?.(data);
    } catch (e) {
      setError(e.message);
    } finally {
      setSaving(false);
    }
  };

  const handleRequestPhoneChangeOtp = async (e) => {
    e.preventDefault();
    setError('');
    setPhoneMsg('');
    const cleaned = newPhone.replace(/\D/g, '').slice(0, 10);
    if (cleaned.length !== 10) {
      return setError(t('????? 10 ????? ?? ??? ?????? ???? ???? ?????', 'Enter a valid 10-digit new mobile number.'));
    }
    setPhoneLoading(true);
    try {
      const res = await fetch(apiUrl('/api/v1/farmers/me/phone/request-otp'), {
        method: 'POST',
        headers: authHeaders(),
        body: JSON.stringify({ new_phone: cleaned }),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(data.detail || 'Failed to request OTP');
      setNewPhone(cleaned);
      setPhoneStep('otp');
      setPhoneMsg(
        data.delivery_mode === 'mock_development'
          ? t(
              `नए नंबर ${data.phone_masked} के लिए OTP जनरेट किया गया है (विकास मोड: SMS सिम्युलेटर देखें)।`,
              `OTP generated for ${data.phone_masked} (Development Mock SMS mode: check SMS Simulator).`
            )
          : t(
              `नए मोबाइल नंबर ${data.phone_masked} पर SMS द्वारा OTP भेजा गया है।`,
              `OTP sent via SMS to ${data.phone_masked}.`
            )
      );
    } catch (e) {
      setError(e.message);
    } finally {
      setPhoneLoading(false);
    }
  };

  const handleVerifyPhoneChange = async (e) => {
    e.preventDefault();
    setError('');
    setPhoneMsg('');
    setPhoneLoading(true);
    try {
      const res = await fetch(apiUrl('/api/v1/farmers/me/phone/verify'), {
        method: 'POST',
        headers: authHeaders(),
        body: JSON.stringify({ new_phone: newPhone, otp: phoneOtp }),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(data.detail || 'Failed to verify new mobile number');
      setProfile(data.profile);
      if (data.token) onTokenUpdated?.(data.token);
      setChangingPhone(false);
      setPhoneStep('input');
      setNewPhone('');
      setPhoneOtp('');
      setOk(t('?????? ???? ????? ?? ???? ???????? ?? ????', 'Mobile number updated and re-verified successfully.'));
    } catch (e) {
      setError(e.message);
    } finally {
      setPhoneLoading(false);
    }
  };

  if (!farmerUser) {
    return (
      <div className="max-w-xl mx-auto px-4 py-12 text-center space-y-4">
        <div className="bg-amber-50 border border-amber-300 text-amber-900 rounded p-6 text-sm space-y-3">
          <AlertCircle className="w-8 h-8 text-amber-600 mx-auto" />
          <p className="font-bold">{t('????????? ????? ?? ??? ????? ????? ?????', 'Please log in as a farmer to view your profile.')}</p>
          {onNavigateLogin && (
            <button type="button" onClick={onNavigateLogin} className="bg-[#1F5D2E] hover:bg-[#164522] text-white font-bold px-5 py-2 rounded text-xs">
              {t('????? ????? ?? ????', 'Go to Farmer Login')}
            </button>
          )}
        </div>
      </div>
    );
  }

  if (loading) return <div className="max-w-3xl mx-auto p-8 text-sm text-[#5C6558]">{t('????????? ??? ?? ??? ??...', 'Loading profile...')}</div>;

  const inputCls = 'w-full bg-[#FAF8F1] border border-[#B8C7AD] rounded p-2.5 text-sm focus:ring-2 focus:ring-[#1F5D2E] focus:outline-none';

  return (
    <div className="max-w-3xl mx-auto px-4 sm:px-8 py-8 space-y-6">
      <div className="bg-white rounded border border-[#B8C7AD] shadow-sm p-6 space-y-4">
        <div>
          <div className="text-xs font-bold text-[#2E7D32] uppercase">{t('????? ?????????', 'Farmer Profile')}</div>
          <h1 className="text-2xl font-bold font-serif text-[#1F5D2E]">{t('???? ????????? ?? ?????', 'My Profile & Details')}</h1>
        </div>

        {error && <div className="bg-red-50 border-l-4 border-red-600 p-3 text-sm text-red-800 flex gap-2"><AlertCircle className="w-4 h-4 mt-0.5 flex-shrink-0" /><span>{error}</span></div>}
        {ok && <div className="bg-green-50 border-l-4 border-green-600 p-3 text-sm text-green-800 flex gap-2"><CheckCircle2 className="w-4 h-4 mt-0.5 flex-shrink-0" /><span>{ok}</span></div>}

        {profile && (
          <form onSubmit={save} className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div className="sm:col-span-2 bg-[#EEF4E6] p-3 rounded text-sm flex flex-wrap items-center justify-between gap-2">
              <div>
                <Phone className="inline w-4 h-4 mr-1 text-[#1F5D2E]" />
                {t('??????? ??????', 'Registered Mobile')}: <span className="font-bold font-mono">{profile.phone_masked}</span>
              </div>
              <button type="button" onClick={() => { setChangingPhone((v) => !v); setPhoneStep('input'); setPhoneMsg(''); }} className="text-xs font-bold text-[#1F5D2E] underline">
                {changingPhone ? t('???? ????', 'Cancel') : t('?????? ???? ????? (OTP ??????)', 'Change Mobile Number (OTP required)')}
              </button>
            </div>

            <div>
              <label htmlFor="prof-name" className="block text-sm font-bold mb-1"><User className="inline w-4 h-4 mr-1" /> {t('???? ???', 'Full Name')}</label>
              <input id="prof-name" className={inputCls} value={profile.name || ''} onChange={(e) => setProfile({ ...profile, name: e.target.value })} required />
            </div>
            <div>
              <label htmlFor="prof-lang" className="block text-sm font-bold mb-1"><Languages className="inline w-4 h-4 mr-1" /> {t('????', 'Language')}</label>
              <select id="prof-lang" className={inputCls} value={profile.language_pref || 'hi'} onChange={(e) => setProfile({ ...profile, language_pref: e.target.value })}>
                <option value="hi">?????? (Hindi)</option>
                <option value="en">English</option>
              </select>
            </div>
            <div>
              <label htmlFor="prof-state" className="block text-sm font-bold mb-1"><MapPin className="inline w-4 h-4 mr-1" /> {t('?????', 'State')}</label>
              <input id="prof-state" className={inputCls} value={profile.state || ''} onChange={(e) => setProfile({ ...profile, state: e.target.value })} required />
            </div>
            <div>
              <label htmlFor="prof-district" className="block text-sm font-bold mb-1">{t('????', 'District')}</label>
              <input id="prof-district" className={inputCls} value={profile.district || ''} onChange={(e) => setProfile({ ...profile, district: e.target.value })} required />
            </div>
            <div>
              <label htmlFor="prof-tehsil" className="block text-sm font-bold mb-1">{t('?????', 'Tehsil')}</label>
              <input id="prof-tehsil" className={inputCls} value={profile.tehsil || ''} onChange={(e) => setProfile({ ...profile, tehsil: e.target.value })} />
            </div>
            <div>
              <label htmlFor="prof-village" className="block text-sm font-bold mb-1">{t('????', 'Village')}</label>
              <input id="prof-village" className={inputCls} value={profile.village || ''} onChange={(e) => setProfile({ ...profile, village: e.target.value })} />
            </div>
            <div>
              <label htmlFor="prof-pin" className="block text-sm font-bold mb-1">{t('??? ???', 'PIN Code')}</label>
              <input id="prof-pin" className={inputCls} value={profile.pin_code || ''} onChange={(e) => setProfile({ ...profile, pin_code: e.target.value.replace(/\D/g, '').slice(0, 6) })} maxLength={6} />
            </div>

            <div className="sm:col-span-2 pt-2">
              <button type="submit" disabled={saving} className="bg-[#1F5D2E] hover:bg-[#164522] text-white font-bold px-5 py-2.5 rounded flex items-center gap-2 disabled:opacity-60">
                <Save className="w-4 h-4" />
                <span>{saving ? t('????? ?? ??? ??...', 'Saving...') : t('????????? ??????', 'Save Profile')}</span>
              </button>
            </div>
          </form>
        )}
      </div>

      {changingPhone && (
        <div className="bg-white rounded border border-[#E0A526] shadow-sm p-6 space-y-4">
          <h2 className="text-lg font-bold text-[#1F5D2E] flex items-center gap-2">
            <ShieldCheck className="w-5 h-5 text-[#E0A526]" />
            <span>{t('?????? ???? ???????? ???????', 'Mobile Number Re-Verification')}</span>
          </h2>
          {phoneMsg && <div className="bg-green-50 border-l-4 border-green-600 p-3 text-xs text-green-800">{phoneMsg}</div>}
          {phoneStep === 'input' ? (
            <form onSubmit={handleRequestPhoneChangeOtp} className="flex flex-col sm:flex-row gap-3">
              <input type="tel" className={inputCls} placeholder={t('??? 10-????? ?? ?????? ????', 'New 10-digit mobile number')} value={newPhone} onChange={(e) => setNewPhone(e.target.value.replace(/\D/g, '').slice(0, 10))} maxLength={10} required />
              <button type="submit" disabled={phoneLoading} className="bg-[#E0A526] hover:bg-[#C8911C] text-[#1B1F1A] font-bold px-5 py-2.5 rounded text-sm whitespace-nowrap disabled:opacity-60">
                {phoneLoading ? t('???? ?? ??? ??...', 'Sending...') : t('OTP ?????', 'Send OTP')}
              </button>
            </form>
          ) : (
            <form onSubmit={handleVerifyPhoneChange} className="flex flex-col sm:flex-row gap-3">
              <input className={inputCls + ' font-mono'} placeholder={t('OTP ???? ????', 'Enter OTP')} value={phoneOtp} onChange={(e) => setPhoneOtp(e.target.value.replace(/\D/g, '').slice(0, 8))} maxLength={8} required />
              <button type="submit" disabled={phoneLoading} className="bg-[#1F5D2E] hover:bg-[#164522] text-white font-bold px-5 py-2.5 rounded text-sm flex items-center gap-1 whitespace-nowrap disabled:opacity-60">
                <KeyRound className="w-4 h-4" />
                <span>{phoneLoading ? t('???????? ?? ??? ??...', 'Verifying...') : t('???????? ???? ?? ????? ????', 'Verify & Update')}</span>
              </button>
            </form>
          )}
        </div>
      )}
    </div>
  );
}
