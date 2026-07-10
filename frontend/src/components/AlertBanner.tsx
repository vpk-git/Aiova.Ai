import React from 'react';
import { AlertCircle, X } from 'lucide-react';

interface AlertBannerProps {
  message: string;
  type?: 'error' | 'warning' | 'info';
  onClose?: () => void;
}

export const AlertBanner: React.FC<AlertBannerProps> = ({ message, type = 'error', onClose }) => {
  const bgStyle =
    type === 'error'
      ? 'bg-rose-900/60 border-rose-500/80 text-rose-200'
      : type === 'warning'
      ? 'bg-amber-900/60 border-amber-500/80 text-amber-200'
      : 'bg-indigo-900/60 border-indigo-500/80 text-indigo-200';

  const iconColor =
    type === 'error' ? 'text-rose-400' : type === 'warning' ? 'text-amber-400' : 'text-indigo-400';

  return (
    <div className={`flex items-start gap-3 border px-4 py-3 rounded-lg backdrop-blur-md transition-all duration-300 ${bgStyle}`}>
      <AlertCircle className={`w-5 h-5 mt-0.5 flex-shrink-0 ${iconColor}`} />
      <div className="flex-1 text-sm font-medium leading-relaxed">{message}</div>
      {onClose && (
        <button
          onClick={onClose}
          className="text-slate-400 hover:text-slate-200 p-0.5 rounded transition-colors"
        >
          <X className="w-4 h-4" />
        </button>
      )}
    </div>
  );
};
