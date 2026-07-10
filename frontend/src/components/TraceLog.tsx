import React from 'react';
import { useSelector } from 'react-redux';
import type { RootState } from '../app/store';
import { ShieldAlert, Cpu, Terminal, Wrench, CheckCircle, AlertTriangle } from 'lucide-react';

export const TraceLog: React.FC = () => {
  const { step_count, execution_errors, structured_context, loading } = useSelector((state: RootState) => state.chat);

  return (
    <div className="glass-panel p-5 h-[550px] flex flex-col">
      <div className="flex items-center justify-between border-b border-white/5 pb-3 mb-4">
        <div className="flex items-center gap-2">
          <Terminal className="w-5 h-5 text-indigo-400" />
          <span className="font-semibold text-slate-200">Agent Execution Trace Log</span>
        </div>
        <div className="flex items-center gap-1.5">
          <span className="text-[10px] uppercase font-bold text-slate-500">Iterations</span>
          <span className={`text-xs font-mono font-bold px-2 py-0.5 rounded-full ${
            step_count >= 15 ? 'bg-rose-500/20 text-rose-300 border border-rose-500/30' :
            step_count >= 8 ? 'bg-amber-500/20 text-amber-300 border border-amber-500/30' :
            'bg-slate-950 text-indigo-400 border border-white/5'
          }`}>
            {step_count} / 20
          </span>
        </div>
      </div>

      {/* Main logs display grid split */}
      <div className="flex-1 flex flex-col min-h-0 space-y-4">
        {/* Step Events Timeline */}
        <div className="flex-1 overflow-y-auto bg-slate-955/20 rounded-xl border border-white/5 p-3 space-y-2">
          <div className="text-[10px] font-bold text-slate-500 uppercase tracking-wider mb-2 flex items-center gap-1">
            <Cpu className="w-3.5 h-3.5" />
            Execution Timeline
          </div>

          {execution_errors.length === 0 && !loading ? (
            <div className="h-[120px] flex flex-col items-center justify-center text-center text-slate-650 text-xs">
              <Cpu className="w-6 h-6 mb-2 opacity-30 text-indigo-400" />
              Waiting for agent activity...
            </div>
          ) : (
            <div className="space-y-2 font-mono text-[11px] leading-relaxed">
              {execution_errors.map((err, idx) => {
                const isSafety = err.includes("Guardrail Alert") || err.includes("Safety Violation");
                const isTool = err.includes("Trace: Invoking tool");
                const isError = err.includes("Error") || err.includes("failed") || err.includes("Exception");

                let icon = <CheckCircle className="w-3.5 h-3.5 text-emerald-400" />;
                let color = "text-slate-350";

                if (isSafety) {
                  icon = <ShieldAlert className="w-3.5 h-3.5 text-rose-400 animate-bounce" />;
                  color = "text-rose-300 bg-rose-950/20 border border-rose-900/30 p-1.5 rounded-lg";
                } else if (isError) {
                  icon = <AlertTriangle className="w-3.5 h-3.5 text-rose-400" />;
                  color = "text-rose-450";
                } else if (isTool) {
                  icon = <Wrench className="w-3.5 h-3.5 text-indigo-400" />;
                  color = "text-indigo-305";
                }

                return (
                  <div key={idx} className={`flex items-start gap-2 ${color}`}>
                    <span className="mt-0.5 flex-shrink-0">{icon}</span>
                    <span className="flex-1 whitespace-pre-wrap">{err}</span>
                  </div>
                );
              })}
              {loading && (
                <div className="flex items-center gap-2 text-indigo-400 animate-pulse text-[11px] font-mono">
                  <span className="w-1.5 h-1.5 rounded-full bg-indigo-400 animate-ping" />
                  <span>Agent running reasoning loops...</span>
                </div>
              )}
            </div>
          )}
        </div>

        {/* Structured Context Inspector */}
        <div className="h-[200px] flex flex-col bg-slate-955/20 rounded-xl border border-white/5 p-3">
          <div className="text-[10px] font-bold text-slate-500 uppercase tracking-wider mb-2 flex items-center justify-between">
            <span>Structured Memory State</span>
            <span className="text-[9px] bg-slate-800/40 text-slate-400 px-1.5 py-0.5 rounded font-mono">JSON</span>
          </div>

          <div className="flex-1 overflow-y-auto font-mono text-[10px] leading-relaxed text-indigo-300 bg-slate-955/30 p-2 rounded-lg border border-white/5">
            {Object.keys(structured_context).length === 0 ? (
              <span className="text-slate-600 block text-center mt-8">Memory context is empty.</span>
            ) : (
              <pre className="whitespace-pre">{JSON.stringify(structured_context, null, 2)}</pre>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
