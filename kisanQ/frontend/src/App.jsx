import React, { useState, useEffect } from 'react';
import { apiUrl } from './utils/api';
import { translations } from './utils/i18n';
import UtilityBar from './components/UtilityBar';
import Header from './components/Header';
import AnnouncementTicker from './components/AnnouncementTicker';
import HeroSection from './components/HeroSection';
import DoubleCountTiles from './components/DoubleCountTiles';
import QuickActionsRow from './components/QuickActionsRow';
import SalientInfoGrid from './components/SalientInfoGrid';
import WhyKisanQ from './components/WhyKisanQ';
import HowItWorksStrip from './components/HowItWorksStrip';
import AboutSection from './components/AboutSection';
import Footer from './components/Footer';
import StickyRail from './components/StickyRail';
import MobileBottomNav from './components/MobileBottomNav';

// Pages
import FindCentres from './pages/FindCentres';
import BookSlot from './pages/BookSlot';
import TrackStatus from './pages/TrackStatus';
import SlotCalendar from './pages/SlotCalendar';
import GrievanceForm from './pages/GrievanceForm';
import StaffPWA from './pages/StaffPWA';
import AdminDashboard from './pages/AdminDashboard';
import SMSIVRSimulator from './pages/SMSIVRSimulator';
import NoticesPage from './pages/NoticesPage';
import HelpPage from './pages/HelpPage';
import FarmerAuth from './pages/FarmerAuth';
import FarmerProfile from './pages/FarmerProfile';
import MyBookings from './pages/MyBookings';
import FarmerDashboard from './pages/FarmerDashboard';

