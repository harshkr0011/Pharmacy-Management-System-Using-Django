import React, { useState, useEffect, useCallback, useMemo } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  CalendarDays,
  ChevronLeft,
  ChevronRight,
  Plus,
  CheckCircle2,
  Circle,
  Trash2,
  Clock,
  AlertTriangle,
  Package,
  ShoppingBag,
  Sparkles,
  ArrowRight,
} from 'lucide-react';
import api from '../../services/api';
import { useAuth } from '../../context/AuthContext';
import Modal from '../../components/common/Modal';
import Badge from '../../components/common/Badge';

const WEEKDAYS = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];

const EVENT_TYPE_OPTIONS = [
  { value: 'reminder', label: 'Reminder' },
  { value: 'refill', label: 'Medicine Refill' },
  { value: 'delivery', label: 'Supplier Delivery' },
  { value: 'audit', label: 'Stock Audit' },
  { value: 'shift', label: 'Staff Shift' },
  { value: 'appointment', label: 'Doctor Appointment' },
  { value: 'general', label: 'General' },
];

const EVENT_STYLE_MAP = {
  expiry_expired: { pill: 'bg-rose-100 text-rose-800 border-rose-200', badge: 'danger', label: 'Expired' },
  expiry_critical: { pill: 'bg-rose-50 text-rose-700 border-rose-200', badge: 'danger', label: 'Critical Expiry' },
  expiry_warning: { pill: 'bg-amber-50 text-amber-800 border-amber-200', badge: 'warning', label: 'Near Expiry' },
  expiry_upcoming: { pill: 'bg-yellow-50 text-yellow-800 border-yellow-200', badge: 'warning', label: 'Upcoming Expiry' },
  purchase: { pill: 'bg-purple-50 text-purple-700 border-purple-200', badge: 'purple', label: 'Purchase Order' },
  sale: { pill: 'bg-emerald-50 text-emerald-700 border-emerald-200', badge: 'success', label: 'Sale' },
  order: { pill: 'bg-emerald-50 text-emerald-700 border-emerald-200', badge: 'success', label: 'My Order' },
  refill: { pill: 'bg-brand-50 text-brand-700 border-brand-200', badge: 'info', label: 'Refill' },
  delivery: { pill: 'bg-indigo-50 text-indigo-700 border-indigo-200', badge: 'purple', label: 'Delivery' },
  audit: { pill: 'bg-orange-50 text-orange-700 border-orange-200', badge: 'warning', label: 'Audit' },
  shift: { pill: 'bg-sky-50 text-sky-700 border-sky-200', badge: 'info', label: 'Shift' },
  appointment: { pill: 'bg-teal-50 text-teal-700 border-teal-200', badge: 'success', label: 'Appointment' },
  reminder: { pill: 'bg-blue-50 text-blue-700 border-blue-200', badge: 'info', label: 'Reminder' },
  general: { pill: 'bg-slate-100 text-slate-700 border-slate-200', badge: 'default', label: 'Event' },
};

const pad2 = (n) => String(n).padStart(2, '0');
const toDateKey = (dateObj) => `${dateObj.getFullYear()}-${pad2(dateObj.getMonth() + 1)}-${pad2(dateObj.getDate())}`;
const toMonthKey = (dateObj) => `${dateObj.getFullYear()}-${pad2(dateObj.getMonth() + 1)}`;

