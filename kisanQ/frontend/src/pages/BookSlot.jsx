import React, { useState, useEffect } from 'react';
import { apiUrl } from '../utils/api';
import {
  CalendarCheck, Warehouse, Wheat, Scale, Clock,
  CheckCircle, AlertCircle, ArrowRight, User, Phone, Check
} from 'lucide-react';

export default function BookSlot({ preselectedCentre, onBookingComplete, lang, farmerUser }) {
  const [centres, setCentres] = useState([]);
  const [selectedCentreId, setSelectedCentreId] = useState(preselectedCentre?.id || '');
  const [slots, setSlots] = useState([]);
  const [loadingSlots, setLoadingSlots] = useState(false);
  const [selectedSlotId, setSelectedSlotId] = useState(null);

  const getLocalDateString = () => {
    const d = new Date();
    const year = d.getFullYear();
    const month = String(d.getMonth() + 1).padStart(2, '0');
    const day = String(d.getDate()).padStart(2, '0');
    return `${year}-${month}-${day}`;
  };

  // Form fields
  const [farmerName, setFarmerName] = useState(farmerUser?.username || '');
  const [phone, setPhone] = useState('');
  const [crop, setCrop] = useState('Wheat');
  const [quantity, setQuantity] = useState(40.0);
  const [targetDate, setTargetDate] = useState(getLocalDateString);

  // Submission & Confirmation state
  const [submitting, setSubmitting] = useState(false);
  const [bookingResult, setBookingResult] = useState(null);
  const [errorMessage, setErrorMessage] = useState('');

  // Fetch centres list
  useEffect(() => {
    fetch(apiUrl('/api/v1/centres'))
      .then((r) => r.json())
      .then((data) => {
        setCentres(data);
        if (!selectedCentreId && data.length > 0) {
          setSelectedCentreId(data[0].id);
        }
      })
      .catch(console.error);
  }, []);

  // Fetch slots whenever centre or date changes
  useEffect(() => {
    if (!selectedCentreId) return;
    setLoadingSlots(true);
    setSelectedSlotId(null);
    fetch(apiUrl(`/api/v1/slots?centre_id=${selectedCentreId}&slot_date=${targetDate}`))
      .then((r) => r.json())
      .then((data) => {
        setSlots(data);
        // Preselect first available slot if any
        const avail = data.find((s) => !s.is_full);
        if (avail) setSelectedSlotId(avail.id);
      })
      .catch(console.error)
      .finally(() => setLoadingSlots(false));
  }, [selectedCentreId, targetDate]);

  const selectedCentre = centres.find((c) => c.id === parseInt(selectedCentreId));

  const handleBooking = async (e) => {
    e.preventDefault();
    setErrorMessage('');

    if (!selectedSlotId) {
      setErrorMessage(lang === 'hi' ? 'कृपया एक उपलब्ध समय स्लॉट चुनें।' : 'Please select an available time slot.');
      return;
    }
    if (!farmerName.trim()) {
      setErrorMessage(lang === 'hi' ? 'कृपया किसान का नाम दर्ज करें।' : 'Please enter farmer name.');
      return;
    }
    const cleanPhone = phone.replace(/\D/g, '');
    if (cleanPhone.length !== 10) {
      setErrorMessage(lang === 'hi' ? 'कृपया सही 10-अंकीय मोबाइल नंबर दर्ज करें।' : 'Please enter valid 10-digit mobile number.');
      return;
    }

    setSubmitting(true);
    try {
      const headers = { 'Content-Type': 'application/json' };
      if (farmerUser?.access_token) {
        headers['Authorization'] = `Bearer ${farmerUser.access_token}`;
      }
      const res = await fetch(apiUrl('/api/v1/bookings'), {
        method: 'POST',
        headers,
        body: JSON.stringify({
          phone: cleanPhone,
          farmer_name: farmerName.trim(),
          centre_id: parseInt(selectedCentreId),
          slot_id: selectedSlotId,
          crop: crop,
          quantity_quintals: parseFloat(quantity),
          state: selectedCentre?.state || 'Madhya Pradesh',
          district: selectedCentre?.district || 'Indore'
        })
      });

      const data = await res.json();
      if (!res.ok) {
        throw new Error(data.detail || 'Booking failed');
      }

      setBookingResult(data);
    } catch (err) {
      setErrorMessage(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-8 py-8">
      {/* Title */}
      <div className="mb-6 border-b border-[#D9E2D2] pb-4">
        <div className="flex items-center gap-2 text-xs font-bold uppercase text-[#2E7D32]">
          <CalendarCheck className="w-4 h-4 text-[#E0A526]" />
          <span>{lang === 'hi' ? 'सीधा स्लॉट आवंटन' : 'Direct Slot Allocation'}</span>
        </div>
        <h1 className="text-2xl sm:text-3xl font-bold font-serif text-[#1F5D2E] mt-1">
          {lang === 'hi' ? 'मंडी स्लॉट बुक करें' : 'Book Procurement Slot'}
        </h1>
        <p className="text-xs sm:text-sm text-[#5C6558] mt-1">
          {lang === 'hi'
            ? 'अपनी सुविधानुसार समय चुनें। डेटाबेस रो-लॉक द्वारा शत-प्रतिशत स्लॉट गारंटी।'
            : 'Select appointment slot with row-locked atomic capacity guarantee. Zero double booking.'
          }
        </p>
      </div>

      {bookingResult ? (
        /* Confirmation Card */
        <div className="bg-[#FAF8F1] rounded p-6 sm:p-8 border-2 border-[#1F5D2E] shadow-xl text-center space-y-6">
          <div className="w-16 h-16 bg-[#EEF4E6] text-[#1F5D2E] rounded-full flex items-center justify-center mx-auto shadow-sm">
            <Check className="w-9 h-9 text-[#1F5D2E]" />
          </div>

          <div>
            <span className="text-xs font-bold uppercase tracking-wider text-[#2E7D32]">
              {lang === 'hi' ? 'स्लॉट सफलतापूर्वक बुक हो गया!' : 'Slot Successfully Booked!'}
            </span>
            <h2 className="text-3xl sm:text-4xl font-black font-mono text-[#1F5D2E] mt-1">
              {bookingResult.token_number}
            </h2>
            <span className="inline-block bg-[#E0A526] text-[#1B1F1A] font-mono text-xs font-bold px-3 py-1 rounded-full mt-2">
              Booking Ref: {bookingResult.booking_code}
            </span>
          </div>

          <div className="bg-white rounded p-4 border border-[#B8C7AD] max-w-md mx-auto text-left text-xs space-y-2.5">
            <div className="flex justify-between border-b border-[#D9E2D2] pb-1.5">
              <span className="text-[#5C6558]">{lang === 'hi' ? 'किसान का नाम' : 'Farmer Name'}:</span>
              <span className="font-bold text-[#1B1F1A]">{bookingResult.farmer_name}</span>
            </div>
            <div className="flex justify-between border-b border-[#D9E2D2] pb-1.5">
              <span className="text-[#5C6558]">{lang === 'hi' ? 'उपार्जन केंद्र' : 'Mandi Centre'}:</span>
              <span className="font-bold text-[#1B1F1A] text-right">{bookingResult.centre_name_hi} ({bookingResult.centre_code})</span>
            </div>
            <div className="flex justify-between border-b border-[#D9E2D2] pb-1.5">
              <span className="text-[#5C6558]">{lang === 'hi' ? 'दिनांक एवं समय' : 'Date & Time'}:</span>
              <span className="font-bold text-[#1F5D2E]">{bookingResult.slot_date} | {bookingResult.slot_time}</span>
            </div>
            <div className="flex justify-between border-b border-[#D9E2D2] pb-1.5">
              <span className="text-[#5C6558]">{lang === 'hi' ? 'फसल व मात्रा' : 'Crop & Quantity'}:</span>
              <span className="font-bold text-[#1B1F1A]">{bookingResult.crop} ({bookingResult.quantity_quintals} Qtl)</span>
            </div>
            <div className="flex justify-between">
              <span className="text-[#5C6558]">{lang === 'hi' ? 'पंजीकृत मोबाइल' : 'Mobile Alert'}:</span>
              <span className="font-mono text-[#1B1F1A]">{bookingResult.phone_masked}</span>
            </div>
          </div>

          {/* SMS Notification Banner */}
          <div className="bg-[#EEF4E6] border border-[#6FA83A] rounded p-3 max-w-md mx-auto text-xs text-[#1F5D2E] flex items-center gap-2">
            <CheckCircle className="w-5 h-5 text-[#2E7D32] flex-shrink-0" />
            <p className="text-left">
              {lang === 'hi'
                ? 'पुष्टि SMS सिम्युलेटर (/simulator) तथा आपके मोबाइल पर भेज दिया गया है।'
                : 'Confirmation SMS dispatched to simulator (/simulator) and mobile.'
              }
            </p>
          </div>

          <div className="flex flex-col sm:flex-row justify-center gap-3 pt-2">
            <button
              onClick={() => onBookingComplete(bookingResult.token_number)}
              className="bg-[#1F5D2E] hover:bg-[#164522] text-white font-bold px-6 py-2.5 rounded text-xs shadow-md"
            >
              {lang === 'hi' ? 'टोकन स्थिति ट्रैक करें' : 'Track Token Status'}
            </button>
            <button
              onClick={() => { setBookingResult(null); setSelectedSlotId(null); }}
              className="bg-white hover:bg-[#EEF4E6] text-[#1F5D2E] font-bold px-6 py-2.5 rounded text-xs border border-[#1F5D2E]"
            >
              {lang === 'hi' ? 'एक और स्लॉट बुक करें' : 'Book Another Slot'}
            </button>
          </div>
        </div>
      ) : (
        /* Booking Form */
        <form onSubmit={handleBooking} className="bg-white rounded p-6 sm:p-8 border border-[#B8C7AD] shadow-sm space-y-6">
          {errorMessage && (
            <div className="bg-red-50 border-l-4 border-red-600 p-3 rounded text-xs text-red-800 flex items-center gap-2">
              <AlertCircle className="w-4 h-4 flex-shrink-0 text-red-600" />
              <span>{errorMessage}</span>
            </div>
          )}

          {/* Step 1: Select Centre */}
          <div className="space-y-2">
            <label className="block text-xs font-bold text-[#1B1F1A] flex items-center gap-1.5">
              <Warehouse className="w-4 h-4 text-[#1F5D2E]" />
              <span>1. {lang === 'hi' ? 'उपार्जन केंद्र का चयन करें' : 'Select Procurement Centre'}</span>
            </label>
            <select
              value={selectedCentreId}
              onChange={(e) => setSelectedCentreId(e.target.value)}
              className="w-full bg-[#FAF8F1] border border-[#B8C7AD] rounded p-2.5 text-xs font-medium focus:ring-2 focus:ring-[#1F5D2E]"
            >
              {centres.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.code} - {c.name_hi} ({c.district}, {c.state})
                </option>
              ))}
            </select>
          </div>

          {/* Step 2: Crop & Quantity */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div className="space-y-1.5">
              <label className="block text-xs font-bold text-[#1B1F1A] flex items-center gap-1.5">
                <Wheat className="w-4 h-4 text-[#1F5D2E]" />
                <span>2. {lang === 'hi' ? 'उपज / फसल' : 'Crop Type'}</span>
              </label>
              <select
                value={crop}
                onChange={(e) => setCrop(e.target.value)}
                className="w-full bg-[#FAF8F1] border border-[#B8C7AD] rounded p-2.5 text-xs font-medium"
              >
                {['Wheat', 'Soybean', 'Gram', 'Mustard', 'Paddy', 'Tur'].map((cr) => (
                  <option key={cr} value={cr}>{cr}</option>
                ))}
              </select>
            </div>

            <div className="space-y-1.5">
              <label className="block text-xs font-bold text-[#1B1F1A] flex items-center gap-1.5">
                <Scale className="w-4 h-4 text-[#1F5D2E]" />
                <span>3. {lang === 'hi' ? 'अनुमानित मात्रा (क्विंटल)' : 'Estimated Quantity (Quintals)'}</span>
              </label>
              <input
                type="number"
                min="5"
                max="150"
                step="1"
                value={quantity}
                onChange={(e) => setQuantity(e.target.value)}
                className="w-full bg-[#FAF8F1] border border-[#B8C7AD] rounded p-2.5 text-xs font-bold"
                required
              />
            </div>
          </div>

          {/* Step 3: Date & Slots Matrix */}
          <div className="space-y-3 pt-2 border-t border-[#D9E2D2]">
            <div className="flex flex-col sm:flex-row justify-between sm:items-center gap-2">
              <label className="block text-xs font-bold text-[#1B1F1A] flex items-center gap-1.5">
                <Clock className="w-4 h-4 text-[#1F5D2E]" />
                <span>4. {lang === 'hi' ? 'दिनांक एवं समय स्लॉट चुनें' : 'Select Date & Time Slot'}</span>
              </label>
              <input
                type="date"
                value={targetDate}
                min={getLocalDateString()}
                onChange={(e) => setTargetDate(e.target.value)}
                className="bg-[#FAF8F1] border border-[#B8C7AD] rounded px-3 py-1 text-xs font-bold text-[#1F5D2E]"
              />
            </div>

            {loadingSlots ? (
              <div className="text-center py-6 text-xs text-[#5C6558]">
                {lang === 'hi' ? 'स्लॉट क्षमता जांची जा रही है...' : 'Checking real-time slot capacity...'}
              </div>
            ) : slots.length === 0 ? (
              <div className="bg-[#FAF8F1] p-4 text-center rounded text-xs text-[#5C6558]">
                {lang === 'hi' ? 'इस तिथि के लिए कोई स्लॉट उपलब्ध नहीं हैं।' : 'No slots configured for this date.'}
              </div>
            ) : (
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-2.5">
                {slots.map((s) => {
                  const isSelected = selectedSlotId === s.id;
                  const isFull = s.is_full;
                  return (
                    <button
                      key={s.id}
                      type="button"
                      disabled={isFull}
                      onClick={() => setSelectedSlotId(s.id)}
                      className={`p-3 rounded border text-left transition-all ${isFull
                          ? 'bg-gray-100 border-gray-300 text-gray-400 cursor-not-allowed opacity-60'
                          : isSelected
                            ? 'bg-[#1F5D2E] text-white border-[#1F5D2E] shadow-md ring-2 ring-[#E0A526]'
                            : 'bg-[#FAF8F1] text-[#1B1F1A] border-[#B8C7AD] hover:border-[#1F5D2E]'
                        }`}
                    >
                      <div className="flex justify-between items-center text-xs font-bold">
                        <span>{s.start_time.slice(0, 5)} - {s.end_time.slice(0, 5)}</span>
                        <span className={`text-[10px] px-1.5 py-0.2 rounded font-mono ${isFull
                            ? 'bg-red-100 text-red-700'
                            : isSelected
                              ? 'bg-[#E0A526] text-[#1B1F1A]'
                              : 'bg-[#EEF4E6] text-[#2E7D32]'
                          }`}>
                          {isFull ? 'FULL' : `${s.available_capacity}/${s.total_capacity} Left`}
                        </span>
                      </div>
                      <div className="text-[10px] opacity-80 mt-1">
                        {isFull ? 'कोई स्लॉट रिक्त नहीं' : 'उपलब्ध (तुरंत पुष्टि)'}
                      </div>
                    </button>
                  );
                })}
              </div>
            )}
          </div>

          {/* Step 4: Farmer Details */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 pt-2 border-t border-[#D9E2D2]">
            <div className="space-y-1.5">
              <label className="block text-xs font-bold text-[#1B1F1A] flex items-center gap-1.5">
                <User className="w-4 h-4 text-[#1F5D2E]" />
                <span>5. {lang === 'hi' ? 'किसान का नाम' : 'Farmer Full Name'}</span>
              </label>
              <input
                type="text"
                value={farmerName}
                onChange={(e) => setFarmerName(e.target.value)}
                placeholder={lang === 'hi' ? 'उदा: रामरतन पाटीदार' : 'e.g. Rameshwar Patel'}
                className="w-full bg-[#FAF8F1] border border-[#B8C7AD] rounded p-2.5 text-xs font-medium"
                required
              />
            </div>

            <div className="space-y-1.5">
              <label className="block text-xs font-bold text-[#1B1F1A] flex items-center gap-1.5">
                <Phone className="w-4 h-4 text-[#1F5D2E]" />
                <span>6. {lang === 'hi' ? 'मोबाइल नंबर (SMS सूचना हेतु)' : 'Mobile Number (for SMS)'}</span>
              </label>
              <input
                type="tel"
                maxLength="10"
                pattern="[0-9]{10}"
                value={phone}
                onChange={(e) => setPhone(e.target.value)}
                placeholder="9876543210"
                className="w-full bg-[#FAF8F1] border border-[#B8C7AD] rounded p-2.5 text-xs font-bold tracking-wider"
                required
              />
            </div>
          </div>

          {/* Sticky Submit Button */}
          <div className="pt-4 border-t border-[#D9E2D2]">
            <button
              type="submit"
              disabled={submitting}
              className="w-full bg-[#E0A526] hover:bg-[#C8911C] text-[#1B1F1A] font-bold text-sm sm:text-base py-3.5 rounded shadow-md transition-all active:scale-[0.99] flex items-center justify-center gap-2"
            >
              {submitting ? (
                <div className="w-5 h-5 border-2 border-[#1B1F1A] border-t-transparent rounded-full animate-spin"></div>
              ) : (
                <>
                  <CalendarCheck className="w-5 h-5" />
                  <span>{lang === 'hi' ? 'स्लॉट बुक करें एवं टोकन प्राप्त करें' : 'Confirm Slot & Generate Token'}</span>
                </>
              )}
            </button>
            <p className="text-[11px] text-[#5C6558] text-center mt-2">
              {lang === 'hi'
                ? 'बुकिंग होते ही टोकन नंबर व विवरण तुरंत आपके मोबाइल पर SMS द्वारा भेजा जाएगा।'
                : 'Confirmation token and instructions will be sent via SMS immediately.'
              }
            </p>
          </div>
        </form>
      )}
    </div>
  );
}
