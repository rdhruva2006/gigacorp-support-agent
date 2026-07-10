import ReactMarkdown from 'react-markdown';
import SourceChip from './SourceChip.jsx';

export default function MessageBubble({ message }) {
  const { role, content, sources, timestamp } = message;
  const isUser = role === 'user';

  return (
    <div
      className={`message-enter flex ${isUser ? 'justify-end' : 'justify-start'}`}
    >
      <div className={`max-w-[80%] ${isUser ? 'items-end' : 'items-start'} flex flex-col`}>
        {/* Bubble */}
        <div
          className={`
            px-4 py-3 text-[15px] leading-relaxed shadow-sm
            ${
              isUser
                ? 'bg-brand text-white rounded-2xl rounded-br-sm'
                : 'bg-brand-light text-ink rounded-2xl rounded-bl-sm'
            }
          `}
        >
          {isUser ? (
            <p className="whitespace-pre-wrap">{content}</p>
          ) : (
            <div className="prose-chat">
              <ReactMarkdown>{content}</ReactMarkdown>
            </div>
          )}
        </div>

        {/* Timestamp */}
        <span
          className={`mt-1.5 text-[11px] text-muted/60 px-1 ${
            isUser ? 'text-right self-end' : 'text-left self-start'
          }`}
        >
          {timestamp}
        </span>

        {/* Source citations */}
        {!isUser && sources && sources.length > 0 && (
          <div className="mt-2 self-start">
            <SourceChip sources={sources} />
          </div>
        )}
      </div>
    </div>
  );
}
