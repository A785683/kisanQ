import React, { useState, useEffect } from 'react';
import { apiUrl } from '../utils/api';
import { Search, MapPin, Clock, Filter, Calendar, ArrowRight, CheckCircle2 } from 'lucide-react';

export default function FindCentres({ onSelectCentre, lang }) {
  const [centres, setCentres] = useState([]);
  const [loading, setLoading] = useState(true);
  const [stateFilter, setStateFilter] = useState('');
  const [cropFilter, setCropFilter] = useState('');
  const [searchQuery, setSearchQuery] = useState('');

  useEffect(() => {
    fetchCentres();
  }, [stateFilter, cropFilter]);

  const fetchCentres = async () => {
    setLoading(true);
    try {
      let url = apiUrl('/api/v1/centres');
      const params = new URLSearchParams();
      if (stateFilter) params.append('state', stateFilter);
      if (cropFilter) params.append('crop', cropFilter);
      if (params.toString()) url += `?${params.toString()}`;

      const res = await fetch(url);
      if (res.ok) {
        const data = await res.json();
        setCentres(data);
      }
    } catch (err) {
      console.error('Error loading centres:', err);
    } finally {
      setLoading(false);
    }
  };

  const filtered = centres.filter((c) => {
    if (!searchQuery) return true;
    const q = searchQuery.toLowerCase();
    return (
      c.name_en.toLowerCase().includes(q) ||
      c.name_hi.includes(q) ||
      c.code.toLowerCase().includes(q) ||
      c.district.toLowerCase().includes(q)
    );
  });

  const states = ['Madhya Pradesh', 'Punjab', 'Haryana', 'Uttar Pradesh', 'Rajasthan', 'Maharashtra', 'Gujarat'];
  const crops = ['Wheat', 'Soybean', 'Gram', 'Mustard', 'Paddy', 'Tur'];

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-8 py-8">
      {/* Title & Header */}
      <div className="mb-6 border-b border-[#D9E2D2] pb-4">
        <div className="flex items-center gap-2 text-xs font-bold uppercase text-[#2E7D32]">
          <MapPin className="w-4 h-4 text-[#E0A526]" />
          <span>{lang === 'hi' ? 'उपार्जन केंद्र निर्देशिका' : 'Procurement Mandi Directory'}</span>
        </div>
        <h1 className="text-2xl sm:text-3xl font-bold font-serif text-[#1F5D2E] mt-1">
          {lang === 'hi' ? 'निकटतम उपार्जन केंद्र खोजें' : 'Find Procurement Centres'}
        </h1>
        <p className="text-xs sm:text-sm text-[#5C6558] mt-1">
          {lang === 'hi' 
            ? 'राज्य, जिला अथवा फसल के अनुसार अधिकृत सरकारी अनाज मंडियां एवं स्लॉट उपलब्धता देखें।'
            : 'Locate authorized government mandis, check accepted crops and real-time slot availability.'
          }
        </p>
      </div>

      {/* Filter Bar */}
      <div className="bg-[#FAF8F1] rounded p-4 border border-[#D9E2D2] shadow-xs mb-6 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
        {/* Search Input */}
        <div>
          <label className="block text-xs font-bold text-[#1B1F1A] mb-1">
            {lang === 'hi' ? 'नाम या कोड खोजें' : 'Search Name or Code'}
          </label>
          <div className="relative">
            <Search className="w-4 h-4 absolute left-3 top-2.5 text-[#5C6558]" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder={lang === 'hi' ? 'उदा: Indore, खन्ना, KQ-MP...' : 'e.g. Indore, Ludhiana...'}
              className="w-full bg-white border border-[#B8C7AD] rounded pl-9 pr-3 py-2 text-xs focus:ring-1 focus:ring-[#1F5D2E]"
            />
          </div>
        </div>

        {/* State Filter */}
        <div>
          <label className="block text-xs font-bold text-[#1B1F1A] mb-1">
            {lang === 'hi' ? 'राज्य चुनें' : 'Filter by State'}
          </label>
          <select
            value={stateFilter}
            onChange={(e) => setStateFilter(e.target.value)}
            className="w-full bg-white border border-[#B8C7AD] rounded px-3 py-2 text-xs focus:ring-1 focus:ring-[#1F5D2E]"
          >
            <option value="">{lang === 'hi' ? '-- सभी राज्य --' : '-- All States --'}</option>
            {states.map((s) => (
              <option key={s} value={s}>{s}</option>
            ))}
          </select>
        </div>

        {/* Crop Filter */}
        <div>
          <label className="block text-xs font-bold text-[#1B1F1A] mb-1">
            {lang === 'hi' ? 'फसल चुनें' : 'Filter by Crop'}
          </label>
          <select
            value={cropFilter}
            onChange={(e) => setCropFilter(e.target.value)}
            className="w-full bg-white border border-[#B8C7AD] rounded px-3 py-2 text-xs focus:ring-1 focus:ring-[#1F5D2E]"
          >
            <option value="">{lang === 'hi' ? '-- सभी फसलें --' : '-- All Crops --'}</option>
            {crops.map((c) => (
              <option key={c} value={c}>{c}</option>
            ))}
          </select>
        </div>

        {/* Quick Reset */}
        <div className="flex items-end">
          <button
            onClick={() => { setStateFilter(''); setCropFilter(''); setSearchQuery(''); }}
            className="w-full bg-[#EEF4E6] hover:bg-[#D9E2D2] text-[#1F5D2E] font-bold text-xs py-2 rounded transition-colors"
          >
            {lang === 'hi' ? 'फ़िल्टर हटाएं' : 'Reset Filters'}
          </button>
        </div>
      </div>

      {/* Results Count */}
      <div className="flex justify-between items-center mb-4 text-xs text-[#5C6558]">
        <span>
          {lang === 'hi' ? `कुल ${filtered.length} केंद्र पाए गए` : `Found ${filtered.length} active centres`}
        </span>
        <span className="text-[#2E7D32] font-semibold flex items-center gap-1">
          <CheckCircle2 className="w-3.5 h-3.5" />
          {lang === 'hi' ? 'सभी केंद्रों पर ई-उपार्जन प्रणाली सक्रिय है' : 'E-procurement system operational'}
        </span>
      </div>

      {loading ? (
        <div className="text-center py-12 text-[#5C6558] text-sm">
          <div className="w-8 h-8 border-3 border-[#1F5D2E] border-t-transparent rounded-full animate-spin mx-auto mb-2"></div>
          {lang === 'hi' ? 'उपार्जन केंद्र लोड हो रहे हैं...' : 'Loading centres...'}
        </div>
      ) : filtered.length === 0 ? (
        <div className="bg-white rounded p-8 text-center border border-[#D9E2D2] text-sm text-[#5C6558]">
          {lang === 'hi' ? 'चयनित मापदंडों के अनुसार कोई केंद्र नहीं मिला।' : 'No centres found matching current criteria.'}
        </div>
      ) : (
        <>
          {/* Desktop Table View */}
          <div className="hidden md:block overflow-x-auto bg-white rounded border border-[#B8C7AD] shadow-xs">
            <table className="w-full text-left border-collapse gov-table text-xs">
              <thead>
                <tr>
                  <th className="py-3 px-4">कोड</th>
                  <th className="py-3 px-4">{lang === 'hi' ? 'उपार्जन केंद्र का नाम' : 'Mandi Name'}</th>
                  <th className="py-3 px-4">{lang === 'hi' ? 'राज्य एवं जिला' : 'State & District'}</th>
                  <th className="py-3 px-4">{lang === 'hi' ? 'स्वीकृत फसलें' : 'Accepted Crops'}</th>
                  <th className="py-3 px-4">{lang === 'hi' ? 'कार्य समय' : 'Hours'}</th>
                  <th className="py-3 px-4 text-right">{lang === 'hi' ? 'कार्रवाई' : 'Action'}</th>
                </tr>
              </thead>
              <tbody>
                {filtered.map((c) => (
                  <tr key={c.id}>
                    <td className="py-3 px-4 font-mono font-bold text-[#1F5D2E]">
                      {c.code}
                    </td>
                    <td className="py-3 px-4">
                      <div className="font-bold text-[#1B1F1A]">
                        {lang === 'hi' ? c.name_hi : c.name_en}
                      </div>
                      <div className="text-[11px] text-[#5C6558]">
                        {lang === 'hi' ? c.name_en : c.name_hi}
                      </div>
                    </td>
                    <td className="py-3 px-4">
                      <div className="font-medium">{c.district}</div>
                      <div className="text-[11px] text-[#5C6558]">{c.state}</div>
                    </td>
                    <td className="py-3 px-4">
                      <div className="flex flex-wrap gap-1">
                        {c.crops_accepted.split(',').map((crp) => (
                          <span key={crp} className="bg-[#EEF4E6] text-[#2E7D32] px-1.5 py-0.5 rounded text-[10px] font-bold">
                            {crp}
                          </span>
                        ))}
                      </div>
                    </td>
                    <td className="py-3 px-4 text-[#5C6558]">
                      {c.operating_hours}
                    </td>
                    <td className="py-3 px-4 text-right">
                      <button
                        onClick={() => onSelectCentre(c)}
                        className="bg-[#E0A526] hover:bg-[#C8911C] text-[#1B1F1A] font-bold px-3 py-1.5 rounded transition-all inline-flex items-center gap-1 text-xs shadow-xs"
                      >
                        <span>{lang === 'hi' ? 'स्लॉट बुक करें' : 'Book Slot'}</span>
                        <ArrowRight className="w-3.5 h-3.5" />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* Mobile Card View (under 768px) */}
          <div className="md:hidden space-y-3">
            {filtered.map((c) => (
              <div
                key={c.id}
                className="bg-white rounded p-4 border border-[#D9E2D2] shadow-xs space-y-3"
              >
                <div className="flex justify-between items-start">
                  <div>
                    <span className="font-mono text-[11px] font-bold text-[#1F5D2E] bg-[#EEF4E6] px-1.5 py-0.5 rounded">
                      {c.code}
                    </span>
                    <h3 className="font-bold text-sm text-[#1B1F1A] mt-1">
                      {lang === 'hi' ? c.name_hi : c.name_en}
                    </h3>
                  </div>
                  <span className="text-[10px] bg-[#EEF4E6] text-[#2E7D32] px-2 py-0.5 rounded font-bold">
                    {c.district}
                  </span>
                </div>

                <div className="text-xs text-[#5C6558] space-y-1">
                  <div className="flex items-center gap-1">
                    <MapPin className="w-3.5 h-3.5 text-[#E0A526]" />
                    <span>{c.address || `${c.district}, ${c.state}`}</span>
                  </div>
                  <div className="flex items-center gap-1">
                    <Clock className="w-3.5 h-3.5 text-[#E0A526]" />
                    <span>{c.operating_hours}</span>
                  </div>
                </div>

                <div className="flex flex-wrap gap-1 pt-1">
                  {c.crops_accepted.split(',').map((crp) => (
                    <span key={crp} className="bg-[#FAF8F1] border border-[#B8C7AD] text-[#1F5D2E] px-1.5 py-0.5 rounded text-[10px] font-bold">
                      {crp}
                    </span>
                  ))}
                </div>

                <div className="pt-2 border-t border-[#D9E2D2]">
                  <button
                    onClick={() => onSelectCentre(c)}
                    className="w-full bg-[#E0A526] hover:bg-[#C8911C] text-[#1B1F1A] font-bold py-2 rounded text-xs flex items-center justify-center gap-1 shadow-xs"
                  >
                    <span>{lang === 'hi' ? 'इस केंद्र पर स्लॉट बुक करें' : 'Book Slot at this Centre'}</span>
                    <ArrowRight className="w-3.5 h-3.5" />
                  </button>
                </div>
              </div>
            ))}
          </div>
        </>
      )}
    </div>
  );
}
