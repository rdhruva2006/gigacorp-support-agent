import { MessageCircle, Globe, RotateCcw, Clock } from 'lucide-react';

const SUGGESTIONS = [
  { text: 'Do you ship internationally?', icon: Globe },
  { text: "What's your return policy?", icon: RotateCcw },
  { text: 'What are your business hours?', icon: Clock },
];

export default function EmptyState({ onSuggestionClick }) {
  return (
    <div className="flex flex-col items-center justify-center py-16 px-4 message-enter">
      {/* Icon */}
      <div className="mb-6 flex h-16 w-16 items-center justify-center rounded-2xl bg-brand-light">
        <MessageCircle size={32} className="text-brand" strokeWidth={1.5} />
      </div>

      {/* Heading */}
      <h2 className="mb-2 text-2xl font-bold text-ink text-center">
        Welcome to GigaCorp Support
      </h2>

      {/* Subtext */}
      <p className="mb-8 max-w-md text-center text-[15px] leading-relaxed text-muted">
        Hi! I&apos;m here to help with shipping, returns, hours, or service tiers.
        What can I help you with today?
      </p>

      {/* Suggestion chips */}
      <div className="flex flex-col sm:flex-row flex-wrap items-center justify-center gap-3 w-full max-w-lg">
        {SUGGESTIONS.map(({ text, icon: Icon }) => (
          <button
            key={text}
            onClick={() => onSuggestionClick(text)}
            className="flex items-center gap-2.5 rounded-xl border border-gray-200 bg-white px-4 py-3 text-sm font-medium text-ink shadow-sm transition-all duration-200 hover:border-brand hover:bg-brand-light hover:shadow-md active:scale-[0.98] w-full sm:w-auto"
          >
            <Icon size={16} className="text-brand flex-shrink-0" />
            <span>{text}</span>
          </button>
        ))}
      </div>
    </div>
  );
}
