import React, { useState, useEffect, useCallback, useRef } from 'react';
import { apiUrl, wsUrl } from '../utils/api';
import {
  ShieldCheck, Users, PhoneCall, Check, Clock, AlertTriangle,
  WifiOff, RefreshCw, LogIn, Scale, Shield, FileCheck2,
  IndianRupee, Sliders, History, Sparkles, UserCheck
} from 'lucide-react';
import { addPendingUpdate, getPendingUpdates, removePendingUpdates } from '../utils/indexedDB';

export default function StaffPWA({ staffUser, onLoginSuccess, onLogout, lang }) {
  // Login form state
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [loginError, setLoginError] = useState('');
  const [loginLoading, setLoginLoading] = useState(false);

  // Staff board state
  const [board, setBoard] = useState(null);
  const [loadingBoard, setLoadingBoard] = useState(false);
  const [boardError, setBoardError] = useState('');
  const [boardNotice, setBoardNotice] = useState('');
  const [activeTab, setActiveTab] = useState('queue'); // 'queue', 'capacity', 'audit'
  const [auditLogs, setAuditLogs] = useState([]);
  const [centres, setCentres] = useState([]);
  const [selectedCentreId, setSelectedCentreId] = useState(() => staffUser?.centre_id || null);

  // Manual entry modal
  const [manualModalOpen, setManualModalOpen] = useState(false);
  const [manualTargetBooking, setManualTargetBooking] = useState(null);
  const [manualStatus, setManualStatus] = useState('ARRIVED');
  const [manualReason, setManualReason] = useState('Farmer arrived without phone notification');

  // Offline mode state & IndexedDB
  const [isOnline, setIsOnline] = useState(navigator.onLine);
  const [pendingSyncCount, setPendingSyncCount] = useState(0);
  const [syncing, setSyncing] = useState(false);

  // Monitor network status
  useEffect(() => {
    const handleOnline = () => { setIsOnline(true); syncOfflineData(); };
    const handleOffline = () => setIsOnline(false);

    window.addEventListener('online', handleOnline);
    window.addEventListener('offline', handleOffline);

    // Check pending updates count on mount
    getPendingUpdates().then((items) => setPendingSyncCount(items.length));

    return () => {
      window.removeEventListener('online', handleOnline);
      window.removeEventListener('offline', handleOffline);
    };
  }, []);

  const isAdmin = staffUser?.role === 'admin';
  const centreId = isAdmin ? selectedCentreId : (staffUser?.centre_id ?? null);
  const wsRef = useRef(null);

  // Sync selectedCentreId when staffUser changes
  useEffect(() => {
    if (!staffUser) {
      setSelectedCentreId(null);
      setBoard(null);
      setBoardError('');
      return;
    }
    if (staffUser.role === 'admin') {
      fetch(apiUrl('/api/v1/centres'))
        .then((r) => (r.ok ? r.json() : Promise.reject(new Error('Failed to load centres'))))
        .then((data) => {
          setCentres(data);
          setSelectedCentreId((prev) => prev || staffUser.centre_id || (data[0]?.id ?? null));
        })
        .catch((e) => setBoardError(e.message || 'Unable to load centres.'));
    } else {
      setSelectedCentreId(staffUser.centre_id ?? null);
    }
  }, [staffUser]);

  const loadBoard = useCallback(async () => {
    if (!staffUser) return;
    if (!centreId) {
      if (!isAdmin) {
        setBoardError(lang === 'hi' ? 'इस स्टाफ खाते को कोई मंडी केंद्र आवंटित नहीं है।' : 'No centre assigned to this staff account.');
      }
      return;
    }
    setLoadingBoard(true);
    try {
      const res = await fetch(apiUrl(`/api/v1/staff/board/${centreId}`), {
        headers: {
          'Authorization': `Bearer ${staffUser?.access_token || ''}`
        }
      });
      const data = await res.json().catch(() => ({}));
      if (res.status === 401) {
        onLogout?.();
        return;
      }
      if (!res.ok) {
        throw new Error(data.detail || `Failed to load staff board (${res.status})`);
      }
      setBoard(data);
      setBoardError('');
    } catch (e) {
      console.warn('Board fetch failed:', e);
      setBoardError(e.message || 'Failed to load staff board.');
    } finally {
      setLoadingBoard(false);
    }
  }, [staffUser, centreId, isAdmin, lang]);

  useEffect(() => {
    if (staffUser && centreId) {
      loadBoard();
    }
  }, [staffUser, centreId, loadBoard]);

  // Real-time WebSocket subscription + 12s polling fallback
  useEffect(() => {
    if (!staffUser || !centreId) return;

    let isUnmounted = false;
    let reconnectTimer = null;
    let heartbeatTimer = null;

    const connectWebSocket = () => {
      if (isUnmounted || !navigator.onLine) return;
      const socketUrl = wsUrl(`/ws/queue/${centreId}`);
      const ws = new WebSocket(socketUrl);
      wsRef.current = ws;

      ws.onopen = () => {
        heartbeatTimer = setInterval(() => {
          if (ws.readyState === WebSocket.OPEN) {
            ws.send('ping');
          }
        }, 25000);
      };

      ws.onmessage = (event) => {
        try {
          const msg = JSON.parse(event.data);
          if (msg.type === 'QUEUE_UPDATED') {
            loadBoard();
          }
        } catch {
          // ignore malformed messages
        }
      };

      ws.onclose = () => {
        if (heartbeatTimer) clearInterval(heartbeatTimer);
        if (!isUnmounted) {
          reconnectTimer = setTimeout(connectWebSocket, 3000);
        }
      };

      ws.onerror = () => {
        ws.close();
      };
    };

    connectWebSocket();

    const pollTimer = setInterval(() => {
      if (navigator.onLine) {
        loadBoard();
      }
    }, 12000);

    return () => {
      isUnmounted = true;
      if (reconnectTimer) clearTimeout(reconnectTimer);
      if (heartbeatTimer) clearInterval(heartbeatTimer);
      clearInterval(pollTimer);
      if (wsRef.current) {
        wsRef.current.close();
        wsRef.current = null;
      }
    };
  }, [staffUser, centreId, loadBoard]);

  const handleLogin = async (e) => {
    e.preventDefault();
    setLoginError('');
    setLoginLoading(true);
    try {
      const res = await fetch(apiUrl('/api/v1/auth/staff-login'), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ username, password })
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || 'Login failed');
      onLoginSuccess(data);
    } catch (err) {
      setLoginError(err.message);
    } finally {
      setLoginLoading(false);
    }
  };

  // One-tap Call Next
  const handleCallNext = async () => {
    if (!isOnline) {
      setBoardError(lang === 'hi' ? 'ऑफ़लाइन मोड में अगला टोकन नहीं बुलाया जा सकता।' : 'Cannot call next token while offline.');
      return;
    }
    setBoardError('');
    setBoardNotice('');
    try {
      const res = await fetch(apiUrl(`/api/v1/staff/call-next/${centreId}`), {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${staffUser?.access_token || ''}`
        }
      });
      const data = await res.json().catch(() => ({}));
      if (res.status === 401) {
        onLogout?.();
        return;
      }
      if (!res.ok) throw new Error(data.detail || 'Call next failed');
      setBoardNotice(
        lang === 'hi'
          ? `टोकन ${data.token_number} को सफलतापूर्वक बुलाया गया (ARRIVED)।`
          : `Token ${data.token_number} called successfully (ARRIVED).`
      );
      loadBoard();
    } catch (e) {
      setBoardError(e.message || 'Call next failed.');
    }
  };

  // One-tap Stage Update (handles offline caching)
  const handleTransition = async (bookingId, toStatus, isManual = false, reason = null) => {
    if (!isOnline) {
      // Save in IndexedDB
      const offlineItem = {
        booking_id: bookingId,
        to_status: toStatus,
        is_manual: isManual || true,
        manual_reason: reason || 'Offline queue advance',
        client_timestamp: new Date().toISOString()
      };
      await addPendingUpdate(offlineItem);
      const items = await getPendingUpdates();
      setPendingSyncCount(items.length);

      // Optimistically update UI
      if (board && board.queue) {
        setBoard({
          ...board,
          queue: board.queue.map((item) =>
            item.booking_id === bookingId ? { ...item, status: toStatus } : item
          )
        });
      }
      return;
    }

    try {
      const res = await fetch(apiUrl(`/api/v1/staff/update-status/${bookingId}`), {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${staffUser?.access_token || ''}`
        },
        body: JSON.stringify({
          to_status: toStatus,
          note: `Advanced by staff operator`,
          is_manual: isManual,
          manual_reason: reason
        })
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        throw new Error(data.detail || `Status update failed (${res.status})`);
      }
      setBoardError('');
      loadBoard();
    } catch (e) {
      setBoardError(e.message || 'Status update failed.');
    }
  };

  // Sync Offline Queue - remove only server-confirmed items; preserve failures for retry.
  const syncOfflineData = async () => {
    const pending = await getPendingUpdates();
    if (pending.length === 0) return;
    if (!centreId) {
      setBoardError(lang === 'hi' ? 'ऑफ़लाइन सिंक के लिए मंडी केंद्र चयन आवश्यक है।' : 'Centre selection is required for offline sync.');
      return;
    }

    setSyncing(true);
    try {
      const res = await fetch(apiUrl('/api/v1/staff/sync-offline'), {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${staffUser?.access_token || ''}`
        },
        body: JSON.stringify({
          centre_id: centreId,
          updates: pending.map((p) => ({
            booking_id: p.booking_id,
            to_status: p.to_status,
            note: p.note,
            manual_reason: p.manual_reason,
            client_timestamp: p.client_timestamp,
          }))
        })
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        throw new Error(data.detail || `Offline sync failed (${res.status})`);
      }

      const syncedIds = new Set((data.synced || []).map((x) => Number(x.booking_id)));
      const confirmedIds = pending
        .filter((p) => syncedIds.has(Number(p.booking_id)))
        .map((p) => p.id)
        .filter((id) => id !== undefined && id !== null);
      if (confirmedIds.length > 0) {
        await removePendingUpdates(confirmedIds);
      }

      const remaining = await getPendingUpdates();
      setPendingSyncCount(remaining.length);

      const errCount = (data.errors || []).length;
      if (errCount > 0) {
        setBoardError(
          lang === 'hi'
            ? `${data.synced?.length || 0} प्रविष्टियां सिंक हुईं, ${errCount} विफल रहीं (पुनः प्रयास हेतु सुरक्षित)।`
            : `${data.synced?.length || 0} synced, ${errCount} failed. Failed items were kept for retry.`
        );
      } else {
        setBoardError('');
      }
      loadBoard();
    } catch (e) {
      console.error('Offline sync failed:', e);
      setBoardError(e.message || 'Offline sync failed. Pending items were preserved for retry.');
    } finally {
      setSyncing(false);
    }
  };

  const loadAuditLogs = async () => {
    try {
      const res = await fetch(apiUrl('/api/v1/staff/audit-log?limit=30'), {
        headers: {
          'Authorization': `Bearer ${staffUser?.access_token || ''}`
        }
      });
      const data = await res.json().catch(() => ([]));
      if (!res.ok) {
        throw new Error(data.detail || `Failed to load audit logs (${res.status})`);
      }
      setAuditLogs(data);
      setBoardError('');
    } catch (e) {
      console.error(e);
      setBoardError(e.message || 'Failed to load audit logs.');
    }
  };

  if (!staffUser) {
    return (
      <div className="max-w-md mx-auto px-4 py-12">
        <div className="bg-white rounded p-6 sm:p-8 border border-[#B8C7AD] shadow-lg space-y-6">
          <div className="text-center space-y-2">
            <div className="w-12 h-12 bg-[#1F5D2E] text-[#E0A526] rounded-full flex items-center justify-center mx-auto shadow-sm">
              <ShieldCheck className="w-7 h-7" />
            </div>
            <h1 className="text-xl font-bold font-serif text-[#1F5D2E]">
              {lang === 'hi' ? 'मंडी स्टाफ / अधिकारी लॉगिन' : 'Staff & Officer Login'}
            </h1>
            <p className="text-xs text-[#5C6558]">
              {lang === 'hi' ? 'कतार संचालन, तौल एवं गुणवत्ता जांच डैशबोर्ड' : 'Mandi queue operations and scale management'}
            </p>
          </div>

          {loginError && (
            <div className="bg-red-50 text-red-800 p-3 rounded text-xs border-l-4 border-red-600">
              {loginError}
            </div>
          )}

          <form onSubmit={handleLogin} className="space-y-4 text-xs">
            <div>
              <label className="block font-bold text-[#1B1F1A] mb-1">
                {lang === 'hi' ? 'यूज़रनेम (Username)' : 'Username'}
              </label>
              <input
                type="text"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                className="w-full bg-[#FAF8F1] border border-[#B8C7AD] rounded p-2.5 font-bold"
                required
              />
            </div>

            <div>
              <label className="block font-bold text-[#1B1F1A] mb-1">
                {lang === 'hi' ? 'पासवर्ड (Password)' : 'Password'}
              </label>
              <input
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="w-full bg-[#FAF8F1] border border-[#B8C7AD] rounded p-2.5 font-bold"
                required
              />
            </div>

            <button
              type="submit"
              disabled={loginLoading}
              className="w-full bg-[#E0A526] hover:bg-[#C8911C] text-[#1B1F1A] font-bold py-3 rounded text-sm shadow-xs flex items-center justify-center gap-2"
            >
              {loginLoading ? (
                <div className="w-4 h-4 border-2 border-[#1B1F1A] border-t-transparent rounded-full animate-spin"></div>
              ) : (
                <>
                  <LogIn className="w-4 h-4" />
                  <span>{lang === 'hi' ? 'प्रवेश करें (Login)' : 'Sign In'}</span>
                </>
              )}
            </button>
          </form>
        </div>
      </div>
    );
  }

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-8 py-6">
      {/* Offline Mode Sync Banner */}
      {(!isOnline || pendingSyncCount > 0) && (
        <div className="mb-4 bg-amber-500 text-[#1B1F1A] px-4 py-3 rounded shadow-md flex flex-wrap justify-between items-center gap-2 text-xs font-bold animate-pulse">
          <div className="flex items-center gap-2">
            <WifiOff className="w-5 h-5" />
            <span>
              {isOnline ? 'ऑनलाइन वापस आ गए!' : 'ऑफलाइन मोड (ऑफ़लाइन कैशिंग सक्रिय)'}: {pendingSyncCount} {lang === 'hi' ? 'प्रविष्टियां सिंक हेतु लंबित' : 'updates pending sync'}
            </span>
          </div>
          {isOnline && (
            <button
              onClick={syncOfflineData}
              disabled={syncing}
              className="bg-[#1F5D2E] text-white hover:bg-[#164522] px-3 py-1 rounded text-xs flex items-center gap-1 shadow-xs"
            >
              <RefreshCw className={`w-3.5 h-3.5 ${syncing ? 'animate-spin' : ''}`} />
              <span>{lang === 'hi' ? 'अभी सिंक करें' : 'Sync Now'}</span>
            </button>
          )}
        </div>
      )}

      {/* Success Notice Banner */}
      {boardNotice && (
        <div className="mb-4 bg-green-50 border-l-4 border-green-600 text-green-800 px-4 py-3 rounded shadow-xs flex justify-between items-center gap-2 text-xs">
          <div className="flex items-center gap-2">
            <Check className="w-4 h-4 text-green-600 flex-shrink-0" />
            <span className="font-semibold">{boardNotice}</span>
          </div>
          <button
            type="button"
            onClick={() => setBoardNotice('')}
            className="font-bold text-green-700 hover:underline"
          >
            Dismiss
          </button>
        </div>
      )}

      {/* Error Banner */}
      {boardError && (
        <div className="mb-4 bg-red-50 border-l-4 border-red-600 text-red-800 px-4 py-3 rounded shadow-xs flex justify-between items-center gap-2 text-xs">
          <div className="flex items-center gap-2">
            <AlertTriangle className="w-4 h-4 text-red-600 flex-shrink-0" />
            <span>{boardError}</span>
          </div>
          <button
            type="button"
            onClick={() => setBoardError('')}
            className="font-bold text-red-700 hover:underline"
          >
            Dismiss
          </button>
        </div>
      )}

      {/* Staff Header */}
      <div className="flex flex-col sm:flex-row justify-between sm:items-center gap-4 bg-[#1F5D2E] text-white rounded p-4 sm:p-6 mb-6 shadow-md">
        <div>
          <div className="flex flex-wrap items-center gap-2 text-xs font-bold text-[#E0A526]">
            <UserCheck className="w-4 h-4" />
            <span>{board?.centre?.name_hi || (lang === 'hi' ? 'मंडी केंद्र' : 'Mandi Centre')}</span>
            {board?.centre?.code && (
              <span className="font-mono bg-[#164522] px-1.5 py-0.5 rounded text-[11px] text-white">
                {board.centre.code}
              </span>
            )}
            {isAdmin && centres.length > 0 && (
              <select
                aria-label="Select Procurement Centre"
                value={selectedCentreId || ''}
                onChange={(e) => setSelectedCentreId(Number(e.target.value))}
                className="bg-[#164522] text-white border border-[#E0A526]/60 rounded px-2 py-0.5 text-[11px] font-medium"
              >
                {centres.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.code} - {c.name_en}
                  </option>
                ))}
              </select>
            )}
          </div>
          <h1 className="text-xl sm:text-2xl font-bold font-serif mt-1">
            {lang === 'hi' ? 'लाइव कतार संचालन बोर्ड' : 'Live Queue Operations Board'}
          </h1>
          <p className="text-xs text-[#EEF4E6]/80 mt-0.5">
            प्रचालक: {staffUser.username} | {board?.centre?.operating_hours}
          </p>
        </div>

        {/* Next Waiting Token & 'Call Next' Button */}
        <div className="flex flex-col sm:flex-row items-stretch sm:items-center gap-3">
          {board?.next_waiting_token && (
            <div className="bg-[#164522] border border-[#2E7D32] rounded px-3.5 py-2 text-xs">
              <div className="text-[10px] uppercase text-[#E0A526] font-bold">
                {lang === 'hi' ? 'अगला प्रतीक्षारत टोकन' : 'Next Waiting Token'}
              </div>
              <div className="font-mono font-black text-sm text-white">
                {board.next_waiting_token.token_number}
              </div>
              <div className="text-[11px] text-[#EEF4E6]/80">
                {board.next_waiting_token.farmer_name} ({board.next_waiting_token.crop})
              </div>
            </div>
          )}
          <button
            onClick={handleCallNext}
            disabled={!board?.next_waiting_token}
            className="bg-[#E0A526] hover:bg-[#C8911C] disabled:opacity-50 disabled:cursor-not-allowed text-[#1B1F1A] font-black text-sm sm:text-base px-6 py-3.5 rounded shadow-lg flex items-center justify-center gap-2 transition-transform active:scale-95"
          >
            <PhoneCall className="w-5 h-5" />
            <span>{lang === 'hi' ? 'अगला टोकन बुलाएं (Call Next)' : 'Call Next Token'}</span>
          </button>
        </div>
      </div>

      {/* Navigation Tabs */}
      <div className="flex border-b border-[#D9E2D2] mb-6 text-xs font-bold">
        <button
          onClick={() => setActiveTab('queue')}
          className={`pb-3 px-4 border-b-2 transition-colors ${activeTab === 'queue' ? 'border-[#1F5D2E] text-[#1F5D2E]' : 'border-transparent text-[#5C6558]'
            }`}
        >
          {lang === 'hi' ? 'लाइव कतार (Live Queue)' : 'Live Queue'}
        </button>
        <button
          onClick={() => { setActiveTab('audit'); loadAuditLogs(); }}
          className={`pb-3 px-4 border-b-2 transition-colors ${activeTab === 'audit' ? 'border-[#1F5D2E] text-[#1F5D2E]' : 'border-transparent text-[#5C6558]'
            }`}
        >
          {lang === 'hi' ? 'ऑडिट लॉग (Audit Log)' : 'Audit Trail'}
        </button>
      </div>

      {activeTab === 'queue' && (
        <div className="space-y-6">
          {/* Metrics summary */}
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
            <div className="bg-white p-3 rounded border border-[#D9E2D2]">
              <span className="text-[#5C6558] block">{lang === 'hi' ? 'कतार में कुल किसान' : 'Waiting in Queue'}</span>
              <span className="text-xl font-bold font-serif text-[#1F5D2E]">{board?.total_waiting || 0}</span>
            </div>
            <div className="bg-white p-3 rounded border border-[#D9E2D2]">
              <span className="text-[#5C6558] block">{lang === 'hi' ? 'औसत सेवा समय (EWMA)' : 'EWMA Service Time'}</span>
              <span className="text-xl font-bold font-mono text-[#E0A526]">{board?.ewma_service_time_minutes || 18.0}m</span>
            </div>
            <div className="bg-white p-3 rounded border border-[#D9E2D2]">
              <span className="text-[#5C6558] block">{lang === 'hi' ? 'आज का कुल उपार्जन' : 'Procured Today'}</span>
              <span className="text-xl font-bold font-serif text-[#1F5D2E]">{board?.metrics?.procured_quintals || 0} Qtl</span>
            </div>
            <div className="bg-white p-3 rounded border border-[#D9E2D2]">
              <span className="text-[#5C6558] block">{lang === 'hi' ? 'आज के बुक स्लॉट' : 'Booked Slots Today'}</span>
              <span className="text-xl font-bold text-[#1B1F1A]">{board?.metrics?.total_booked_today ?? 0} / {board?.metrics?.total_capacity_today ?? 0}</span>
            </div>
          </div>

          {/* Queue Board Table / Cards */}
          <div className="bg-white rounded border border-[#B8C7AD] shadow-xs overflow-hidden">
            <div className="p-3 bg-[#EEF4E6] border-b border-[#B8C7AD] flex justify-between items-center text-xs font-bold text-[#1F5D2E]">
              <span>{lang === 'hi' ? 'कतारबद्ध टोकन एवं त्वरित स्थिति अद्यतन' : 'Queue Tokens & One-Tap Actions'}</span>
              <button
                onClick={loadBoard}
                disabled={loadingBoard}
                className="flex items-center gap-1 text-[#2E7D32] hover:text-[#1F5D2E]"
              >
                <RefreshCw className={`w-3.5 h-3.5 ${loadingBoard ? 'animate-spin' : ''}`} />
                <span>{loadingBoard ? (lang === 'hi' ? 'लोड हो रहा है...' : 'Refreshing...') : 'Refresh'}</span>
              </button>
            </div>

            {(!board?.queue || board.queue.length === 0) ? (
              <div className="p-8 text-center text-xs text-[#5C6558]">
                {lang === 'hi' ? 'वर्तमान में कतार में कोई किसान प्रतीक्षारत नहीं है।' : 'No farmers waiting in queue.'}
              </div>
            ) : (
              <div className="divide-y divide-[#E5ECD9]">
                {board.queue.map((item, idx) => (
                  <div
                    key={item.booking_id}
                    className="p-4 flex flex-col lg:flex-row justify-between lg:items-center gap-3 hover:bg-[#FAF8F1] transition-colors"
                  >
                    {/* Token Info */}
                    <div className="flex items-start gap-3">
                      <div className="w-8 h-8 rounded bg-[#1F5D2E] text-white font-bold text-xs flex items-center justify-center flex-shrink-0">
                        #{idx + 1}
                      </div>
                      <div>
                        <div className="flex items-center gap-2">
                          <span className="font-mono font-black text-sm sm:text-base text-[#1F5D2E]">
                            {item.token_number}
                          </span>
                          <span className={`text-[10px] px-2 py-0.5 rounded font-bold ${item.status === 'ARRIVED' ? 'bg-blue-100 text-blue-800' :
                            item.status === 'WEIGHED' ? 'bg-purple-100 text-purple-800' :
                              item.status === 'QUALITY_CHECK' ? 'bg-amber-100 text-amber-800' :
                                item.status === 'PROCURED' ? 'bg-green-100 text-green-800' :
                                  'bg-gray-100 text-gray-800'
                            }`}>
                            {item.status}
                          </span>
                        </div>
                        <p className="text-xs text-[#1B1F1A] mt-0.5">
                          {item.farmer_name} | <span className="font-semibold">{item.crop}</span> ({item.quantity_quintals} Qtl)
                        </p>
                        <p className="text-[11px] text-[#5C6558]">
                          स्लॉट: {item.slot_time} | आगे टोकन: {item.tokens_ahead} | अनुमानित: ~{item.eta_minutes}m
                        </p>
                      </div>
                    </div>

                    {/* One-Tap Stage Buttons */}
                    <div className="flex flex-wrap items-center gap-1.5 pt-2 lg:pt-0">
                      {item.status === 'BOOKED' && (
                        <button
                          onClick={() => handleTransition(item.booking_id, 'ARRIVED')}
                          className="bg-[#0277BD] hover:bg-[#01579B] text-white text-xs font-bold px-3 py-2 rounded shadow-xs"
                        >
                          गेट आगमन (Arrived)
                        </button>
                      )}
                      {item.status === 'ARRIVED' && (
                        <button
                          onClick={() => handleTransition(item.booking_id, 'WEIGHED')}
                          className="bg-[#7B1FA2] hover:bg-[#4A148C] text-white text-xs font-bold px-3 py-2 rounded shadow-xs"
                        >
                          तौल पूर्ण (Weighed)
                        </button>
                      )}
                      {item.status === 'WEIGHED' && (
                        <button
                          onClick={() => handleTransition(item.booking_id, 'QUALITY_CHECK')}
                          className="bg-[#E65100] hover:bg-[#BF360C] text-white text-xs font-bold px-3 py-2 rounded shadow-xs"
                        >
                          गुणवत्ता पास (Quality Pass)
                        </button>
                      )}
                      {item.status === 'QUALITY_CHECK' && (
                        <button
                          onClick={() => handleTransition(item.booking_id, 'PROCURED')}
                          className="bg-[#2E7D32] hover:bg-[#1B5E20] text-white text-xs font-bold px-3 py-2 rounded shadow-xs"
                        >
                          उपार्जित (Procure)
                        </button>
                      )}
                      {item.status === 'PROCURED' && (
                        <button
                          onClick={() => handleTransition(item.booking_id, 'PAYMENT')}
                          className="bg-[#1B5E20] hover:bg-[#0D3813] text-white text-xs font-bold px-3 py-2 rounded shadow-xs"
                        >
                          भुगतान जारी (Payment Done)
                        </button>
                      )}

                      {/* Manual Status Override Button */}
                      <button
                        onClick={() => {
                          setManualTargetBooking(item);
                          setManualStatus(item.status);
                          setManualModalOpen(true);
                        }}
                        className="text-[11px] text-[#5C6558] hover:text-[#1F5D2E] border border-[#D9E2D2] hover:bg-[#FAF8F1] px-2 py-1.5 rounded"
                      >
                        मैन्युअल प्रविष्टि
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {/* Audit Log Tab */}
      {activeTab === 'audit' && (
        <div className="bg-white rounded border border-[#B8C7AD] p-4 text-xs shadow-xs space-y-3">
          <h3 className="font-bold text-sm text-[#1F5D2E] border-b border-[#D9E2D2] pb-2">
            सिस्टम ऑडिट ट्रेल (Security & State Transitions)
          </h3>
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse gov-table text-[11px]">
              <thead>
                <tr>
                  <th className="py-2 px-3">समय (Timestamp)</th>
                  <th className="py-2 px-3">कार्रवाई (Action)</th>
                  <th className="py-2 px-3">संबद्ध आईडी</th>
                  <th className="py-2 px-3">प्रचालक / यूज़र</th>
                  <th className="py-2 px-3">विवरण (Details)</th>
                </tr>
              </thead>
              <tbody>
                {auditLogs.map((log) => (
                  <tr key={log.id}>
                    <td className="py-2 px-3 font-mono text-[#5C6558]">
                      {new Date(log.timestamp).toLocaleString([], { hour: '2-digit', minute: '2-digit', second: '2-digit', day: '2-digit', month: 'short' })}
                    </td>
                    <td className="py-2 px-3 font-bold text-[#1F5D2E]">
                      {log.action}
                    </td>
                    <td className="py-2 px-3 font-mono">
                      {log.entity_id}
                    </td>
                    <td className="py-2 px-3">
                      {log.user_id}
                    </td>
                    <td className="py-2 px-3 text-[#5C6558] max-w-xs truncate">
                      {log.details}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Manual Entry Modal */}
      {manualModalOpen && manualTargetBooking && (
        <div className="fixed inset-0 bg-black/60 z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-lg p-6 max-w-md w-full shadow-2xl space-y-4 text-xs">
            <h3 className="font-bold text-sm text-[#1F5D2E] border-b pb-2">
              मैन्युअल स्थिति प्रविष्टि ({manualTargetBooking.token_number})
            </h3>
            <p className="text-[#5C6558]">
              प्रत्येक मैन्युअल प्रविष्टि को 'manual' टैग किया जाएगा और ऑडिट लॉग में सहेजा जाएगा।
            </p>

            <div>
              <label className="block font-bold text-[#1B1F1A] mb-1">लक्षित स्थिति (Target Status)</label>
              <select
                value={manualStatus}
                onChange={(e) => setManualStatus(e.target.value)}
                className="w-full bg-[#FAF8F1] border border-[#B8C7AD] rounded p-2 text-xs font-bold"
              >
                {['BOOKED', 'ARRIVED', 'WEIGHED', 'QUALITY_CHECK', 'PROCURED', 'PAYMENT', 'CANCELLED'].map((st) => (
                  <option key={st} value={st}>{st}</option>
                ))}
              </select>
            </div>

            <div>
              <label className="block font-bold text-[#1B1F1A] mb-1">मैन्युअल प्रविष्टि का कारण (Required Reason)</label>
              <textarea
                rows="3"
                value={manualReason}
                onChange={(e) => setManualReason(e.target.value)}
                placeholder="उदा: इंटरनेट विलंब, किसान बिना फोन आया, आदि..."
                className="w-full bg-[#FAF8F1] border border-[#B8C7AD] rounded p-2 text-xs"
                required
              ></textarea>
            </div>

            <div className="flex justify-end gap-2 pt-2 border-t">
              <button
                type="button"
                onClick={() => setManualModalOpen(false)}
                className="px-4 py-2 border rounded font-bold text-[#5C6558]"
              >
                रद्द करें
              </button>
              <button
                type="button"
                onClick={() => {
                  handleTransition(manualTargetBooking.booking_id, manualStatus, true, manualReason);
                  setManualModalOpen(false);
                }}
                className="bg-[#1F5D2E] hover:bg-[#164522] text-white font-bold px-4 py-2 rounded shadow-xs"
              >
                सहेजें एवं लॉग करें
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