const PharmacyCalendar = () => {
  const { role } = useAuth();
  const navigate = useNavigate();
  const isStaffOrAdmin = role === 'admin' || role === 'staff';
  const todayKey = toDateKey(new Date());

  const getEventTargetPath = (ev) => {
    if (ev.category === 'expiry' && ev.medicineId && isStaffOrAdmin) {
      const basePath = role === 'admin' ? '/admin/inventory' : '/staff/inventory';
      const params = new URLSearchParams({ medicineId: ev.medicineId });
      if (ev.batchNumber) params.set('batchNumber', ev.batchNumber);
      return `${basePath}?${params.toString()}`;
    }
    if (ev.category === 'purchase' && role === 'admin') {
      return '/admin/purchases';
    }
    if (ev.category === 'sales') {
      return role === 'customer' ? '/my-orders' : '/admin/sales';
    }
    return null;
  };

  const [currentMonthDate, setCurrentMonthDate] = useState(() => {
    const d = new Date();
    return new Date(d.getFullYear(), d.getMonth(), 1);
  });
  const [selectedDate, setSelectedDate] = useState(todayKey);
  const [events, setEvents] = useState([]);
  const [summary, setSummary] = useState({ total: 0, customCount: 0, expiryCount: 0, purchaseCount: 0, salesCount: 0 });
  const [activeFilter, setActiveFilter] = useState('all');
  const [isLoading, setIsLoading] = useState(true);
  const [feedback, setFeedback] = useState({ type: '', text: '' });
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [formData, setFormData] = useState({
    title: '',
    date: todayKey,
    time: '',
    eventType: 'reminder',
    priority: 'normal',
    visibility: 'personal',
    description: '',
  });

  const monthKey = toMonthKey(currentMonthDate);

  const loadEvents = useCallback(async () => {
    try {
      setIsLoading(true);
      const res = await api.get(`/calendar/events?month=${monthKey}`);
      if (res.data?.success) {
        setEvents(res.data.events || []);
        setSummary(res.data.summary || {});
      }
    } catch (err) {
      setFeedback({ type: 'error', text: err.response?.data?.message || 'Failed to load calendar events.' });
    } finally {
      setIsLoading(false);
    }
  }, [monthKey]);

  useEffect(() => {
    loadEvents();
  }, [loadEvents]);

  useEffect(() => {
    const handleRefresh = () => loadEvents();
    window.addEventListener('pharmacare:calendar-updated', handleRefresh);
    return () => window.removeEventListener('pharmacare:calendar-updated', handleRefresh);
  }, [loadEvents]);

  const filteredEvents = useMemo(() => {
    if (activeFilter === 'all') return events;
    return events.filter((ev) => ev.category === activeFilter);
  }, [events, activeFilter]);

  const eventsByDate = useMemo(() => {
    const map = {};
    for (const ev of filteredEvents) {
      if (!map[ev.date]) map[ev.date] = [];
      map[ev.date].push(ev);
    }
    return map;
  }, [filteredEvents]);

  const calendarCells = useMemo(() => {
    const year = currentMonthDate.getFullYear();
    const month = currentMonthDate.getMonth();
    const firstWeekday = new Date(year, month, 1).getDay();
    const daysInMonth = new Date(year, month + 1, 0).getDate();
    const cells = [];

    for (let i = 0; i < firstWeekday; i += 1) {
      cells.push(null);
    }
    for (let day = 1; day <= daysInMonth; day += 1) {
      const dateKey = `${year}-${pad2(month + 1)}-${pad2(day)}`;
      cells.push({ day, dateKey });
    }
    return cells;
  }, [currentMonthDate]);

  const selectedDayEvents = eventsByDate[selectedDate] || [];

  const handleShiftMonth = (delta) => {
    setCurrentMonthDate((prev) => new Date(prev.getFullYear(), prev.getMonth() + delta, 1));
  };

  const handleGoToday = () => {
    const now = new Date();
    setCurrentMonthDate(new Date(now.getFullYear(), now.getMonth(), 1));
    setSelectedDate(toDateKey(now));
  };

  const handleOpenAddModal = (dateStr = selectedDate) => {
    setFormData({
      title: '',
      date: dateStr,
      time: '',
      eventType: role === 'customer' ? 'refill' : 'reminder',
      priority: 'normal',
      visibility: 'personal',
      description: '',
    });
    setIsModalOpen(true);
  };

  const handleCreateEvent = async (e) => {
    e.preventDefault();
    try {
      const res = await api.post('/calendar/events', formData);
      if (res.data?.success) {
        setFeedback({ type: 'success', text: `Scheduled "${res.data.event.title}" on ${res.data.event.date}.` });
        setSelectedDate(res.data.event.date);
        setIsModalOpen(false);
        loadEvents();
      }
    } catch (err) {
      setFeedback({ type: 'error', text: err.response?.data?.message || 'Failed to save calendar event.' });
    }
  };

  const handleToggleComplete = async (ev) => {
    if (ev.source !== 'custom') return;
    try {
      const res = await api.patch(`/calendar/events/${ev.id}`, { isCompleted: !ev.isCompleted });
      if (res.data?.success) {
        loadEvents();
      }
    } catch (err) {
      setFeedback({ type: 'error', text: err.response?.data?.message || 'Could not update event.' });
    }
  };

  const handleDeleteEvent = async (ev) => {
    if (ev.source !== 'custom') return;
    try {
      const res = await api.delete(`/calendar/events/${ev.id}`);
      if (res.data?.success) {
        setFeedback({ type: 'success', text: 'Event removed from calendar.' });
        loadEvents();
      }
    } catch (err) {
      setFeedback({ type: 'error', text: err.response?.data?.message || 'Could not delete event.' });
    }
  };

  const filterChips = [
    { id: 'all', label: `All (${summary.total || 0})` },
    { id: 'custom', label: `Reminders (${summary.customCount || 0})` },
    ...(isStaffOrAdmin ? [{ id: 'expiry', label: `Expiries (${summary.expiryCount || 0})` }] : []),
    ...(role === 'admin' ? [{ id: 'purchase', label: `Purchases (${summary.purchaseCount || 0})` }] : []),
    { id: 'sales', label: `${role === 'customer' ? 'My Orders' : 'Sales'} (${summary.salesCount || 0})` },
  ];

  const monthLabel = currentMonthDate.toLocaleDateString('en-IN', { month: 'long', year: 'numeric' });

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold text-slate-900 tracking-tight flex items-center gap-2">
            <CalendarDays className="w-6 h-6 text-brand-600" />
            Pharmacy Calendar &amp; Reminders
          </h1>
          <p className="text-sm text-slate-500 font-medium">
            {isStaffOrAdmin
              ? 'Track batch expiry dates, purchase orders, sales activity, staff shifts, and stock audit reminders'
              : 'Schedule medicine refill reminders, doctor visits, and track your order dates'}
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={() => window.dispatchEvent(new Event('pharmacare:open-chatbot'))}
            className="flex-1 sm:flex-none justify-center px-3.5 py-2.5 bg-slate-100 hover:bg-slate-200 text-slate-700 rounded-xl text-xs font-bold transition-colors flex items-center gap-1.5 btn-tactile"
          >
            <Sparkles className="w-4 h-4 text-amber-500 shrink-0" />
            <span>Ask AI to Schedule</span>
          </button>
          <button
            type="button"
            onClick={() => handleOpenAddModal(selectedDate)}
            className="flex-1 sm:flex-none justify-center px-4 py-2.5 bg-brand-600 hover:bg-brand-700 text-white rounded-xl text-xs font-bold transition-colors shadow-sm flex items-center gap-1.5 btn-tactile"
          >
            <Plus className="w-4 h-4 shrink-0" />
            <span>New Event</span>
          </button>
        </div>
      </div>

      {feedback.text && (
        <div
          className={`p-3 rounded-xl text-xs font-medium flex items-center justify-between ${
            feedback.type === 'success'
              ? 'bg-emerald-50 text-emerald-800 border border-emerald-200'
              : 'bg-rose-50 text-rose-800 border border-rose-200'
          }`}
        >
          <span>{feedback.text}</span>
          <button onClick={() => setFeedback({ type: '', text: '' })} className="font-bold ml-2">
            &times;
          </button>
        </div>
      )}

      {/* Filter Bar */}
      <div className="flex flex-wrap items-center justify-between gap-3 bg-white p-3.5 rounded-2xl border border-slate-200/80 shadow-sm">
        <div className="flex flex-wrap items-center gap-1.5">
          {filterChips.map((chip) => (
            <button
              key={chip.id}
              type="button"
              onClick={() => setActiveFilter(chip.id)}
              className={`px-3 py-1.5 rounded-xl text-xs font-bold transition-all btn-tactile ${
                activeFilter === chip.id
                  ? 'bg-brand-600 text-white shadow-xs'
                  : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
              }`}
            >
              {chip.label}
            </button>
          ))}
        </div>

        <div className="flex flex-wrap items-center justify-between sm:justify-end gap-2 w-full sm:w-auto">
          <button
            type="button"
            onClick={() => handleShiftMonth(-1)}
            className="p-2 rounded-xl border border-slate-200 text-slate-600 hover:bg-slate-50 btn-tactile"
            aria-label="Previous month"
          >
            <ChevronLeft className="w-4 h-4" />
          </button>
          <span className="text-sm font-extrabold text-slate-900 min-w-[120px] sm:min-w-[140px] text-center">
            {monthLabel}
          </span>
          <button
            type="button"
            onClick={() => handleShiftMonth(1)}
            className="p-2 rounded-xl border border-slate-200 text-slate-600 hover:bg-slate-50 btn-tactile"
            aria-label="Next month"
          >
            <ChevronRight className="w-4 h-4" />
          </button>
          <button
            type="button"
            onClick={handleGoToday}
            className="px-3 py-1.5 rounded-xl border border-slate-200 text-xs font-bold text-slate-700 hover:bg-slate-50 btn-tactile"
          >
            Today
          </button>
        </div>
      </div>

      {/* Main Layout: Monthly Grid + Day Agenda */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Calendar Grid */}
        <div className="lg:col-span-8 bg-white rounded-2xl border border-slate-200/80 shadow-sm overflow-hidden">
          <div className="grid grid-cols-7 bg-slate-50 border-b border-slate-200 text-center text-[11px] font-bold uppercase tracking-wider text-slate-500">
            {WEEKDAYS.map((day) => (
              <div key={day} className="py-2.5">
                {day}
              </div>
            ))}
          </div>

          <div className="grid grid-cols-7 divide-x divide-y divide-slate-100">
            {calendarCells.map((cell, idx) => {
              if (!cell) {
                return <div key={`empty-${idx}`} className="min-h-[60px] sm:min-h-[104px] bg-slate-50/40" />;
              }
              const dayEvents = eventsByDate[cell.dateKey] || [];
              const isToday = cell.dateKey === todayKey;
              const isSelected = cell.dateKey === selectedDate;

              return (
                <button
                  key={cell.dateKey}
                  type="button"
                  onClick={() => setSelectedDate(cell.dateKey)}
                  className={`min-h-[60px] sm:min-h-[104px] p-1 sm:p-2 text-left flex flex-col justify-between transition-colors min-w-0 ${
                    isSelected
                      ? 'bg-brand-50/60 ring-2 ring-inset ring-brand-500'
                      : 'hover:bg-slate-50/90'
                  }`}
                >
                  <div className="flex items-center justify-between w-full">
                    <span
                      className={`w-6 h-6 rounded-full text-xs font-bold flex items-center justify-center ${
                        isToday
                          ? 'bg-brand-600 text-white shadow-xs'
                          : isSelected
                          ? 'text-brand-700'
                          : 'text-slate-700'
                      }`}
                    >
                      {cell.day}
                    </span>
                    {dayEvents.length > 0 && (
                      <span className="text-[10px] font-bold text-slate-500 bg-slate-100 px-1.5 rounded-full">
                        {dayEvents.length}
                      </span>
                    )}
                  </div>

                  {/* Mobile compact dots */}
                  {dayEvents.length > 0 && (
                    <div className="flex sm:hidden flex-wrap gap-1 mt-1">
                      {dayEvents.slice(0, 3).map((ev) => (
                        <span
                          key={ev.id}
                          className={`w-2 h-2 rounded-full ${
                            ev.category === 'expiry'
                              ? 'bg-rose-500'
                              : ev.category === 'purchase'
                              ? 'bg-purple-500'
                              : ev.category === 'sales'
                              ? 'bg-emerald-500'
                              : 'bg-brand-600'
                          }`}
                        />
                      ))}
                    </div>
                  )}

                  {/* Tablet/Desktop event pills */}
                  <div className="hidden sm:block space-y-1 mt-1 w-full">
                    {dayEvents.slice(0, 2).map((ev) => {
                      const style = EVENT_STYLE_MAP[ev.eventType] || EVENT_STYLE_MAP.general;
                      return (
                        <div
                          key={ev.id}
                          className={`px-1.5 py-0.5 rounded border text-[10px] font-semibold truncate ${style.pill} ${
                            ev.isCompleted ? 'line-through opacity-60' : ''
                          }`}
                          title={ev.title}
                        >
                          {ev.title}
                        </div>
                      );
                    })}
                    {dayEvents.length > 2 && (
                      <div className="text-[10px] font-bold text-brand-600 px-1">
                        +{dayEvents.length - 2} more
                      </div>
                    )}
                  </div>
                </button>
              );
            })}
          </div>
        </div>

        {/* Selected Day Agenda */}
        <div className="lg:col-span-4 bg-white rounded-2xl border border-slate-200/80 shadow-sm p-4 sm:p-5 flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between pb-3 border-b border-slate-100 mb-4">
              <div>
                <h2 className="text-base font-extrabold text-slate-900">
                  {new Date(`${selectedDate}T00:00:00`).toLocaleDateString('en-IN', {
                    weekday: 'short',
                    day: 'numeric',
                    month: 'short',
                    year: 'numeric',
                  })}
                </h2>
                <p className="text-xs text-slate-500">
                  {selectedDayEvents.length} scheduled item{selectedDayEvents.length === 1 ? '' : 's'}
                </p>
              </div>
              <button
                type="button"
                onClick={() => handleOpenAddModal(selectedDate)}
                className="p-2 rounded-xl bg-brand-50 text-brand-700 hover:bg-brand-100 transition-colors btn-tactile"
                title="Add event on this date"
              >
                <Plus className="w-4 h-4" />
              </button>
            </div>

            {isLoading ? (
              <div className="py-10 text-center text-xs text-slate-400">Loading calendar events...</div>
            ) : selectedDayEvents.length === 0 ? (
              <div className="py-10 text-center space-y-2">
                <CalendarDays className="w-8 h-8 text-slate-300 mx-auto" />
                <p className="text-xs text-slate-500 font-medium">No events scheduled for this day.</p>
                <button
                  type="button"
                  onClick={() => handleOpenAddModal(selectedDate)}
                  className="text-xs font-bold text-brand-600 hover:underline"
                >
                  + Add a reminder or task
                </button>
              </div>
            ) : (
              <div className="space-y-3 max-h-[460px] overflow-y-auto pr-1">
                {selectedDayEvents.map((ev) => {
                  const style = EVENT_STYLE_MAP[ev.eventType] || EVENT_STYLE_MAP.general;
                  const isCustom = ev.source === 'custom';
                  const targetPath = getEventTargetPath(ev);

                  return (
                    <div
                      key={ev.id}
                      onClick={() => {
                        if (targetPath) navigate(targetPath);
                      }}
                      className={`p-3 rounded-xl border transition-all ${
                        ev.isCompleted
                          ? 'bg-slate-50 border-slate-200 opacity-75'
                          : 'bg-white border-slate-200/90 shadow-xs'
                      } ${targetPath ? 'cursor-pointer hover:border-brand-400 hover:shadow-sm' : ''}`}
                    >
                      <div className="flex items-start justify-between gap-2">
                        <div className="flex items-start gap-2 min-w-0">
                          {isCustom ? (
                            <button
                              type="button"
                              onClick={(e) => {
                                e.stopPropagation();
                                handleToggleComplete(ev);
                              }}
                              className="mt-0.5 text-brand-600 hover:text-brand-700 shrink-0"
                              title={ev.isCompleted ? 'Mark incomplete' : 'Mark completed'}
                            >
                              {ev.isCompleted ? (
                                <CheckCircle2 className="w-4 h-4 text-emerald-600" />
                              ) : (
                                <Circle className="w-4 h-4 text-slate-400" />
                              )}
                            </button>
                          ) : ev.category === 'expiry' ? (
                            <AlertTriangle className="w-4 h-4 text-rose-500 mt-0.5 shrink-0" />
                          ) : ev.category === 'purchase' ? (
                            <Package className="w-4 h-4 text-purple-600 mt-0.5 shrink-0" />
                          ) : (
                            <ShoppingBag className="w-4 h-4 text-emerald-600 mt-0.5 shrink-0" />
                          )}

                          <div className="min-w-0">
                            <p
                              className={`text-xs font-bold text-slate-900 ${
                                ev.isCompleted ? 'line-through text-slate-500' : ''
                              }`}
                            >
                              {ev.title}
                            </p>
                            {ev.description && (
                              <p
                                className={`text-[11px] mt-0.5 leading-relaxed ${
                                  targetPath ? 'text-brand-700 font-semibold underline decoration-brand-300' : 'text-slate-500'
                                }`}
                              >
                                {ev.description}
                              </p>
                            )}
                          </div>
                        </div>

                        {isCustom && (
                          <button
                            type="button"
                            onClick={(e) => {
                              e.stopPropagation();
                              handleDeleteEvent(ev);
                            }}
                            className="p-1 text-slate-400 hover:text-rose-600 rounded-lg transition-colors shrink-0"
                            title="Delete event"
                          >
                            <Trash2 className="w-3.5 h-3.5" />
                          </button>
                        )}
                      </div>

                      <div className="mt-2 flex flex-wrap items-center gap-1.5">
                        <Badge variant={style.badge} size="sm">
                          {style.label}
                        </Badge>
                        {ev.time && (
                          <span className="inline-flex items-center gap-1 text-[10px] font-semibold text-slate-500">
                            <Clock className="w-3 h-3" /> {ev.time}
                          </span>
                        )}
                        {ev.visibility === 'team' && (
                          <Badge variant="purple" size="sm">
                            Team
                          </Badge>
                        )}
                        {targetPath && (
                          <span className="inline-flex items-center gap-1 text-[11px] font-bold text-brand-600 ml-auto">
                            {ev.category === 'expiry' ? 'Go to Stock' : 'View'} <ArrowRight className="w-3 h-3" />
                          </span>
                        )}
                        {ev.createdBy?.name && (
                          <span className="text-[10px] text-slate-400 ml-auto">By {ev.createdBy.name}</span>
                        )}
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Add Event Modal */}
      <Modal
        isOpen={isModalOpen}
        onClose={() => setIsModalOpen(false)}
        title="Schedule Calendar Event"
        maxWidth="max-w-md"
      >
        <form onSubmit={handleCreateEvent} className="space-y-3.5 text-xs">
          <div>
            <label className="block font-semibold text-slate-700 uppercase tracking-wider mb-1">Title *</label>
            <input
              type="text"
              required
              value={formData.title}
              onChange={(e) => setFormData({ ...formData, title: e.target.value })}
              placeholder={role === 'customer' ? 'e.g. Monthly Vitamin Refill' : 'e.g. Check Critical Expiry Shelf'}
              className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-brand-500 text-slate-900"
            />
          </div>

          <div className="grid grid-cols-1 xs:grid-cols-2 gap-3">
            <div>
              <label className="block font-semibold text-slate-700 uppercase tracking-wider mb-1">Date *</label>
              <input
                type="date"
                required
                value={formData.date}
                onChange={(e) => setFormData({ ...formData, date: e.target.value })}
                className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-brand-500 text-slate-900"
              />
            </div>
            <div>
              <label className="block font-semibold text-slate-700 uppercase tracking-wider mb-1">Time</label>
              <input
                type="time"
                value={formData.time}
                onChange={(e) => setFormData({ ...formData, time: e.target.value })}
                className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-brand-500 text-slate-900"
              />
            </div>
          </div>

          <div className="grid grid-cols-1 xs:grid-cols-2 gap-3">
            <div>
              <label className="block font-semibold text-slate-700 uppercase tracking-wider mb-1">Event Type</label>
              <select
                value={formData.eventType}
                onChange={(e) => setFormData({ ...formData, eventType: e.target.value })}
                className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-brand-500 text-slate-900 font-semibold"
              >
                {EVENT_TYPE_OPTIONS.map((opt) => (
                  <option key={opt.value} value={opt.value}>
                    {opt.label}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block font-semibold text-slate-700 uppercase tracking-wider mb-1">Priority</label>
              <select
                value={formData.priority}
                onChange={(e) => setFormData({ ...formData, priority: e.target.value })}
                className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-brand-500 text-slate-900 font-semibold"
              >
                <option value="low">Low</option>
                <option value="normal">Normal</option>
                <option value="high">High</option>
              </select>
            </div>
          </div>

          {isStaffOrAdmin && (
            <div>
              <label className="block font-semibold text-slate-700 uppercase tracking-wider mb-1">Visibility</label>
              <select
                value={formData.visibility}
                onChange={(e) => setFormData({ ...formData, visibility: e.target.value })}
                className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-brand-500 text-slate-900 font-semibold"
              >
                <option value="personal">Personal (Only Me)</option>
                <option value="team">Team (Harsh &amp; Dheeraj)</option>
              </select>
            </div>
          )}

          <div>
            <label className="block font-semibold text-slate-700 uppercase tracking-wider mb-1">Notes</label>
            <textarea
              rows={3}
              value={formData.description}
              onChange={(e) => setFormData({ ...formData, description: e.target.value })}
              placeholder="Optional details..."
              className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-brand-500 text-slate-900"
            />
          </div>

          <div className="flex flex-col-reverse sm:flex-row justify-end gap-2 pt-3 border-t border-slate-100">
            <button
              type="button"
              onClick={() => setIsModalOpen(false)}
              className="px-4 py-2.5 border border-slate-200 text-slate-600 rounded-xl hover:bg-slate-50 font-semibold btn-tactile"
            >
              Cancel
            </button>
            <button
              type="submit"
              className="px-5 py-2.5 bg-brand-600 text-white rounded-xl hover:bg-brand-700 font-bold shadow-sm btn-tactile"
            >
              Save Event
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
};

export default PharmacyCalendar;
