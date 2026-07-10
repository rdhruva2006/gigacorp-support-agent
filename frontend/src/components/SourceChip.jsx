import { useState } from 'react';
import { ChevronDown, ChevronUp } from 'lucide-react';

export default function SourceChip({ sources }) {
  const [expanded, setExpanded] = useState(false);

  if (!sources || sources.length === 0) return null;

  return (
    <div className="w-full">
      {/* Collapsed pill */}
      <button
        onClick={() => setExpanded((prev) => !prev)}
        className="inline-flex items-center gap-1.5 rounded-full bg-gray-50 px-3 py-1.5 text-xs font-medium text-muted transition-all duration-200 hover:bg-gray-100 hover:text-ink"
      >
        <span>📎</span>
        <span>Sources ({sources.length})</span>
        {expanded ? (
          <ChevronUp size={13} className="text-muted" />
        ) : (
          <ChevronDown size={13} className="text-muted" />
        )}
      </button>

      {/* Expanded accordion */}
      <div
        className={`overflow-hidden transition-all duration-300 ease-out ${
          expanded ? 'max-h-[600px] opacity-100 mt-2' : 'max-h-0 opacity-0'
        }`}
      >
        <div className="space-y-2">
          {sources.map((source, index) => (
            <div
              key={index}
              className="rounded-xl bg-white border border-gray-100 px-4 py-3 shadow-sm"
            >
              <div className="flex items-center justify-between gap-2 mb-1.5">
                <span className="text-sm font-semibold text-ink">
                  {source.section || 'Unknown Section'}
                </span>
                {source.lines && (
                  <span className="text-[11px] text-muted font-mono bg-gray-50 rounded px-1.5 py-0.5">
                    Lines {source.lines}
                  </span>
                )}
              </div>
              <div className="border-l-2 border-brand bg-gray-50 rounded-r-lg pl-3 pr-3 py-2">
                <p className="text-xs font-mono text-ink/80 leading-relaxed whitespace-pre-wrap">
                  {source.text || 'No excerpt available.'}
                </p>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
