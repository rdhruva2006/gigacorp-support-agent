import { useState, useEffect, useCallback, useRef } from 'react';
import { Menu, X, AlertCircle, RefreshCw } from 'lucide-react';
import Sidebar from './components/Sidebar.jsx';
import ChatWindow from './components/ChatWindow.jsx';
import ChatInput from './components/ChatInput.jsx';
import { sendMessage, createSession, healthCheck } from './lib/api.js';

function formatTimestamp() {
  return new Date().toLocaleTimeString('en-US', {
    hour: 'numeric',
    minute: '2-digit',
    hour12: true,
  });
}

export default function App() {
  const [messages, setMessages] = useState([]);
  const [threadId, setThreadId] = useState(null);
  const [isLoading, setIsLoading] = useState(false);
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [backendError, setBackendError] = useState(null);
  const [isRetrying, setIsRetrying] = useState(false);
  const initRef = useRef(false);

  /* ── Initialize session on mount ─────────────────────────── */
  const initSession = useCallback(async () => {
    const stored = sessionStorage.getItem('gigacorp_thread_id');
    if (stored) {
      setThreadId(stored);
      // Verify backend is reachable
      const health = await healthCheck();
      if (health.error) {
        setBackendError(health.error);
      } else {
        setBackendError(null);
      }
      return;
    }

    const result = await createSession();
    if (result.error) {
      setBackendError(result.error);
    } else {
      setThreadId(result.thread_id);
      sessionStorage.setItem('gigacorp_thread_id', result.thread_id);
      setBackendError(null);
    }
  }, []);

  useEffect(() => {
    if (!initRef.current) {
      initRef.current = true;
      initSession();
    }
  }, [initSession]);

  /* ── Retry connection ────────────────────────────────────── */
  const handleRetry = async () => {
    setIsRetrying(true);
    const health = await healthCheck();
    if (health.error) {
      setBackendError(health.error);
    } else {
      setBackendError(null);
      if (!threadId) {
        const result = await createSession();
        if (!result.error) {
          setThreadId(result.thread_id);
          sessionStorage.setItem('gigacorp_thread_id', result.thread_id);
        }
      }
    }
    setIsRetrying(false);
  };

  /* ── Send a message ──────────────────────────────────────── */
  const handleSendMessage = useCallback(
    async (text) => {
      if (!text.trim() || isLoading) return;

      const userMessage = {
        role: 'user',
        content: text.trim(),
        sources: [],
        timestamp: formatTimestamp(),
      };

      setMessages((prev) => [...prev, userMessage]);
      setIsLoading(true);
      setBackendError(null);

      const result = await sendMessage(threadId, text.trim());

      if (result.error) {
        const errorMessage = {
          role: 'assistant',
          content: `⚠️ I'm having trouble connecting to the server. Please try again in a moment.\n\n*Error: ${result.error}*`,
          sources: [],
          timestamp: formatTimestamp(),
        };
        setMessages((prev) => [...prev, errorMessage]);
        setBackendError(result.error);
      } else {
        // Update threadId if returned (in case of first message)
        if (result.thread_id && result.thread_id !== threadId) {
          setThreadId(result.thread_id);
          sessionStorage.setItem('gigacorp_thread_id', result.thread_id);
        }

        const agentMessage = {
          role: 'assistant',
          content: result.answer,
          sources: result.sources || [],
          timestamp: formatTimestamp(),
        };
        setMessages((prev) => [...prev, agentMessage]);
      }

      setIsLoading(false);
    },
    [threadId, isLoading]
  );

  /* ── Start new conversation ──────────────────────────────── */
  const handleNewConversation = useCallback(async () => {
    setMessages([]);
    setIsLoading(false);
    setBackendError(null);

    const result = await createSession();
    if (result.error) {
      setBackendError(result.error);
    } else {
      setThreadId(result.thread_id);
      sessionStorage.setItem('gigacorp_thread_id', result.thread_id);
    }

    setSidebarOpen(false);
  }, []);

  /* ── Suggestion click handler ────────────────────────────── */
  const handleSuggestionClick = useCallback(
    (text) => {
      handleSendMessage(text);
    },
    [handleSendMessage]
  );

  return (
    <div className="flex h-screen w-screen overflow-hidden bg-surface">
      {/* Sidebar */}
      <Sidebar
        onNewConversation={handleNewConversation}
        onClose={() => setSidebarOpen(false)}
        isOpen={sidebarOpen}
      />

      {/* Main Panel */}
      <div className="flex flex-1 flex-col min-w-0">
        {/* ── Sticky Header ───────────────────────────────────── */}
        <header className="sticky top-0 z-20 flex items-center justify-between border-b border-gray-100 bg-white/80 backdrop-blur-lg px-4 py-3 lg:px-6">
          <div className="flex items-center gap-3">
            {/* Mobile hamburger */}
            <button
              onClick={() => setSidebarOpen(true)}
              className="lg:hidden rounded-lg p-2 text-muted hover:bg-gray-100 hover:text-ink transition-all duration-200"
              aria-label="Open sidebar"
            >
              <Menu size={20} />
            </button>

            <div>
              <h1 className="text-lg font-semibold text-ink leading-tight">
                GigaCorp Customer Support
              </h1>
              <div className="flex items-center gap-1.5 mt-0.5">
                <span className="relative flex h-2 w-2">
                  <span className="online-pulse absolute inline-flex h-full w-full rounded-full bg-success opacity-75"></span>
                  <span className="relative inline-flex h-2 w-2 rounded-full bg-success"></span>
                </span>
                <span className="text-xs text-success font-medium">Agent Online</span>
              </div>
            </div>
          </div>
        </header>

        {/* ── Backend Error Banner ────────────────────────────── */}
        {backendError && (
          <div className="mx-4 mt-3 lg:mx-6 flex items-center gap-3 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700 message-enter">
            <AlertCircle size={18} className="flex-shrink-0" />
            <p className="flex-1 min-w-0">
              <span className="font-medium">Connection issue:</span>{' '}
              <span className="text-red-600">{backendError}</span>
            </p>
            <button
              onClick={handleRetry}
              disabled={isRetrying}
              className="flex items-center gap-1.5 rounded-lg bg-red-100 px-3 py-1.5 text-xs font-medium text-red-700 hover:bg-red-200 transition-all duration-200 disabled:opacity-50"
            >
              <RefreshCw size={14} className={isRetrying ? 'animate-spin' : ''} />
              Retry
            </button>
          </div>
        )}

        {/* ── Chat Area ───────────────────────────────────────── */}
        <ChatWindow
          messages={messages}
          isLoading={isLoading}
          onSuggestionClick={handleSuggestionClick}
        />

        {/* ── Sticky Input ────────────────────────────────────── */}
        <div className="sticky bottom-0 border-t border-gray-100 bg-white/80 backdrop-blur-lg px-4 py-3 lg:px-6">
          <div className="mx-auto max-w-3xl">
            <ChatInput onSend={handleSendMessage} disabled={isLoading} />
            <p className="mt-2 text-center text-[11px] text-muted/60">
              GigaCorp AI may make mistakes. Verify important information.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
