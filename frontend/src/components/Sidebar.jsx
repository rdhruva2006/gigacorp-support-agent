import { Plus, Truck, RotateCcw, Clock, Layers, X } from 'lucide-react';

const TOPICS = [
  { icon: Truck, label: 'Shipping Policy' },
  { icon: RotateCcw, label: 'Returns & Refunds' },
  { icon: Clock, label: 'Business Hours' },
  { icon: Layers, label: 'Service Tiers' },
];

export default function Sidebar({ onNewConversation, onClose, isOpen }) {
  const sidebarContent = (
    <div className="flex h-full flex-col bg-white">
      {/* ── Brand Header ─────────────────────────────────────── */}
      <div className="flex items-center justify-between px-5 pt-6 pb-2">
        <div>
          <div className="flex items-center gap-0.5">
            <span className="text-xl font-bold text-ink">Giga</span>
            <span className="text-xl font-extrabold text-ink">Corp</span>
            <span className="ml-1 inline-block h-2 w-2 rounded-sm bg-brand" />
          </div>
          <p className="mt-0.5 text-xs font-medium text-muted tracking-wide">
            AI Support Assistant
          </p>
        </div>

        {/* Mobile close button */}
        <button
          onClick={onClose}
          className="lg:hidden rounded-lg p-1.5 text-muted hover:bg-gray-100 hover:text-ink transition-all duration-200"
          aria-label="Close sidebar"
        >
          <X size={18} />
        </button>
      </div>

      {/* ── New Conversation Button ──────────────────────────── */}
      <div className="px-4 pt-5 pb-2">
        <button
          onClick={onNewConversation}
          className="flex w-full items-center justify-center gap-2 rounded-xl bg-brand px-4 py-3 text-sm font-semibold text-white shadow-sm transition-all duration-200 hover:bg-brand-dark hover:shadow-md active:scale-[0.98]"
        >
          <Plus size={18} strokeWidth={2.5} />
          New Conversation
        </button>
      </div>

      {/* ── Knowledge Base Topics ────────────────────────────── */}
      <div className="flex-1 overflow-y-auto px-4 pt-5">
        <h3 className="mb-3 px-1 text-[11px] font-semibold uppercase tracking-widest text-muted/70">
          Knowledge Base Topics
        </h3>
        <ul className="space-y-1">
          {TOPICS.map(({ icon: Icon, label }) => (
            <li key={label}>
              <div className="flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm text-ink/80 transition-all duration-200 hover:bg-brand-light hover:text-brand cursor-default">
                <Icon size={16} className="flex-shrink-0" />
                <span className="font-medium">{label}</span>
              </div>
            </li>
          ))}
        </ul>
      </div>

      {/* ── Footer ───────────────────────────────────────────── */}
      <div className="border-t border-gray-100 px-5 py-4">
        <p className="text-[11px] text-muted/60 text-center leading-relaxed">
          Powered by <span className="font-medium text-muted/80">Claude + RAG</span>
        </p>
      </div>
    </div>
  );

  return (
    <>
      {/* Desktop sidebar */}
      <aside className="hidden lg:flex lg:w-72 lg:flex-col lg:border-r lg:border-gray-100 lg:bg-white">
        {sidebarContent}
      </aside>

      {/* Mobile drawer overlay */}
      {isOpen && (
        <div className="fixed inset-0 z-50 lg:hidden">
          {/* Backdrop */}
          <div
            className="absolute inset-0 bg-ink/30 backdrop-blur-sm transition-opacity duration-300"
            onClick={onClose}
          />
          {/* Drawer */}
          <aside className="relative z-10 h-full w-72 shadow-2xl animate-in slide-in-from-left duration-300">
            {sidebarContent}
          </aside>
        </div>
      )}
    </>
  );
}
