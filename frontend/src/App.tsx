import React, { useState, useEffect } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import type { RootState, AppDispatch } from './app/store';
import { fetchHcps } from './features/hcpsSlice';
import { fetchInteractions } from './features/interactionsSlice';
import { ChatPanel } from './components/ChatPanel';
import { StructuredForm } from './components/StructuredForm';
import { TraceLog } from './components/TraceLog';
import { HistoryTable } from './components/HistoryTable';
import { AlertBanner } from './components/AlertBanner';
import { Bot, FileSpreadsheet, Stethoscope } from 'lucide-react';

const App: React.FC = () => {
  const dispatch = useDispatch<AppDispatch>();
  const [activeTab, setActiveTab] = useState<'chat' | 'form'>('chat');
  const chatError = useSelector((state: RootState) => state.chat.error);
  const interactionsError = useSelector((state: RootState) => state.interactions.error);
  const hcpsError = useSelector((state: RootState) => state.hcps.error);

  const [activeError, setActiveError] = useState<string | null>(null);

  // Sync state errors
  useEffect(() => {
    if (chatError) {
      setActiveError(`Agent execution error: ${chatError}. Make sure the backend FastAPI server is running on http://localhost:8000.`);
    } else if (interactionsError) {
      setActiveError(`Database error: ${interactionsError}. Verify PostgreSQL or SQLite file state.`);
    } else if (hcpsError) {
      setActiveError(`HCP Directory error: ${hcpsError}`);
    } else {
      setActiveError(null);
    }
  }, [chatError, interactionsError, hcpsError]);

  // Initial fetch for background schemas
  useEffect(() => {
    dispatch(fetchHcps());
    dispatch(fetchInteractions());
  }, [dispatch]);

  return (
    <div className="min-h-screen bg-[#0b0f19] text-slate-100 flex flex-col font-sans relative overflow-x-hidden">
      {/* Background Liquid Glass Ambient Blobs */}
      <div className="absolute top-[-20%] left-[-10%] w-[50%] h-[50%] rounded-full bg-gradient-to-br from-indigo-600/15 to-purple-600/0 blur-[130px] pointer-events-none z-0" />
      <div className="absolute bottom-[-10%] right-[-10%] w-[50%] h-[50%] rounded-full bg-gradient-to-br from-purple-600/15 to-pink-600/0 blur-[130px] pointer-events-none z-0" />
      <div className="absolute top-[40%] left-[30%] w-[35%] h-[35%] rounded-full bg-gradient-to-br from-blue-600/10 to-emerald-600/0 blur-[120px] pointer-events-none z-0" />

      {/* Top Navigation Banner */}
      <header className="border-b border-white/5 bg-[#0b0f19]/80 backdrop-blur-md sticky top-0 z-30">
        <div className="max-w-7xl mx-auto px-4 py-4 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="bg-indigo-600/20 p-2 rounded-xl border border-indigo-500/30">
              <Stethoscope className="w-6 h-6 text-indigo-400" />
            </div>
            <div>
              <h1 className="text-lg font-bold tracking-tight text-slate-100">HCP CRM Agent</h1>
              <p className="text-[10px] text-indigo-400 font-semibold tracking-wider uppercase">Log Interaction Screen</p>
            </div>
          </div>
          <div className="flex items-center gap-2 text-xs bg-slate-950/40 border border-white/5 px-3 py-1.5 rounded-lg">
            <span className="w-2 h-2 bg-emerald-400 rounded-full animate-ping" />
            <span className="text-slate-400 font-mono text-[11px]">System: online</span>
          </div>
        </div>
      </header>

      {/* Main Workspace Frame */}
      <main className="flex-1 max-w-7xl w-full mx-auto p-4 space-y-5 relative z-10">
        {/* Connection/Exception Alerts */}
        {activeError && (
          <AlertBanner
            message={activeError}
            type="error"
            onClose={() => setActiveError(null)}
          />
        )}

        {/* Top Segment: Tabbed Input Pane & Side Trace log Panel */}
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
          {/* Left Tabbed Workspace (Col Span 7) */}
          <div className="lg:col-span-7 flex flex-col space-y-4">
            {/* Tab switch header */}
            <div className="flex bg-slate-950/40 p-1 rounded-xl border border-white/5 self-start backdrop-blur-md">
              <button
                onClick={() => setActiveTab('chat')}
                className={`flex items-center gap-2 px-4 py-2 text-xs font-semibold rounded-lg transition-all duration-200 ${
                  activeTab === 'chat'
                    ? 'bg-indigo-600/75 text-white border border-white/10 shadow-lg shadow-indigo-500/10 backdrop-blur-md'
                    : 'text-slate-400 hover:text-slate-200'
                }`}
              >
                <Bot className="w-4 h-4" />
                AI Agent Assistant
              </button>
              <button
                onClick={() => setActiveTab('form')}
                className={`flex items-center gap-2 px-4 py-2 text-xs font-semibold rounded-lg transition-all duration-200 ${
                  activeTab === 'form'
                    ? 'bg-indigo-600/75 text-white border border-white/10 shadow-lg shadow-indigo-500/10 backdrop-blur-md'
                    : 'text-slate-400 hover:text-slate-200'
                }`}
              >
                <FileSpreadsheet className="w-4 h-4" />
                Structured Log Form
              </button>
            </div>

            {/* Display Active Workspace */}
            <div className="transition-all duration-300">
              {activeTab === 'chat' ? <ChatPanel /> : <StructuredForm />}
            </div>
          </div>

          {/* Right Agent Trace Console Panel (Col Span 5) */}
          <div className="lg:col-span-5">
            <TraceLog />
          </div>
        </div>

        {/* Bottom Segment: Interaction History Records */}
        <div className="pt-2">
          <HistoryTable />
        </div>
      </main>

      {/* Footer */}
      <footer className="border-t border-slate-800/50 bg-slate-950/40 py-4 mt-8">
        <div className="max-w-7xl mx-auto px-4 text-center text-[10px] text-slate-600 font-mono">
          HCP CRM rep-agent &bull; Structured SQLAlchemy & Alembic Models &bull; React Vite TS Redux Dashboard
        </div>
      </footer>
    </div>
  );
};

export default App;