export default function App() {
  const [lang, setLang] = useState('hi');
  const [fontSize, setFontSize] = useState(1.0);
  const [currentTab, setCurrentTab] = useState('home');
  const [staffUser, setStaffUser] = useState(() => {
    const saved = localStorage.getItem('kisanq_staff_user');
    return saved ? JSON.parse(saved) : null;
  });
  const [farmerUser, setFarmerUser] = useState(() => {
    const saved = localStorage.getItem('kisanq_farmer_user');
    return saved ? JSON.parse(saved) : null;
  });

  const [kpis, setKpis] = useState(null);
  const [preselectedCentre, setPreselectedCentre] = useState(null);
  const [trackedToken, setTrackedToken] = useState('');
  const [authMode, setAuthMode] = useState('login');

  const t = translations[lang] || translations.hi;

  useEffect(() => {
    fetch(apiUrl('/api/v1/admin/public-stats'))
      .then((res) => (res.ok ? res.json() : null))
      .then((data) => {
        if (data) setKpis(data);
      })
      .catch((err) => console.log('Public stats fetch notice:', err));
  }, []);

  const handleStaffLogin = (user) => {
    setStaffUser(user);
    localStorage.setItem('kisanq_staff_user', JSON.stringify(user));
  };

  const handleStaffLogout = () => {
    setStaffUser(null);
    localStorage.removeItem('kisanq_staff_user');
  };

  const handleFarmerAuthSuccess = (user, preferredLang) => {
    const next = { ...user, role: user.role || 'farmer' };
    setFarmerUser(next);
    localStorage.setItem('kisanq_farmer_user', JSON.stringify(next));
    if (preferredLang === 'hi' || preferredLang === 'en') {
      setLang(preferredLang);
    }
    if (next.role === 'farmer') {
      setCurrentTab('farmer-dashboard');
      window.scrollTo({ top: 0, behavior: 'smooth' });
    }
  };

  const handleFarmerLogout = () => {
    fetch(apiUrl('/api/v1/auth/logout'), { method: 'POST' }).catch(() => { });
    setFarmerUser(null);
    localStorage.removeItem('kisanq_farmer_user');
    if (['farmer-dashboard', 'farmer-profile', 'my-bookings'].includes(currentTab)) {
      setCurrentTab('home');
    }
  };

  const handleSelectCentreFromDirectory = (centre) => {
    setPreselectedCentre(centre);
    setCurrentTab('book');
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  const handleBookingFinished = (tokenNumber) => {
    setTrackedToken(tokenNumber);
    setCurrentTab('track');
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  return (
    <div className="min-h-screen flex flex-col bg-[#FAF8F1] text-[#1B1F1A]">
      {/* 1. Utility bar (GeM-CPPP style) */}
      <UtilityBar
        lang={lang}
        setLang={setLang}
        fontSize={fontSize}
        setFontSize={setFontSize}
        t={t}
      />

      {/* 2. Logo header & multi-level nav */}
      <Header
        currentTab={currentTab}
        setCurrentTab={setCurrentTab}
        t={t}
        lang={lang}
        staffUser={staffUser}
        onStaffLogout={handleStaffLogout}
        farmerUser={farmerUser}
        onFarmerLogout={handleFarmerLogout}
        onFarmerLoginClick={() => { setAuthMode('login'); setCurrentTab('farmer-auth'); window.scrollTo({ top: 0, behavior: 'smooth' }); }}
        onFarmerSignupClick={() => { setAuthMode('signup'); setCurrentTab('farmer-auth'); window.scrollTo({ top: 0, behavior: 'smooth' }); }}
      />

      {/* 3. Announcement Ticker */}
      <AnnouncementTicker t={t} />

      {/* Main Content Area */}
      <main id="main-content" className="flex-1 pb-16 sm:pb-0">
        {currentTab === 'home' && (
          <>
            {/* Hero Section with Photo 1 */}
            <HeroSection
              t={t}
              lang={lang}
              onBookClick={() => { setCurrentTab('book'); window.scrollTo({ top: 0, behavior: 'smooth' }); }}
              onTrackClick={() => { setCurrentTab('track'); window.scrollTo({ top: 0, behavior: 'smooth' }); }}
            />

            {/* 4 Double-Count Metrics Tiles */}
            <DoubleCountTiles kpis={kpis} t={t} lang={lang} />

            {/* Quick Actions Row (6 icon buttons) */}
            <QuickActionsRow
              t={t}
              lang={lang}
              onActionClick={(tabId) => {
                if (tabId === 'farmer-login') { setAuthMode('login'); setCurrentTab('farmer-auth'); }
                else if (tabId === 'farmer-signup') { setAuthMode('signup'); setCurrentTab('farmer-auth'); }
                else setCurrentTab(tabId);
                window.scrollTo({ top: 0, behavior: 'smooth' });
              }}
            />

            {/* Salient Information Grid */}
            <SalientInfoGrid t={t} lang={lang} />

            {/* Why Use KisanQ Checklist */}
            <WhyKisanQ t={t} lang={lang} />

            {/* How It Works Strip (6 Steps with Large Icons) */}
            <HowItWorksStrip t={t} lang={lang} />

            {/* About Section with Photo 2 & Info Cards */}
            <AboutSection
              t={t}
              lang={lang}
              onReadMore={() => { setCurrentTab('faq'); window.scrollTo({ top: 0, behavior: 'smooth' }); }}
            />
          </>
        )}

        {currentTab === 'centres' && (
          <FindCentres
            lang={lang}
            onSelectCentre={handleSelectCentreFromDirectory}
          />
        )}

        {currentTab === 'book' && (
          <BookSlot
            lang={lang}
            preselectedCentre={preselectedCentre}
            onBookingComplete={handleBookingFinished}
            farmerUser={farmerUser}
          />
        )}

        {currentTab === 'track' && (
          <TrackStatus
            lang={lang}
            initialToken={trackedToken}
            farmerUser={farmerUser}
          />
        )}

        {currentTab === 'calendar' && (
          <SlotCalendar
            lang={lang}
            onSelectCentreDate={(c) => handleSelectCentreFromDirectory(c)}
          />
        )}

        {currentTab === 'dashboard' && (
          <AdminDashboard
            lang={lang}
            staffUser={staffUser}
            onNavigateStaff={() => setCurrentTab('staff')}
          />
        )}

        {currentTab === 'grievance' && (
          <GrievanceForm lang={lang} />
        )}

        {currentTab === 'notices' && (
          <NoticesPage lang={lang} />
        )}

        {['faq', 'sms-guide', 'ivr-guide'].includes(currentTab) && (
          <HelpPage
            lang={lang}
            defaultTab={currentTab === 'faq' ? 'faq' : currentTab === 'sms-guide' ? 'sms' : 'ivr'}
          />
        )}

        {currentTab === 'simulator' && (
          <SMSIVRSimulator lang={lang} />
        )}

        {(currentTab === 'farmer-auth' || currentTab === 'farmer-login' || currentTab === 'farmer-signup' || currentTab === 'otp-verification') && (
          <FarmerAuth
            lang={lang}
            initialMode={currentTab === 'farmer-signup' ? 'signup' : currentTab === 'otp-verification' ? 'otp' : authMode}
            onAuthSuccess={handleFarmerAuthSuccess}
          />
        )}

        {(currentTab === 'farmer-dashboard' || currentTab === 'farmer-portal') && (
          farmerUser?.role === 'farmer' ? (
            <FarmerDashboard
              lang={lang}
              farmerUser={farmerUser}
              onNavigateTab={(tab) => { setCurrentTab(tab); window.scrollTo({ top: 0, behavior: 'smooth' }); }}
              onTrackToken={(token) => { setTrackedToken(token); setCurrentTab('track'); window.scrollTo({ top: 0, behavior: 'smooth' }); }}
              onLogout={handleFarmerLogout}
              onProfileUpdated={(prof) => {
                if (prof?.language_pref === 'hi' || prof?.language_pref === 'en') {
                  setLang(prof.language_pref);
                }
                if (prof?.name && farmerUser) {
                  const updated = { ...farmerUser, username: prof.name };
                  setFarmerUser(updated);
                  localStorage.setItem('kisanq_farmer_user', JSON.stringify(updated));
                }
              }}
            />
          ) : (
            <FarmerAuth lang={lang} initialMode="login" onAuthSuccess={handleFarmerAuthSuccess} />
          )
        )}

        {currentTab === 'farmer-profile' && (
          farmerUser?.role === 'farmer' ? (
            <FarmerProfile
              lang={lang}
              farmerUser={farmerUser}
              onProfileUpdated={(prof) => {
                if (prof?.language_pref === 'hi' || prof?.language_pref === 'en') {
                  setLang(prof.language_pref);
                }
                if (prof?.name && farmerUser) {
                  const updated = { ...farmerUser, username: prof.name };
                  setFarmerUser(updated);
                  localStorage.setItem('kisanq_farmer_user', JSON.stringify(updated));
                }
              }}
              onTokenUpdated={(tok) => {
                setFarmerUser(tok);
                localStorage.setItem('kisanq_farmer_user', JSON.stringify(tok));
              }}
              onNavigateLogin={() => { setAuthMode('login'); setCurrentTab('farmer-auth'); }}
            />
          ) : (
            <FarmerAuth lang={lang} initialMode="login" onAuthSuccess={handleFarmerAuthSuccess} />
          )
        )}

        {currentTab === 'my-bookings' && (
          farmerUser?.role === 'farmer' ? (
            <MyBookings
              lang={lang}
              farmerUser={farmerUser}
              onTrack={(tokenNum) => {
                setTrackedToken(tokenNum);
                setCurrentTab('track');
                window.scrollTo({ top: 0, behavior: 'smooth' });
              }}
              onNavigateLogin={() => { setAuthMode('login'); setCurrentTab('farmer-auth'); }}
            />
          ) : (
            <FarmerAuth lang={lang} initialMode="login" onAuthSuccess={handleFarmerAuthSuccess} />
          )
        )}

        {currentTab === 'staff' && (
          <StaffPWA
            lang={lang}
            staffUser={staffUser}
            onLoginSuccess={handleStaffLogin}
            onLogout={handleStaffLogout}
          />
        )}
      </main>

      {/* Desktop Sticky Right-side Rail */}
      <StickyRail
        lang={lang}
        onActionClick={(tabId) => {
          if (tabId === 'help') setCurrentTab('faq');
          else setCurrentTab(tabId);
          window.scrollTo({ top: 0, behavior: 'smooth' });
        }}
      />

      {/* GeM-CPPP Footer */}
      <Footer
        t={t}
        lang={lang}
        onNavClick={(tabId) => { setCurrentTab(tabId); window.scrollTo({ top: 0, behavior: 'smooth' }); }}
      />

      {/* Mobile Bottom Navigation (56px) */}
      <MobileBottomNav
        currentTab={currentTab}
        setCurrentTab={setCurrentTab}
        lang={lang}
      />
    </div>
  );
}
