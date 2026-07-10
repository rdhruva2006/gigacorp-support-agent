import { useState, useRef, useEffect } from 'react';
import { Send } from 'lucide-react';

export default function ChatInput({ onSend, disabled }) {
  const [input, setInput] = useState('');
  const textareaRef = useRef(null);

  const canSend = input.trim().length > 0 && !disabled;

  // Auto-resize textarea
  useEffect(() => {
    const textarea = textareaRef.current;
    if (textarea) {
      textarea.style.height = 'auto';
      textarea.style.height = Math.min(textarea.scrollHeight, 120) + 'px';
    }
  }, [input]);

  const handleSend = () => {
    if (!canSend) return;
    onSend(input);
    setInput('');
    // Reset textarea height after clearing
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  return (
    <div
      className={`flex items-end gap-2 rounded-2xl border bg-white px-4 py-2.5 transition-all duration-200 ${
        disabled
          ? 'border-gray-100 opacity-70'
          : 'border-gray-200 focus-within:ring-2 focus-within:ring-brand/30 focus-within:border-brand'
      }`}
    >
      <textarea
        ref={textareaRef}
        value={input}
        onChange={(e) => setInput(e.target.value)}
        onKeyDown={handleKeyDown}
        placeholder="Type your question..."
        disabled={disabled}
        rows={1}
        className="flex-1 resize-none bg-transparent text-[15px] text-ink placeholder:text-muted/50 focus:outline-none disabled:cursor-not-allowed min-h-[24px] max-h-[120px] py-0.5 leading-relaxed"
      />
      <button
        onClick={handleSend}
        disabled={!canSend}
        aria-label="Send message"
        className={`flex h-9 w-9 flex-shrink-0 items-center justify-center rounded-xl transition-all duration-200 ${
          canSend
            ? 'bg-brand text-white shadow-sm hover:bg-brand-dark hover:shadow-md active:scale-95'
            : 'bg-gray-100 text-gray-300 cursor-not-allowed'
        }`}
      >
        <Send size={16} className={canSend ? '' : ''} />
      </button>
    </div>
  );
}
