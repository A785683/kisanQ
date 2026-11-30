import React, { useState } from 'react';
import {
  Menu, X, ChevronDown, Calendar, Search, MapPin,
  BarChart3, FileText, HelpCircle, PhoneCall, Smartphone,
  ShieldCheck, UserCheck, AlertTriangle
} from 'lucide-react';

export default function Header({ currentTab, setCurrentTab, t, lang, staffUser, onStaffLogout, farmerUser, onFarmerLogout, onFarmerLoginClick, onFarmerSignupClick }) {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [centresDropdownOpen, setCentresDropdownOpen] = useState(false);
  const [helpDropdownOpen, setHelpDropdownOpen] = useState(false);

  const handleNav = (tab) => {
    setCurrentTab(tab);
    setMobileMenuOpen(false);
    setCentresDropdownOpen(false);
    setHelpDropdownOpen(false);
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  return (
    <header className="w-full bg-[#1F5D2E] text-white shadow-md relative z-40">
      <div className="max-w-7xl mx-auto px-4 sm:px-8 py-3 flex justify-between items-center">
        {/* Brand Logo Wordmark */}
        <div
          onClick={() => handleNav('home')}
          className="cursor-pointer flex items-center gap-3 group select-none"
        >
          {/* Stylized KisanQ Logo Monogram */}
          <div className="w-11 h-11 rounded bg-[#FAF8F1] flex items-center justify-center border-2 border-[#E0A526] shadow-sm flex-shrink-0">
            <span className="text-xl font-black text-[#1F5D2E] tracking-tighter">
              कृ<span className="text-[#E0A526]">Q</span>
            </span>
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-2xl sm:text-3xl font-bold tracking-tight font-serif text-[#FAF8F1] leading-none">
                किसान<span className="text-[#E0A526]">Q</span>
              </h1>
              <span className="hidden sm:inline-block bg-[#E0A526] text-[#1B1F1A] text-[10px] font-extrabold uppercase px-2 py-0.5 rounded tracking-wider">
                डिजिटल मंडी
              </span>
            </div>
            <p className="text-[11px] sm:text-xs text-[#EEF4E6] opacity-90 mt-0.5 line-clamp-1">
              {t.brandSubtitle}
            </p>
          </div>
        </div>

        {/* Desktop Quick Badges & Staff Link */}
        <div className="hidden lg:flex items-center gap-3 text-xs">
          <button
            onClick={() => handleNav('simulator')}
            className="flex items-center gap-1.5 bg-[#164522] border border-[#2E7D32] hover:border-[#E0A526] text-[#FAF8F1] px-3 py-1.5 rounded transition-all shadow-sm"
          >
            <Smartphone className="w-4 h-4 text-[#E0A526]" />
            <span className="font-semibold">SMS / IVR {lang === 'hi' ? 'सिम्युलेटर' : 'Simulator'}</span>
          </button>

          {farmerUser ? (
            <div className="flex items-center gap-2 bg-[#2E7D32] px-3 py-1.5 rounded border border-[#6FA83A]">
              <UserCheck className="w-4 h-4 text-[#E0A526]" />
              <button onClick={() => handleNav('farmer-dashboard')} className="font-bold hover:underline">{farmerUser.username || 'Farmer'}</button>
              <button onClick={() => handleNav('farmer-dashboard')} className="text-[#FAF8F1] underline">{lang === 'hi' ? 'डैशबोर्ड' : 'Dashboard'}</button>
              <button onClick={onFarmerLogout} className="ml-1 text-xs text-red-200 hover:text-white underline font-medium">{t.logout}</button>
            </div>
          ) : (
            <div className="flex items-center gap-2">
              <button onClick={onFarmerLoginClick} className="bg-white text-[#1F5D2E] font-bold px-3 py-1.5 rounded hover:bg-[#EEF4E6]">{lang === 'hi' ? 'किसान लॉगिन' : 'Farmer Login'}</button>
              <button onClick={onFarmerSignupClick} className="bg-[#E0A526] text-[#1B1F1A] font-bold px-3 py-1.5 rounded hover:bg-[#C8911C]">{lang === 'hi' ? 'पंजीकरण' : 'Sign Up'}</button>
            </div>
          )}
          {staffUser ? (
            <div className="flex items-center gap-2 bg-[#164522] px-3 py-1.5 rounded border border-[#2E7D32]">
              <ShieldCheck className="w-4 h-4 text-[#E0A526]" />
              <span className="font-bold">{staffUser.username}</span>
              <button onClick={onStaffLogout} className="ml-1 text-xs text-red-200 hover:text-white underline font-medium">{t.logout}</button>
            </div>
          ) : (
            <button onClick={() => handleNav('staff')} className="flex items-center gap-1.5 border border-[#E0A526] text-[#E0A526] hover:bg-[#164522] font-bold px-3 py-1.5 rounded transition-colors">
              <ShieldCheck className="w-4 h-4" />
              <span>{t.loginStaff}</span>
            </button>
          )}
        </div>

        {/* Mobile Hamburger Button */}
        <div className="flex lg:hidden items-center gap-2">
          <button
            onClick={() => handleNav('simulator')}
            className="p-1.5 rounded bg-[#164522] text-[#E0A526] text-xs font-bold border border-[#2E7D32]"
            title="Simulator"
          >
            <Smartphone className="w-4 h-4" />
          </button>
          <button
            onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
            className="p-2 rounded-md hover:bg-[#2E7D32] text-white focus:outline-none"
            aria-label="Toggle Navigation Menu"
          >
            {mobileMenuOpen ? <X className="w-6 h-6" /> : <Menu className="w-6 h-6" />}
          </button>
        </div>
      </div>

      {/* Desktop Main Navigation Bar */}
      <nav className="hidden lg:block bg-[#164522] border-t border-[#2E7D32] text-xs font-semibold">
        <div className="max-w-7xl mx-auto px-8 flex items-center justify-between">
          <div className="flex items-center">
            {/* Home */}
            <button
              onClick={() => handleNav('home')}
              className={`px-4 py-2.5 transition-colors border-b-2 ${currentTab === 'home'
                ? 'border-[#E0A526] text-[#E0A526] bg-[#1F5D2E]'
                : 'border-transparent hover:text-[#E0A526] hover:bg-[#1F5D2E]'
                }`}
            >
              {t.navHome}
            </button>

            {/* Farmer Dashboard (when authenticated) */}
            {farmerUser && (
              <button
                onClick={() => handleNav('farmer-dashboard')}
                className={`px-4 py-2.5 transition-colors border-b-2 ${currentTab === 'farmer-dashboard'
                  ? 'border-[#E0A526] text-[#E0A526] bg-[#1F5D2E]'
                  : 'border-transparent hover:text-[#E0A526] hover:bg-[#1F5D2E]'
                  }`}
              >
                {lang === 'hi' ? 'किसान डैशबोर्ड' : 'Farmer Dashboard'}
              </button>
            )}

            {/* Book Slot */}
            <button
              onClick={() => handleNav('book')}
              className={`px-4 py-2.5 transition-colors border-b-2 ${currentTab === 'book'
                ? 'border-[#E0A526] text-[#E0A526] bg-[#1F5D2E]'
                : 'border-transparent hover:text-[#E0A526] hover:bg-[#1F5D2E]'
                }`}
            >
              {t.navBook}
            </button>

            {/* Track Status */}
            <button
              onClick={() => handleNav('track')}
              className={`px-4 py-2.5 transition-colors border-b-2 ${currentTab === 'track'
                ? 'border-[#E0A526] text-[#E0A526] bg-[#1F5D2E]'
                : 'border-transparent hover:text-[#E0A526] hover:bg-[#1F5D2E]'
                }`}
            >
              {t.navTrack}
            </button>

            {/* Procurement Centres Dropdown */}
            <div className="relative">
              <button
                onClick={() => { setCentresDropdownOpen(!centresDropdownOpen); setHelpDropdownOpen(false); }}
                className={`px-4 py-2.5 flex items-center gap-1 transition-colors border-b-2 ${['centres', 'calendar'].includes(currentTab)
                  ? 'border-[#E0A526] text-[#E0A526] bg-[#1F5D2E]'
                  : 'border-transparent hover:text-[#E0A526] hover:bg-[#1F5D2E]'
                  }`}
              >
                <span>{t.navCentres}</span>
                <ChevronDown className="w-3.5 h-3.5" />
              </button>
              {centresDropdownOpen && (
                <div className="absolute top-full left-0 w-52 bg-[#FAF8F1] text-[#1B1F1A] shadow-xl rounded-b border border-[#B8C7AD] py-1 z-50">
                  <button
                    onClick={() => handleNav('centres')}
                    className="w-full text-left px-4 py-2 hover:bg-[#EEF4E6] flex items-center gap-2 text-xs font-semibold"
                  >
                    <Search className="w-3.5 h-3.5 text-[#1F5D2E]" />
                    <span>{t.navCentresSearch}</span>
                  </button>
                  <button
                    onClick={() => handleNav('calendar')}
                    className="w-full text-left px-4 py-2 hover:bg-[#EEF4E6] flex items-center gap-2 text-xs font-semibold"
                  >
                    <Calendar className="w-3.5 h-3.5 text-[#1F5D2E]" />
                    <span>{t.navSlotCalendar}</span>
                  </button>
                </div>
              )}
            </div>

            {/* Dashboard */}
            <button
              onClick={() => handleNav('dashboard')}
              className={`px-4 py-2.5 transition-colors border-b-2 ${currentTab === 'dashboard'
                ? 'border-[#E0A526] text-[#E0A526] bg-[#1F5D2E]'
                : 'border-transparent hover:text-[#E0A526] hover:bg-[#1F5D2E]'
                }`}
            >
              {t.navDashboard}
            </button>

            {/* Grievance */}
            <button
              onClick={() => handleNav('grievance')}
              className={`px-4 py-2.5 transition-colors border-b-2 ${currentTab === 'grievance'
                ? 'border-[#E0A526] text-[#E0A526] bg-[#1F5D2E]'
                : 'border-transparent hover:text-[#E0A526] hover:bg-[#1F5D2E]'
                }`}
            >
              {t.navGrievance}
            </button>

            {/* Help Dropdown */}
            <div className="relative">
              <button
                onClick={() => { setHelpDropdownOpen(!helpDropdownOpen); setCentresDropdownOpen(false); }}
                className="px-4 py-2.5 flex items-center gap-1 hover:text-[#E0A526] hover:bg-[#1F5D2E] transition-colors border-b-2 border-transparent"
              >
                <span>{t.navHelp}</span>
                <ChevronDown className="w-3.5 h-3.5" />
              </button>
              {helpDropdownOpen && (
                <div className="absolute top-full left-0 w-48 bg-[#FAF8F1] text-[#1B1F1A] shadow-xl rounded-b border border-[#B8C7AD] py-1 z-50">
                  <button
                    onClick={() => handleNav('sms-guide')}
                    className="w-full text-left px-4 py-2 hover:bg-[#EEF4E6] text-xs font-semibold flex items-center gap-2"
                  >
                    <Smartphone className="w-3.5 h-3.5 text-[#1F5D2E]" />
                    <span>{t.navSmsGuide}</span>
                  </button>
                  <button
                    onClick={() => handleNav('ivr-guide')}
                    className="w-full text-left px-4 py-2 hover:bg-[#EEF4E6] text-xs font-semibold flex items-center gap-2"
                  >
                    <PhoneCall className="w-3.5 h-3.5 text-[#1F5D2E]" />
                    <span>{t.navIvrGuide}</span>
                  </button>
                  <button
                    onClick={() => handleNav('faq')}
                    className="w-full text-left px-4 py-2 hover:bg-[#EEF4E6] text-xs font-semibold flex items-center gap-2"
                  >
                    <HelpCircle className="w-3.5 h-3.5 text-[#1F5D2E]" />
                    <span>{t.navFaq}</span>
                  </button>
                </div>
              )}
            </div>
          </div>

          {/* Right: Staff Dashboard Direct Link */}
          <div className="flex items-center">
            <button
              onClick={() => handleNav('staff')}
              className={`px-3 py-1.5 rounded text-xs font-bold transition-all ${currentTab === 'staff'
                ? 'bg-[#E0A526] text-[#1B1F1A]'
                : 'text-[#FAF8F1] hover:text-[#E0A526]'
                }`}
            >
              {lang === 'hi' ? 'स्टाफ कतार प्रबंधन' : 'Staff Queue Board'}
            </button>
          </div>
        </div>
      </nav>

      {/* Mobile Slide-in Accordion Drawer */}
      {mobileMenuOpen && (
        <div className="lg:hidden fixed inset-0 top-[88px] bg-black/60 z-50 flex justify-end">
          <div className="w-4/5 max-w-sm bg-[#FAF8F1] text-[#1B1F1A] h-full shadow-2xl p-4 overflow-y-auto flex flex-col justify-between">
            <div className="space-y-1">
              <div className="pb-3 mb-2 border-b border-[#D9E2D2] flex justify-between items-center">
                <span className="font-serif font-bold text-lg text-[#1F5D2E]">
                  किसान<span className="text-[#E0A526]">Q</span> मेनू
                </span>
                <button
                  onClick={() => setMobileMenuOpen(false)}
                  className="p-1 rounded bg-[#EEF4E6] text-[#1B1F1A]"
                >
                  <X className="w-5 h-5" />
                </button>
              </div>

              <button
                onClick={() => handleNav('home')}
                className="w-full text-left px-3 py-2.5 rounded font-semibold text-sm hover:bg-[#EEF4E6] text-[#1F5D2E]"
              >
                {t.navHome}
              </button>
              <button
                onClick={() => handleNav('book')}
                className="w-full text-left px-3 py-2.5 rounded font-bold text-sm bg-[#1F5D2E] text-white flex items-center justify-between"
              >
                <span>{t.navBook}</span>
                <span className="bg-[#E0A526] text-[#1B1F1A] text-[10px] px-1.5 py-0.5 rounded font-bold">Fast</span>
              </button>
              <button
                onClick={() => handleNav('track')}
                className="w-full text-left px-3 py-2.5 rounded font-semibold text-sm hover:bg-[#EEF4E6]"
              >
                {t.navTrack}
              </button>
              <button
                onClick={() => handleNav('centres')}
                className="w-full text-left px-3 py-2.5 rounded font-semibold text-sm hover:bg-[#EEF4E6]"
              >
                {t.navCentresSearch}
              </button>
              <button
                onClick={() => handleNav('calendar')}
                className="w-full text-left px-3 py-2.5 rounded font-semibold text-sm hover:bg-[#EEF4E6]"
              >
                {t.navSlotCalendar}
              </button>
              <button
                onClick={() => handleNav('dashboard')}
                className="w-full text-left px-3 py-2.5 rounded font-semibold text-sm hover:bg-[#EEF4E6]"
              >
                {t.navDashboard}
              </button>
              <button
                onClick={() => handleNav('grievance')}
                className="w-full text-left px-3 py-2.5 rounded font-semibold text-sm hover:bg-[#EEF4E6]"
              >
                {t.navGrievance}
              </button>
              <button
                onClick={() => handleNav('simulator')}
                className="w-full text-left px-3 py-2.5 rounded font-semibold text-sm bg-[#EEF4E6] text-[#1F5D2E] flex items-center gap-2"
              >
                <Smartphone className="w-4 h-4 text-[#E0A526]" />
                <span>{t.navSimulator}</span>
              </button>
              {farmerUser ? (
                <>
                  <button onClick={() => handleNav('farmer-profile')} className="w-full text-left px-3 py-2.5 rounded font-semibold text-sm hover:bg-[#EEF4E6]">{lang === 'hi' ? 'मेरी प्रोफ़ाइल' : 'My Profile'}</button>
                  <button onClick={() => handleNav('my-bookings')} className="w-full text-left px-3 py-2.5 rounded font-semibold text-sm hover:bg-[#EEF4E6]">{lang === 'hi' ? 'मेरी बुकिंग' : 'My Bookings'}</button>
                  <button onClick={() => { onFarmerLogout?.(); setMobileMenuOpen(false); }} className="w-full text-left px-3 py-2.5 rounded font-semibold text-sm hover:bg-red-50 text-red-700">{t.logout} (Farmer)</button>
                </>
              ) : (
                <>
                  <button onClick={() => { onFarmerLoginClick?.(); setMobileMenuOpen(false); }} className="w-full text-left px-3 py-2.5 rounded font-bold text-sm bg-[#1F5D2E] text-white">{lang === 'hi' ? 'किसान लॉगिन' : 'Farmer Login'}</button>
                  <button onClick={() => { onFarmerSignupClick?.(); setMobileMenuOpen(false); }} className="w-full text-left px-3 py-2.5 rounded font-bold text-sm bg-[#E0A526] text-[#1B1F1A]">{lang === 'hi' ? 'किसान पंजीकरण' : 'Farmer Sign Up'}</button>
                </>
              )}
              <button
                onClick={() => handleNav('staff')}
                className="w-full text-left px-3 py-2.5 rounded font-bold text-sm border border-[#1F5D2E] text-[#1F5D2E] flex items-center gap-2"
              >
                <ShieldCheck className="w-4 h-4" />
                <span>{t.loginStaff}</span>
              </button>
            </div>

            <div className="pt-4 border-t border-[#D9E2D2] text-xs text-[#5C6558] space-y-2">
              <p className="font-bold text-[#1F5D2E]">{t.helpline}</p>
              <p>{lang === 'hi' ? 'स्मार्ट मंडी डिजिटल उपार्जन पहल' : 'Smart Mandi Digital Procurement Platform'}</p>
            </div>
          </div>
        </div>
      )}
    </header>
  );
}
