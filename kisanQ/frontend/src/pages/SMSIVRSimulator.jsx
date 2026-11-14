import React, { useState, useEffect, useRef } from 'react';
import { 
  Smartphone, Phone, PhoneOff, Send, Volume2, 
  RefreshCw, MessageSquare, CornerDownLeft, Sparkles
} from 'lucide-react';

export default function SMSIVRSimulator({ lang }) {
  const [activeMode, setActiveMode] = useState('sms'); // 'sms' or 'ivr'
  const [phoneInput, setPhoneInput] = useState('9876543210');
  const [smsText, setSmsText] = useState('STATUS KQ-IND-26-1000');
  const [messages, setMessages] = useState([]);
  const [loading, setLoading] = useState(false);

  // IVR call state
  const [isInCall, setIsInCall] = useState(false);
  const [ivrPrompt, setIvrPrompt] = useState('');
  const [speaking, setSpeaking] = useState(false);

  const chatEndRef = useRef(null);

  // Poll messages every 3 seconds
  useEffect(() => {
    fetchMessages();
    const interval = setInterval(fetchMessages, 3000);
    return () => clearInterval(interval);
  }, [phoneInput]);

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const fetchMessages = async () => {
    try {
      const res = await fetch(`/api/v1/simulator/messages?phone=${phoneInput}`);
      if (res.ok) {
        const data = await res.json();
        setMessages(data);
      }
    } catch (e) {
      console.error(e);
    }
  };

  const handleSendSMS = async (textToSend) => {
    const text = textToSend || smsText;
    if (!text.trim()) return;

    setLoading(true);
    try {
      const res = await fetch('/api/v1/simulator/sms', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          from_phone: phoneInput,
          message: text.trim()
        })
      });
      if (res.ok) {
        setSmsText('');
        await fetchMessages();
      }
    } catch (e) {
      alert('SMS send failed: ' + e.message);
    } finally {
      setLoading(false);
    }
  };

  // Web Speech API for Hindi Voice IVR
  const speakHindi = (text) => {
    if ('speechSynthesis' in window) {
      window.speechSynthesis.cancel();
      const utterance = new SpeechSynthesisUtterance(text);
      utterance.lang = 'hi-IN';
      utterance.rate = 0.95;
      utterance.onstart = () => setSpeaking(true);
      utterance.onend = () => setSpeaking(false);
      utterance.onerror = () => setSpeaking(false);
      window.speechSynthesis.speak(utterance);
    }
  };

  const startIVRCall = async () => {
    setIsInCall(true);
    setActiveMode('ivr');
    const welcome = "किसानQ वॉयस सेवा में आपका स्वागत है। नया स्लॉट बुक करने के लिए 1 दबाएं। टोकन की स्थिति के लिए 2 दबाएं। किसान हेल्पलाइन के लिए 3 दबाएं।";
    setIvrPrompt(welcome);
    speakHindi(welcome);
  };

  const endIVRCall = () => {
    setIsInCall(false);
    setIvrPrompt('');
    if ('speechSynthesis' in window) {
      window.speechSynthesis.cancel();
    }
    setSpeaking(false);
  };

  const handleKeypadPress = async (key) => {
    if (!isInCall) {
      if (activeMode === 'sms') {
        setSmsText((prev) => prev + key);
      }
      return;
    }

    try {
      const res = await fetch('/api/v1/simulator/ivr', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          from_phone: phoneInput,
          key_pressed: key
        })
      });
      if (res.ok) {
        const data = await res.json();
        setIvrPrompt(data.voice_prompt_hindi);
        speakHindi(data.voice_prompt_hindi);
      }
    } catch (e) {
      console.error(e);
    }
  };

  const quickCommands = [
    { label: "Book Wheat (40Q)", cmd: "BOOK WHEAT 40 KQ-MP-IND-01" },
    { label: "Check Slots", cmd: "SLOTS KQ-MP-IND-01" },
    { label: "Track Token 1000", cmd: "STATUS KQ-IND-26-1000" },
    { label: "Cancel Token", cmd: "CANCEL KQ-IND-26-1000" }
  ];

  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-8 py-8">
      {/* Title */}
      <div className="mb-6 border-b border-[#D9E2D2] pb-4">
        <div className="flex items-center gap-2 text-xs font-bold uppercase text-[#2E7D32]">
          <Smartphone className="w-4 h-4 text-[#E0A526]" />
          <span>{lang === 'hi' ? 'बिना इंटरनेट पहुंच सिमुलेशन' : 'Zero-Internet Access Simulator'}</span>
        </div>
        <h1 className="text-2xl sm:text-3xl font-bold font-serif text-[#1F5D2E] mt-1">
          {lang === 'hi' ? 'फीचर-फोन (SMS एवं IVR) सिम्युलेटर' : 'Basic Feature Phone Simulator'}
        </h1>
        <p className="text-xs sm:text-sm text-[#5C6558] mt-1">
          {lang === 'hi' 
            ? 'बिना स्मार्टफ़ोन वाले किसानों के लिए 2-तरफा एसएमएस कमांड एवं हिंदी वॉयस IVR मेनू की संपूर्ण कार्यप्रणाली।'
            : 'Interactive simulation of 2-way SMS commands and Hindi voice IVR telephony for low-end feature phones.'
          }
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
        {/* Left Col: Nokia / BharatPhone Feature Phone Mockup (CSS-drawn) */}
        <div className="lg:col-span-6 flex justify-center">
          <div className="w-[310px] bg-[#222831] rounded-[36px] p-4 shadow-2xl border-4 border-[#393E46] text-[#FAF8F1] select-none flex flex-col items-center">
            {/* Phone Earpiece Speaker & Brand */}
            <div className="w-14 h-1.5 bg-[#393E46] rounded-full mb-2"></div>
            <div className="text-[10px] font-bold tracking-widest uppercase text-gray-400 mb-3">
              BHARAT-PHONE Q26
            </div>

            {/* Retro LCD Screen */}
            <div className="w-full h-72 bg-[#DDE5B6] text-[#1B1F1A] rounded-lg p-2.5 shadow-inner border-2 border-[#B8C7AD] font-mono flex flex-col justify-between overflow-hidden">
              {/* Status Bar */}
              <div className="flex justify-between items-center text-[10px] font-bold border-b border-[#B8C7AD]/60 pb-1 mb-1 text-[#283618]">
                <span>📶 AIRTEL 2G</span>
                <span>{activeMode === 'ivr' ? '📞 CALL IN PROGRESS' : '💬 SMS INBOX'}</span>
                <span>🔋 92%</span>
              </div>

              {/* Screen Content */}
              {activeMode === 'ivr' ? (
                /* IVR Call Screen */
                <div className="flex-1 flex flex-col justify-between py-2 text-center">
                  <div className="space-y-1">
                    <span className="text-[11px] font-bold text-[#606C38] block">
                      KISANQ TOLL-FREE IVR
                    </span>
                    <span className="text-xs font-black text-[#283618]">
                      1800-180-1551
                    </span>
                  </div>

                  {speaking && (
                    <div className="flex items-center justify-center gap-1 text-[#283618] animate-bounce">
                      <Volume2 className="w-4 h-4" />
                      <span className="text-[10px] font-bold">वॉयस प्रॉम्प्ट बज रहा है...</span>
                    </div>
                  )}

                  <div className="bg-[#CCD5AE] p-2 rounded text-[11px] text-[#283618] leading-tight font-sans text-left overflow-y-auto max-h-32">
                    {ivrPrompt || 'मेनू: 1 स्लॉट बुक, 2 स्थिति, 3 सहायता'}
                  </div>

                  <div className="text-[10px] text-[#606C38]">
                    कीपैड से 1, 2 अथवा 3 दबाएं
                  </div>
                </div>
              ) : (
                /* SMS Chat History */
                <div className="flex-1 overflow-y-auto space-y-2 pr-1 text-[11px] leading-tight font-sans">
                  {messages.length === 0 ? (
                    <div className="text-center text-[#606C38] pt-12 text-xs">
                      कोई संदेश नहीं। नीचे दिए गए कमांड भेजें।
                    </div>
                  ) : (
                    messages.map((m) => (
                      <div
                        key={m.id}
                        className={`p-2 rounded max-w-[90%] ${
                          m.direction === 'INBOUND'
                            ? 'ml-auto bg-[#CCD5AE] text-[#283618] font-bold text-right'
                            : 'mr-auto bg-[#FAEDCD] text-[#1B1F1A] border border-[#D4A373]/30'
                        }`}
                      >
                        <div className="text-[9px] text-[#606C38] mb-0.5">
                          {m.direction === 'INBOUND' ? 'Sent to 56161' : 'From: KisanQ-GOV'}
                        </div>
                        <p className="whitespace-pre-line">{m.content}</p>
                      </div>
                    ))
                  )}
                  <div ref={chatEndRef} />
                </div>
              )}

              {/* Screen Bottom Bar */}
              <div className="flex justify-between items-center text-[10px] font-bold pt-1 border-t border-[#B8C7AD]/60 text-[#283618]">
                <span>{activeMode === 'ivr' ? 'म्यूट' : 'ऑप्शंस'}</span>
                <span>{activeMode === 'ivr' ? 'समाप्त' : 'वापस'}</span>
              </div>
            </div>

            {/* Navigation / Call / End Buttons */}
            <div className="w-full grid grid-cols-3 gap-2 mt-4 px-2">
              <button
                onClick={startIVRCall}
                className="h-10 bg-green-700 hover:bg-green-600 rounded-lg flex items-center justify-center text-white shadow-md active:scale-95"
                title="Call KisanQ IVR"
              >
                <Phone className="w-5 h-5" />
              </button>
              <button
                onClick={() => setActiveMode(activeMode === 'sms' ? 'ivr' : 'sms')}
                className="h-10 bg-[#393E46] hover:bg-gray-600 rounded-lg flex items-center justify-center text-xs font-bold text-[#E0A526] shadow-md"
              >
                {activeMode === 'sms' ? 'IVR' : 'SMS'}
              </button>
              <button
                onClick={endIVRCall}
                className="h-10 bg-red-700 hover:bg-red-600 rounded-lg flex items-center justify-center text-white shadow-md active:scale-95"
                title="End Call"
              >
                <PhoneOff className="w-5 h-5" />
              </button>
            </div>

            {/* 12-Key Physical Keypad */}
            <div className="w-full grid grid-cols-3 gap-2 mt-3 px-2">
              {[
                { k: '1', sub: 'Book' },
                { k: '2', sub: 'Status' },
                { k: '3', sub: 'Help' },
                { k: '4', sub: 'GHI' },
                { k: '5', sub: 'JKL' },
                { k: '6', sub: 'MNO' },
                { k: '7', sub: 'PQRS' },
                { k: '8', sub: 'TUV' },
                { k: '9', sub: 'WXYZ' },
                { k: '*', sub: '' },
                { k: '0', sub: 'Space' },
                { k: '#', sub: '' }
              ].map(({ k, sub }) => (
                <button
                  key={k}
                  onClick={() => handleKeypadPress(k)}
                  className="h-10 bg-[#2D333B] hover:bg-[#3D444E] active:bg-[#4E5664] rounded-lg flex flex-col items-center justify-center text-white shadow-sm transition-all"
                >
                  <span className="text-sm font-bold leading-none">{k}</span>
                  {sub && <span className="text-[8px] text-gray-400 mt-0.5">{sub}</span>}
                </button>
              ))}
            </div>
          </div>
        </div>

        {/* Right Col: Interactive Controls & Quick Commands */}
        <div className="lg:col-span-6 space-y-6">
          {/* Quick Commands Bar */}
          <div className="bg-white rounded p-4 border border-[#B8C7AD] shadow-xs space-y-3 text-xs">
            <h3 className="font-bold text-sm text-[#1F5D2E] flex items-center gap-1.5">
              <Sparkles className="w-4 h-4 text-[#E0A526]" />
              <span>{lang === 'hi' ? 'परीक्षण हेतु त्वरित SMS कमांड' : 'Quick SMS Test Commands'}</span>
            </h3>
            <p className="text-[#5C6558] text-[11px]">
              किसी भी बटन पर क्लिक करें, यह तुरंत फीचर फोन से सरकारी गेटवे को भेजा जाएगा:
            </p>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 pt-1">
              {quickCommands.map((item, idx) => (
                <button
                  key={idx}
                  onClick={() => handleSendSMS(item.cmd)}
                  className="p-2.5 rounded bg-[#FAF8F1] border border-[#B8C7AD] hover:border-[#1F5D2E] hover:bg-[#EEF4E6] text-left transition-all"
                >
                  <span className="font-bold text-[#1F5D2E] block">{item.label}</span>
                  <span className="font-mono text-[10px] text-[#5C6558] block mt-0.5">{item.cmd}</span>
                </button>
              ))}
            </div>
          </div>

          {/* Manual SMS Input Box */}
          <div className="bg-white rounded p-4 border border-[#B8C7AD] shadow-xs space-y-3 text-xs">
            <h3 className="font-bold text-sm text-[#1F5D2E] flex items-center gap-1.5">
              <MessageSquare className="w-4 h-4 text-[#1F5D2E]" />
              <span>{lang === 'hi' ? 'कस्टम 2-तरफा SMS भेजें' : 'Send Custom SMS Command'}</span>
            </h3>

            <div>
              <label className="block text-[11px] font-bold text-[#5C6558] mb-1">
                सिम्युलेटेड मोबाइल नंबर (Phone Number):
              </label>
              <input
                type="text"
                value={phoneInput}
                onChange={(e) => setPhoneInput(e.target.value)}
                className="w-full bg-[#FAF8F1] border border-[#B8C7AD] rounded p-2 text-xs font-mono font-bold"
              />
            </div>

            <div className="space-y-1">
              <label className="block text-[11px] font-bold text-[#5C6558]">
                संदेश सामग्री (Message to 56161):
              </label>
              <div className="flex gap-2">
                <input
                  type="text"
                  value={smsText}
                  onChange={(e) => setSmsText(e.target.value)}
                  placeholder="उदा: BOOK WHEAT 40 KQ-MP-IND-01"
                  className="flex-1 bg-[#FAF8F1] border border-[#B8C7AD] rounded p-2 text-xs font-mono"
                />
                <button
                  onClick={() => handleSendSMS()}
                  disabled={loading}
                  className="bg-[#1F5D2E] hover:bg-[#164522] text-white px-4 py-2 rounded font-bold text-xs flex items-center gap-1 shadow-xs"
                >
                  <Send className="w-3.5 h-3.5" />
                  <span>Send</span>
                </button>
              </div>
            </div>
          </div>

          {/* SMS Command Syntax Reference */}
          <div className="bg-[#FAF8F1] rounded p-4 border border-[#D9E2D2] text-xs space-y-2">
            <h4 className="font-bold text-[#1F5D2E] text-xs uppercase tracking-wider">
              {lang === 'hi' ? 'SMS सिंटेक्स निर्देशिका (56161)' : 'SMS Command Syntax Reference'}
            </h4>
            <div className="space-y-1.5 text-[11px] text-[#1B1F1A]">
              <div className="flex justify-between border-b border-[#E5ECD9] pb-1">
                <span className="font-mono font-bold text-[#1F5D2E]">BOOK &lt;CROP&gt; &lt;QTY&gt; &lt;CODE&gt;</span>
                <span className="text-[#5C6558]">स्लॉट बुक करें</span>
              </div>
              <div className="flex justify-between border-b border-[#E5ECD9] pb-1">
                <span className="font-mono font-bold text-[#1F5D2E]">SLOTS &lt;CENTRE_CODE&gt;</span>
                <span className="text-[#5C6558]">उपलब्ध स्लॉट जांचें</span>
              </div>
              <div className="flex justify-between border-b border-[#E5ECD9] pb-1">
                <span className="font-mono font-bold text-[#1F5D2E]">STATUS &lt;TOKEN&gt;</span>
                <span className="text-[#5C6558]">कतार व ईटीए स्थिति</span>
              </div>
              <div className="flex justify-between">
                <span className="font-mono font-bold text-[#1F5D2E]">CANCEL &lt;TOKEN&gt;</span>
                <span className="text-[#5C6558]">बुकिंग निरस्त करें</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
