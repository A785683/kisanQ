import React, { useState } from 'react';
import { HelpCircle, Smartphone, PhoneCall, ChevronDown, ChevronUp } from 'lucide-react';

export default function HelpPage({ defaultTab = 'faq', lang }) {
  const [tab, setTab] = useState(defaultTab);
  const [openFaq, setOpenFaq] = useState(0);

  const faqs = [
    {
      qHi: "स्लॉट बुक करने के लिए किन दस्तावेजों की आवश्यकता है?",
      qEn: "What documents are required for booking a slot?",
      aHi: "किसान भाई को केवल अपना पंजीकृत मोबाइल नंबर, आधार कार्ड और खसरा/खतौनी की प्रति आवश्यक है।",
      aEn: "Farmers require only their registered mobile number, Aadhaar number, and land ownership record."
    },
    {
      qHi: "यदि मेरे पास स्मार्टफ़ोन या इंटरनेट नहीं है, तो मैं स्लॉट कैसे बुक करूं?",
      qEn: "How can I book a slot without a smartphone or internet?",
      aHi: "आप अपने किसी भी साधारण कीपैड मोबाइल से 56161 पर SMS भेज सकते हैं: BOOK <फसल> <क्विंटल> <केंद्र_कोड> (उदा: BOOK WHEAT 40 KQ-MP-IND-01), या टोल-फ्री नंबर 1800-180-1551 पर कॉल कर वॉयस मेनू में 1 दबाएं।",
      aEn: "Send SMS to 56161: BOOK <CROP> <QTY> <CENTRE_CODE> or call 1800-180-1551 and press 1 in the interactive voice menu."
    },
    {
      qHi: "लाइव प्रतीक्षा समय (EWMA) क्या है और यह कैसे काम करता है?",
      qEn: "What is EWMA wait time and how does it calculate my turn?",
      aHi: "EWMA (घातीय भारित गतिशील औसत) हाल ही में संपन्न तौल और गुणवत्ता परीक्षण के वास्तविक समय के आधार पर आपकी बारी का सटीक मिनटों में अनुमान लगाता है। जैसे ही आपका समय 60 मिनट से कम होता है, सिस्टम आपको स्वतः SMS भेजता है।",
      aEn: "EWMA calculates expected wait time based on actual recent throughput. You receive an automatic SMS alert when your wait drops below 60 minutes."
    },
    {
      qHi: "क्या मैं अपना बुक किया गया स्लॉट निरस्त या बदल सकता हूं?",
      qEn: "Can I cancel or reschedule my booked slot?",
      aHi: "हां, 'टोकन स्थिति' पृष्ठ पर जाकर अथवा SMS में CANCEL <टोकन> लिखकर आप स्लॉट निरस्त कर सकते हैं। स्लॉट की क्षमता तुरंत अन्य किसानों के लिए पुनः उपलब्ध हो जाती है।",
      aEn: "Yes, via the Track Status screen or by sending CANCEL <TOKEN> to 56161. Capacity is freed immediately for other farmers."
    },
    {
      qHi: "फसल उपार्जन का भुगतान कब और कैसे प्राप्त होगा?",
      qEn: "When and how is crop payment credited?",
      aHi: "फसल की तौल व गुणवत्ता स्वीकृति के 48 घंटे के भीतर भुगतान सीधे आपके आधार-संबद्ध बैंक खाते (DBT) में अंतरित कर दिया जाता है।",
      aEn: "Direct Benefit Transfer (DBT) is credited directly to your bank account within 48 hours of quality clearance."
    }
  ];

  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-8 py-8">
      <div className="mb-6 border-b border-[#D9E2D2] pb-4">
        <div className="flex items-center gap-2 text-xs font-bold uppercase text-[#2E7D32]">
          <HelpCircle className="w-4 h-4 text-[#E0A526]" />
          <span>{lang === 'hi' ? 'सहायता केंद्र एवं मार्गदर्शिका' : 'Help & Farmer Guides'}</span>
        </div>
        <h1 className="text-2xl sm:text-3xl font-bold font-serif text-[#1F5D2E] mt-1">
          {lang === 'hi' ? 'किसान सहायता एवं अक्सर पूछे जाने वाले प्रश्न' : 'Help & Frequently Asked Questions'}
        </h1>
      </div>

      {/* Tabs */}
      <div className="flex border-b border-[#D9E2D2] mb-6 text-xs font-bold">
        <button
          onClick={() => setTab('faq')}
          className={`pb-3 px-4 border-b-2 transition-colors ${
            tab === 'faq' ? 'border-[#1F5D2E] text-[#1F5D2E]' : 'border-transparent text-[#5C6558]'
          }`}
        >
          {lang === 'hi' ? 'अक्सर पूछे जाने वाले प्रश्न (FAQ)' : 'FAQ'}
        </button>
        <button
          onClick={() => setTab('sms')}
          className={`pb-3 px-4 border-b-2 transition-colors ${
            tab === 'sms' ? 'border-[#1F5D2E] text-[#1F5D2E]' : 'border-transparent text-[#5C6558]'
          }`}
        >
          {lang === 'hi' ? 'SMS गाइड (56161)' : 'SMS Guide'}
        </button>
        <button
          onClick={() => setTab('ivr')}
          className={`pb-3 px-4 border-b-2 transition-colors ${
            tab === 'ivr' ? 'border-[#1F5D2E] text-[#1F5D2E]' : 'border-transparent text-[#5C6558]'
          }`}
        >
          {lang === 'hi' ? 'IVR वॉयस गाइड' : 'IVR Voice Guide'}
        </button>
      </div>

      {tab === 'faq' && (
        <div className="space-y-3">
          {faqs.map((f, idx) => (
            <div
              key={idx}
              className="bg-white rounded border border-[#B8C7AD] overflow-hidden shadow-xs text-xs"
            >
              <button
                onClick={() => setOpenFaq(openFaq === idx ? -1 : idx)}
                className="w-full p-4 text-left font-bold text-[#1B1F1A] flex justify-between items-center hover:bg-[#FAF8F1]"
              >
                <span>{lang === 'hi' ? f.qHi : f.qEn}</span>
                {openFaq === idx ? <ChevronUp className="w-4 h-4 text-[#1F5D2E]" /> : <ChevronDown className="w-4 h-4 text-[#5C6558]" />}
              </button>
              {openFaq === idx && (
                <div className="p-4 pt-0 border-t border-[#F4F6F0] text-[#5C6558] leading-relaxed bg-[#FAF8F1]">
                  {lang === 'hi' ? f.aHi : f.aEn}
                </div>
              )}
            </div>
          ))}
        </div>
      )}

      {tab === 'sms' && (
        <div className="bg-white rounded p-6 border border-[#B8C7AD] shadow-xs text-xs space-y-4">
          <h3 className="font-bold text-sm text-[#1F5D2E]">
            2-तरफा एसएमएस सेवा (56161) उपयोगकर्ता मार्गदर्शिका
          </h3>
          <p className="text-[#5C6558]">
            किसानQ प्रणाली किसी भी साधारण कीपैड फोन पर बिना इंटरनेट कार्य करती है। नीचे दिए गए प्रारूपों में 56161 पर संदेश भेजें:
          </p>

          <div className="space-y-3 pt-2">
            <div className="p-3 rounded bg-[#FAF8F1] border border-[#D9E2D2]">
              <span className="font-bold text-[#1F5D2E] block mb-1">1. स्लॉट बुक करें:</span>
              <p className="font-mono bg-white p-2 rounded border border-[#B8C7AD] text-[#1B1F1A]">
                BOOK &lt;फसल&gt; &lt;क्विंटल&gt; &lt;केंद्र_कोड&gt;
              </p>
              <span className="text-[11px] text-[#5C6558] mt-1 block">उदा: BOOK WHEAT 40 KQ-MP-IND-01</span>
            </div>

            <div className="p-3 rounded bg-[#FAF8F1] border border-[#D9E2D2]">
              <span className="font-bold text-[#1F5D2E] block mb-1">2. उपलब्ध स्लॉट देखें:</span>
              <p className="font-mono bg-white p-2 rounded border border-[#B8C7AD] text-[#1B1F1A]">
                SLOTS &lt;केंद्र_कोड&gt;
              </p>
              <span className="text-[11px] text-[#5C6558] mt-1 block">उदा: SLOTS KQ-MP-IND-01</span>
            </div>

            <div className="p-3 rounded bg-[#FAF8F1] border border-[#D9E2D2]">
              <span className="font-bold text-[#1F5D2E] block mb-1">3. टोकन स्थिति व ईटीए जांचें:</span>
              <p className="font-mono bg-white p-2 rounded border border-[#B8C7AD] text-[#1B1F1A]">
                STATUS &lt;टोकन_नंबर&gt;
              </p>
              <span className="text-[11px] text-[#5C6558] mt-1 block">उदा: STATUS KQ-IND-26-1042</span>
            </div>
          </div>
        </div>
      )}

      {tab === 'ivr' && (
        <div className="bg-white rounded p-6 border border-[#B8C7AD] shadow-xs text-xs space-y-4">
          <h3 className="font-bold text-sm text-[#1F5D2E]">
            टोल-फ्री IVR वॉयस हेल्पलाइन: 1800-180-1551
          </h3>
          <p className="text-[#5C6558]">
            कम साक्षर अथवा इंटरनेट रहित किसान भाई सीधे हेल्पलाइन पर कॉल करके अपनी मातृभाषा (हिंदी) में ऑडियो मेनू द्वारा स्लॉट बुक कर सकते हैं:
          </p>

          <div className="space-y-2 pt-2">
            <div className="flex items-center gap-3 p-3 bg-[#EEF4E6] rounded border border-[#6FA83A]">
              <span className="w-7 h-7 rounded-full bg-[#1F5D2E] text-[#E0A526] font-bold flex items-center justify-center">1</span>
              <div>
                <span className="font-bold text-[#1B1F1A]">स्लॉट बुकिंग मेनू</span>
                <p className="text-[11px] text-[#5C6558]">फसल व मात्रा बोलकर या कीपैड से पुष्टि कर स्लॉट बुक करें</p>
              </div>
            </div>

            <div className="flex items-center gap-3 p-3 bg-[#EEF4E6] rounded border border-[#6FA83A]">
              <span className="w-7 h-7 rounded-full bg-[#1F5D2E] text-[#E0A526] font-bold flex items-center justify-center">2</span>
              <div>
                <span className="font-bold text-[#1B1F1A]">टोकन स्थिति एवं कतार समय</span>
                <p className="text-[11px] text-[#5C6558]">अपने मोबाइल नंबर पर सक्रिय टोकन की वर्तमान स्थिति सुनें</p>
              </div>
            </div>

            <div className="flex items-center gap-3 p-3 bg-[#EEF4E6] rounded border border-[#6FA83A]">
              <span className="w-7 h-7 rounded-full bg-[#1F5D2E] text-[#E0A526] font-bold flex items-center justify-center">3</span>
              <div>
                <span className="font-bold text-[#1B1F1A]">किसान सहायता अधिकारी</span>
                <p className="text-[11px] text-[#5C6558]">मंडी नोडल अधिकारी से सीधे फोन पर बात करें</p>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
