import React, { useState, useEffect } from 'react';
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

export default function App() {
  const [lang, setLang] = useState('hi');
  const [fontSize, setFontSize] = useState(1.0);
  const [currentTab, setCurrentTab] = useState('home');
  const [staffUser, setStaffUser] = useState(() => {
    const saved = localStorage.getItem('kisanq_staff_user');
    return saved ? JSON.parse(saved) : null;
  });

  const [kpis, setKpis] = useState(null);
  const [preselectedCentre, setPreselectedCentre] = useState(null);
  const [trackedToken, setTrackedToken] = useState('');

  const t = translations[lang] || translations.hi;

  useEffect(() => {
    fetch('/api/v1/admin/public-stats')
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
              onActionClick={(tabId) => { setCurrentTab(tabId); window.scrollTo({ top: 0, behavior: 'smooth' }); }}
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
          />
        )}

        {currentTab === 'track' && (
          <TrackStatus
            lang={lang}
            initialToken={trackedToken}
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
