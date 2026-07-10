export default function TypingIndicator() {
  return (
    <div className="flex justify-start message-enter">
      <div className="max-w-[80%]">
        <div className="bg-brand-light rounded-2xl rounded-bl-sm px-5 py-4 shadow-sm">
          <div className="flex items-center gap-3">
            {/* Bouncing dots */}
            <div className="flex items-center gap-1">
              <span className="typing-dot inline-block h-2 w-2 rounded-full bg-brand/50" />
              <span className="typing-dot inline-block h-2 w-2 rounded-full bg-brand/50" />
              <span className="typing-dot inline-block h-2 w-2 rounded-full bg-brand/50" />
            </div>
            <span className="text-xs text-muted font-medium">
              GigaCorp is typing...
            </span>
          </div>
        </div>
      </div>
    </div>
  );
}
