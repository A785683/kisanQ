import React, { useState } from 'react';
import { apiUrl } from '../utils/api';
import { AlertCircle, CheckCircle, Send, FileText } from 'lucide-react';

export default function GrievanceForm({ lang }) {
  const [farmerName, setFarmerName] = useState('');
  const [phone, setPhone] = useState('');
  const [tokenNumber, setTokenNumber] = useState('');
  const [category, setCategory] = useState('Slot Rescheduling');
  const [description, setDescription] = useState('');
  const [loading, setLoading] = useState(false);
  const [ticket, setTicket] = useState(null);

  const categories = [
    'Slot Rescheduling',
    'Mandi Gate Entry Issue',
    'Weighbridge Discrepancy',
    'Quality Inspection Appeal',
    'Payment (DBT) Delay',
    'Other Technical Query'
  ];

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    try {
      const res = await fetch(apiUrl('/api/v1/grievance'), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          farmer_name: farmerName,
          phone: phone,
          token_number: tokenNumber || null,
          category: category,
          description: description
        })
      });
      const data = await res.json();
      setTicket(data);
    } catch (e) {
      alert('Failed to submit grievance: ' + e.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-2xl mx-auto px-4 sm:px-8 py-8">
      <div className="mb-6 border-b border-[#D9E2D2] pb-4">
        <div className="flex items-center gap-2 text-xs font-bold uppercase text-[#2E7D32]">
          <AlertCircle className="w-4 h-4 text-[#E0A526]" />
          <span>{lang === 'hi' ? 'नागरिक अधिकार एवं निवारण' : 'Citizen Redressal Charter'}</span>
        </div>
        <h1 className="text-2xl sm:text-3xl font-bold font-serif text-[#1F5D2E] mt-1">
          {lang === 'hi' ? 'किसान शिकायत निवारण पोर्टल' : 'Farmer Grievance Registration'}
        </h1>
        <p className="text-xs sm:text-sm text-[#5C6558] mt-1">
          {lang === 'hi'
            ? 'स्लॉट, तौल, गुणवत्ता जांच अथवा भुगतान संबंधी किसी भी समस्या हेतु शिकायत दर्ज करें। 48 घंटे में समाधान।'
            : 'Register complaints regarding slot booking, weighbridge, quality inspection or payment. 48-hour SLA resolution.'
          }
        </p>
      </div>

      {ticket ? (
        <div className="bg-[#FAF8F1] rounded p-6 border-2 border-[#1F5D2E] text-center space-y-4 shadow-md">
          <CheckCircle className="w-12 h-12 text-[#1F5D2E] mx-auto" />
          <div>
            <span className="text-xs text-[#2E7D32] font-bold uppercase">
              {lang === 'hi' ? 'शिकायत सफलतापूर्वक दर्ज' : 'Complaint Successfully Registered'}
            </span>
            <h2 className="text-2xl font-black font-mono text-[#1F5D2E] mt-1">
              {ticket.ticket_id}
            </h2>
          </div>
          <p className="text-xs text-[#1B1F1A] max-w-md mx-auto">
            {ticket.message}
          </p>
          <div className="pt-2">
            <button
              onClick={() => { setTicket(null); setDescription(''); }}
              className="bg-[#1F5D2E] hover:bg-[#164522] text-white font-bold text-xs px-6 py-2 rounded"
            >
              {lang === 'hi' ? 'अन्य शिकायत दर्ज करें' : 'File Another Grievance'}
            </button>
          </div>
        </div>
      ) : (
        <form onSubmit={handleSubmit} className="bg-white rounded p-6 border border-[#B8C7AD] shadow-xs space-y-4 text-xs">
          <div>
            <label className="block font-bold text-[#1B1F1A] mb-1">
              {lang === 'hi' ? 'किसान का नाम' : 'Farmer Name'} *
            </label>
            <input
              type="text"
              value={farmerName}
              onChange={(e) => setFarmerName(e.target.value)}
              placeholder={lang === 'hi' ? 'उदा: दिनेश शर्मा' : 'e.g. Ramesh Patel'}
              className="w-full bg-[#FAF8F1] border border-[#B8C7AD] rounded p-2.5 font-medium"
              required
            />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block font-bold text-[#1B1F1A] mb-1">
                {lang === 'hi' ? 'मोबाइल नंबर' : 'Mobile Number'} *
              </label>
              <input
                type="tel"
                value={phone}
                maxLength="10"
                onChange={(e) => setPhone(e.target.value)}
                placeholder="9876543210"
                className="w-full bg-[#FAF8F1] border border-[#B8C7AD] rounded p-2.5 font-mono font-bold"
                required
              />
            </div>

            <div>
              <label className="block font-bold text-[#1B1F1A] mb-1">
                {lang === 'hi' ? 'संबंधित टोकन नंबर (वैकल्पिक)' : 'Token Number (Optional)'}
              </label>
              <input
                type="text"
                value={tokenNumber}
                onChange={(e) => setTokenNumber(e.target.value.toUpperCase())}
                placeholder="KQ-IND-26-XXXX"
                className="w-full bg-[#FAF8F1] border border-[#B8C7AD] rounded p-2.5 font-mono uppercase"
              />
            </div>
          </div>

          <div>
            <label className="block font-bold text-[#1B1F1A] mb-1">
              {lang === 'hi' ? 'शिकायत की श्रेणी' : 'Grievance Category'} *
            </label>
            <select
              value={category}
              onChange={(e) => setCategory(e.target.value)}
              className="w-full bg-[#FAF8F1] border border-[#B8C7AD] rounded p-2.5 font-medium"
            >
              {categories.map((cat) => (
                <option key={cat} value={cat}>{cat}</option>
              ))}
            </select>
          </div>

          <div>
            <label className="block font-bold text-[#1B1F1A] mb-1">
              {lang === 'hi' ? 'समस्या का विस्तृत विवरण' : 'Description of Grievance'} *
            </label>
            <textarea
              rows="4"
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder={lang === 'hi' ? 'कृपया अपनी समस्या का स्पष्ट विवरण दें...' : 'Provide specific details regarding the issue...'}
              className="w-full bg-[#FAF8F1] border border-[#B8C7AD] rounded p-2.5 font-medium"
              required
            ></textarea>
          </div>

          <div className="pt-2">
            <button
              type="submit"
              disabled={loading}
              className="w-full bg-[#E0A526] hover:bg-[#C8911C] text-[#1B1F1A] font-bold py-3 rounded text-sm shadow-xs flex items-center justify-center gap-2"
            >
              {loading ? (
                <div className="w-4 h-4 border-2 border-[#1B1F1A] border-t-transparent rounded-full animate-spin"></div>
              ) : (
                <>
                  <Send className="w-4 h-4" />
                  <span>{lang === 'hi' ? 'शिकायत दर्ज करें (Submit Ticket)' : 'Submit Grievance Ticket'}</span>
                </>
              )}
            </button>
          </div>
        </form>
      )}
    </div>
  );
}
