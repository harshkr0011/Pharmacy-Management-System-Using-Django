import React, { useState, useEffect, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { Bot, Send, X, Sparkles, CalendarDays, RotateCcw, Pill } from 'lucide-react';
import api from '../../services/api';
import { useAuth } from '../../context/AuthContext';

const formatInlineText = (line) => {
  const parts = line.split(/(\*\*[^*]+\*\*|`[^`]+`)/g);
  return parts.map((part, idx) => {
    if (part.startsWith('**') && part.endsWith('**')) {
      return (
        <strong key={idx} className="font-bold">
          {part.slice(2, -2)}
        </strong>
      );
    }
    if (part.startsWith('`') && part.endsWith('`')) {
      return (
        <code key={idx} className="px-1 py-0.5 bg-slate-200/70 rounded text-[11px] font-mono">
          {part.slice(1, -1)}
        </code>
      );
    }
    return part;
  });
};

const AiChatbot = () => {
  const { user, role, isAuthenticated } = useAuth();
  const navigate = useNavigate();
  const [isOpen, setIsOpen] = useState(false);
  const [input, setInput] = useState('');
  const [isSending, setIsSending] = useState(false);
  const [providerLabel, setProviderLabel] = useState('PharmaCare Local AI');
  const [messages, setMessages] = useState([]);
  const messagesEndRef = useRef(null);

  const defaultSuggestions =
    role === 'admin'
      ? ['Show expiry & low-stock alerts', "Today's sales summary", 'What is on my calendar?']
      : role === 'staff'
      ? ['Show expiry & low-stock alerts', 'Check Paracetamol 500mg stock', 'What is on my calendar?']
      : ['Medicines for fever & pain', 'Check Dolo 650mg stock', 'Remind me tomorrow for medicine refill'];

  useEffect(() => {
    if (user) {
      setMessages([
        {
          id: 'welcome',
          sender: 'bot',
          text: `Hi **${user.name}**! I'm **PharmaCare AI**. Ask me about medicines, stock & prices, expiry alerts, orders, or ask me to add a reminder to your Calendar.`,
          suggestions: defaultSuggestions,
          cards: [],
        },
      ]);
    } else {
      setMessages([]);
      setIsOpen(false);
    }
  }, [user?.email, user?.role]);

  useEffect(() => {
    const handleOpen = () => setIsOpen(true);
    window.addEventListener('pharmacare:open-chatbot', handleOpen);
    return () => window.removeEventListener('pharmacare:open-chatbot', handleOpen);
  }, []);

  useEffect(() => {
    if (isOpen) {
      messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
    }
  }, [messages, isOpen]);

  if (!isAuthenticated || !user) return null;

  const sendMessage = async (textToSend) => {
    const trimmed = (textToSend ?? input).trim();
    if (!trimmed || isSending) return;

    const userMsg = { id: `u-${Date.now()}`, sender: 'user', text: trimmed };
    setMessages((prev) => [...prev, userMsg]);
    setInput('');
    setIsSending(true);

    try {
      const res = await api.post('/assistant/chat', { message: trimmed });
      if (res.data?.success) {
        if (res.data.provider) setProviderLabel(res.data.provider);
        if (res.data.actionPerformed?.type === 'calendar_event_created') {
          window.dispatchEvent(new Event('pharmacare:calendar-updated'));
        }
        setMessages((prev) => [
          ...prev,
          {
            id: `b-${Date.now()}`,
            sender: 'bot',
            text: res.data.reply,
            cards: res.data.cards || [],
            suggestions: res.data.suggestions || [],
            actionPerformed: res.data.actionPerformed || null,
          },
        ]);
      }
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          id: `err-${Date.now()}`,
          sender: 'bot',
          text: err.response?.data?.message || 'Sorry, I could not process that request right now.',
          cards: [],
          suggestions: defaultSuggestions,
        },
      ]);
    } finally {
      setIsSending(false);
    }
  };

  const handleReset = () => {
    setMessages([
      {
        id: `welcome-${Date.now()}`,
        sender: 'bot',
        text: `Chat cleared! How can I assist you today, **${user.name}**?`,
        suggestions: defaultSuggestions,
        cards: [],
      },
    ]);
  };

  return (
    <div className="fixed bottom-4 right-4 z-40 no-print">
      {isOpen ? (
        <div className="w-[calc(100vw-2rem)] sm:w-96 h-[520px] max-h-[82vh] bg-white rounded-2xl shadow-2xl border border-slate-200 flex flex-col overflow-hidden animate-slide-up">
          {/* Header */}
          <div className="bg-gradient-to-r from-brand-700 to-emerald-600 text-white px-4 py-3 flex items-center justify-between shrink-0">
            <div className="flex items-center gap-2.5">
              <div className="w-8 h-8 rounded-xl bg-white/15 flex items-center justify-center">
                <Bot className="w-5 h-5" />
              </div>
              <div>
                <div className="text-sm font-extrabold leading-tight flex items-center gap-1">
                  PharmaCare AI <Sparkles className="w-3.5 h-3.5 text-amber-300" />
                </div>
                <div className="text-[10px] text-emerald-100 font-medium">{providerLabel}</div>
              </div>
            </div>
            <div className="flex items-center gap-1">
              <button
                type="button"
                onClick={() => {
                  setIsOpen(false);
                  navigate('/calendar');
                }}
                className="p-1.5 hover:bg-white/15 rounded-lg transition-colors"
                title="Open Calendar"
              >
                <CalendarDays className="w-4 h-4" />
              </button>
              <button
                type="button"
                onClick={handleReset}
                className="p-1.5 hover:bg-white/15 rounded-lg transition-colors"
                title="Reset chat"
              >
                <RotateCcw className="w-4 h-4" />
              </button>
              <button
                type="button"
                onClick={() => setIsOpen(false)}
                className="p-1.5 hover:bg-white/15 rounded-lg transition-colors"
                aria-label="Close AI assistant"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
          </div>

          {/* Messages */}
          <div className="flex-1 overflow-y-auto p-3.5 space-y-3 bg-slate-50/70">
            {messages.map((msg) => (
              <div key={msg.id} className={`flex flex-col ${msg.sender === 'user' ? 'items-end' : 'items-start'}`}>
                <div
                  className={`max-w-[88%] rounded-2xl px-3.5 py-2.5 text-xs leading-relaxed shadow-xs ${
                    msg.sender === 'user'
                      ? 'bg-brand-600 text-white rounded-br-sm'
                      : 'bg-white text-slate-700 border border-slate-200 rounded-bl-sm'
                  }`}
                >
                  <div className="space-y-1">
                    {msg.text.split('\n').map((line, i) => (
                      <p key={i}>{formatInlineText(line)}</p>
                    ))}
                  </div>

                  {/* Medicine Result Cards */}
                  {msg.cards && msg.cards.length > 0 && (
                    <div className="mt-2.5 space-y-1.5 pt-2 border-t border-slate-100">
                      {msg.cards.map((card) => (
                        <div
                          key={card.id}
                          className="p-2 bg-slate-50 rounded-xl border border-slate-200 flex items-center justify-between gap-2"
                        >
                          <div className="min-w-0">
                            <div className="font-bold text-slate-900 text-[11px] break-words flex items-center gap-1">
                              <Pill className="w-3 h-3 text-brand-600 shrink-0" />
                              <span>{card.name}</span>
                            </div>
                            <div className="text-[10px] text-slate-500 break-words">{card.medicalUse}</div>
                          </div>
                          <div className="text-right shrink-0">
                            <div className="font-mono font-bold text-brand-700 text-[11px]">₹{card.price?.toFixed(2)}</div>
                            <div
                              className={`text-[9px] font-bold ${
                                card.eligibleStock > 0 ? 'text-emerald-600' : 'text-rose-600'
                              }`}
                            >
                              {card.eligibleStock > 0 ? `${card.eligibleStock} in stock` : 'Out of stock'}
                            </div>
                          </div>
                        </div>
                      ))}
                    </div>
                  )}

                  {msg.actionPerformed?.type === 'calendar_event_created' && (
                    <button
                      type="button"
                      onClick={() => {
                        setIsOpen(false);
                        navigate('/calendar');
                      }}
                      className="mt-2 inline-flex items-center gap-1 px-2.5 py-1 bg-brand-50 hover:bg-brand-100 text-brand-700 rounded-lg text-[11px] font-bold border border-brand-200"
                    >
                      <CalendarDays className="w-3.5 h-3.5" /> View in Calendar
                    </button>
                  )}
                </div>

                {/* Suggestion Chips */}
                {msg.sender === 'bot' && msg.suggestions && msg.suggestions.length > 0 && (
                  <div className="flex flex-wrap gap-1.5 mt-2 max-w-[92%]">
                    {msg.suggestions.map((sug, idx) => (
                      <button
                        key={idx}
                        type="button"
                        onClick={() => sendMessage(sug)}
                        className="px-2.5 py-1 bg-white hover:bg-brand-50 text-brand-700 border border-brand-200 rounded-full text-[10px] font-semibold transition-colors shadow-2xs"
                      >
                        {sug}
                      </button>
                    ))}
                  </div>
                )}
              </div>
            ))}

            {isSending && (
              <div className="flex items-start">
                <div className="bg-white border border-slate-200 rounded-2xl px-3.5 py-2 text-xs text-slate-400">
                  Thinking...
                </div>
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>

          {/* Input */}
          <form
            onSubmit={(e) => {
              e.preventDefault();
              sendMessage();
            }}
            className="p-3 bg-white border-t border-slate-200 flex items-center gap-2 shrink-0"
          >
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask about medicines, alerts, or reminders..."
              className="flex-1 px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl text-xs focus:outline-none focus:ring-2 focus:ring-brand-500 text-slate-900"
            />
            <button
              type="submit"
              disabled={isSending || !input.trim()}
              className="p-2.5 bg-brand-600 hover:bg-brand-700 text-white rounded-xl transition-colors disabled:opacity-50 btn-tactile"
              aria-label="Send message"
            >
              <Send className="w-4 h-4" />
            </button>
          </form>
        </div>
      ) : (
        <button
          type="button"
          onClick={() => setIsOpen(true)}
          className="flex items-center gap-2 px-4 py-3 bg-gradient-to-r from-brand-600 to-emerald-500 hover:from-brand-700 hover:to-emerald-600 text-white rounded-full shadow-lg shadow-brand-500/30 text-xs font-extrabold transition-all btn-tactile"
          aria-label="Open PharmaCare AI Assistant"
        >
          <Bot className="w-5 h-5" />
          <span className="sm:hidden">AI</span>
          <span className="hidden sm:inline">AI Assistant</span>
        </button>
      )}
    </div>
  );
};

export default AiChatbot;
