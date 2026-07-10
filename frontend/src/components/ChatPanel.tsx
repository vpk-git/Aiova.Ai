import React, { useState, useRef, useEffect } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import type { RootState, AppDispatch } from '../app/store';
import { runAgent, setGoal, clearAgentSession, resetChatLocal } from '../features/chatSlice';
import { fetchInteractions } from '../features/interactionsSlice';
import { Send, RotateCcw, Database, Bot, User, Wrench } from 'lucide-react';

export const ChatPanel: React.FC = () => {
  const dispatch = useDispatch<AppDispatch>();
  const { messages, loading, session_id, user_goal } = useSelector((state: RootState) => state.chat);
  const [inputText, setInputText] = useState('');
  const [activeGoalInput, setActiveGoalInput] = useState('');
  const chatContainerRef = useRef<HTMLDivElement>(null);

  // Suggested prompt list for reps
  const quickPrompts = [
    {
      label: "Log New Visit",
      desc: "Log an In-Person visit with Dr. Jane Smith. Discussed Nexium and left 5 samples. She was very positive, wants a clinical study follow up.",
    },
    {
      label: "Update Record",
      desc: "Edit interaction 1 to change products_discussed to ['Crestor'] and change sentiment to Positive.",
    },
    {
      label: "Analyze Trends",
      desc: "Summarize interaction history for HCP ID 1.",
    },
    {
      label: "View Profile",
      desc: "Get profile details for Dr. Sarah Jenkins.",
    }
  ];

  const handleSend = (e: React.FormEvent) => {
    e.preventDefault();
    if (!inputText.trim()) return;

    // Set the overall goal on the first message or if none is set
    const currentGoal = user_goal || activeGoalInput || inputText;
    if (!user_goal && !activeGoalInput) {
      dispatch(setGoal(inputText));
      setActiveGoalInput(inputText);
    }

    dispatch(runAgent({
      session_id,
      user_goal: currentGoal,
      message: inputText
    })).then(() => {
      // Trigger list refresh in case tools committed DB rows
      dispatch(fetchInteractions());
    });
    
    setInputText('');
  };

  const handleApplyQuickPrompt = (desc: string) => {
    dispatch(setGoal(desc));
    setActiveGoalInput(desc);
    dispatch(runAgent({
      session_id,
      user_goal: desc,
      message: desc
    })).then(() => {
      dispatch(fetchInteractions());
    });
  };

  const handleResetSession = () => {
    if (window.confirm("Are you sure you want to clear current agent context memory?")) {
      dispatch(clearAgentSession(session_id));
      dispatch(resetChatLocal());
      setActiveGoalInput('');
    }
  };

  // Auto scroll chat list to bottom of container
  useEffect(() => {
    if (chatContainerRef.current) {
      chatContainerRef.current.scrollTop = chatContainerRef.current.scrollHeight;
    }
  }, [messages]);

  return (
    <div className="flex flex-col h-[550px] glass-panel overflow-hidden">
      {/* Header */}
      <div className="flex items-center justify-between border-b border-white/5 px-4 py-3 bg-white/5">
        <div className="flex items-center gap-2">
          <Bot className="w-5 h-5 text-indigo-400" />
          <span className="font-semibold text-slate-200">CRM LangGraph Assistant</span>
        </div>
        <button
          onClick={handleResetSession}
          title="Reset active agent memory session"
          className="flex items-center gap-1.5 text-xs font-semibold px-2.5 py-1.5 glass-button-secondary text-slate-300 hover:text-white"
        >
          <RotateCcw className="w-3.5 h-3.5" />
          Wipe Session
        </button>
      </div>

      {/* Goal Banner */}
      {user_goal && (
        <div className="bg-indigo-500/10 border-b border-indigo-500/25 px-4 py-2.5 flex items-center justify-between">
          <div className="text-xs truncate flex-1 text-indigo-300">
            <span className="font-bold uppercase tracking-wider text-indigo-400 mr-2">Goal:</span>
            {user_goal}
          </div>
          <span className="text-[10px] bg-indigo-500/20 text-indigo-300 border border-indigo-500/30 px-2 py-0.5 rounded-full font-mono ml-3">
            {session_id.substring(12)}
          </span>
        </div>
      )}

      {/* Messages */}
      <div ref={chatContainerRef} className="flex-1 overflow-y-auto p-4 space-y-4">
        {messages.length === 0 ? (
          <div className="h-full flex flex-col justify-center items-center text-center p-6 space-y-6">
            <div className="bg-slate-955/30 border border-white/5 p-4 rounded-full">
              <Bot className="w-10 h-10 text-indigo-400 animate-pulse" />
            </div>
            <div>
              <h4 className="font-semibold text-slate-200">Healthcare Agent Scaffolder Ready</h4>
              <p className="text-xs text-slate-400 max-w-sm mt-2 leading-relaxed">
                Log visits, change records, or generate histories using natural conversation. Select a quick starter below:
              </p>
            </div>
            
            {/* Quick Starters */}
            <div className="grid grid-cols-2 gap-3 w-full max-w-lg">
              {quickPrompts.map((p, idx) => (
                <button
                  key={idx}
                  onClick={() => handleApplyQuickPrompt(p.desc)}
                  className="text-left p-3 bg-white/5 hover:bg-white/10 border border-white/5 hover:border-indigo-500/30 rounded-xl transition-all text-xs group"
                >
                  <div className="font-bold text-slate-300 group-hover:text-indigo-300 flex items-center justify-between">
                    {p.label}
                    <Send className="w-3 h-3 opacity-0 group-hover:opacity-100 transition-opacity text-indigo-400" />
                  </div>
                  <div className="text-slate-400 mt-1 line-clamp-2 leading-normal">{p.desc}</div>
                </button>
              ))}
            </div>
          </div>
        ) : (
          messages.map((m, idx) => {
            const isUser = m.role === 'user';
            const isTool = m.role === 'tool';
            
            if (isTool) {
              return (
                <div key={idx} className="flex gap-2.5 max-w-[90%] mx-auto bg-slate-955/30 border border-white/5 rounded-xl p-2.5 text-xs text-slate-300 font-mono">
                  <Wrench className="w-4 h-4 text-emerald-400 flex-shrink-0 mt-0.5" />
                  <div>
                    <span className="font-semibold text-emerald-400 uppercase tracking-wide">Tool Run [{m.name}]:</span>
                    <pre className="mt-1 overflow-x-auto whitespace-pre-wrap">{m.content}</pre>
                  </div>
                </div>
              );
            }

            return (
              <div
                key={idx}
                className={`flex gap-3 max-w-[85%] ${isUser ? 'ml-auto flex-row-reverse' : 'mr-auto'}`}
              >
                <div className={`w-8 h-8 rounded-full flex items-center justify-center flex-shrink-0 ${
                  isUser ? 'bg-indigo-600 text-white' : 'bg-slate-700 text-slate-300 border border-slate-600'
                }`}>
                  {isUser ? <User className="w-4 h-4" /> : <Bot className="w-4 h-4" />}
                </div>
                
                <div className={`p-3.5 rounded-2xl text-sm leading-relaxed border backdrop-blur-md ${
                  isUser 
                    ? 'bg-indigo-600/70 border-white/10 text-white rounded-tr-none shadow-md shadow-indigo-500/5' 
                    : 'bg-slate-955/40 border-white/5 text-slate-200 rounded-tl-none'
                }`}>
                  {/* Tool Call Notification inside Chat bubble */}
                  {m.tool_calls && m.tool_calls.map((tc, tcIdx) => (
                    <div key={tcIdx} className="mb-2 border border-white/5 bg-white/5 rounded-lg p-2 flex items-center justify-between text-xs text-indigo-300">
                      <span className="flex items-center gap-1.5 font-mono">
                        <Database className="w-3.5 h-3.5 text-indigo-400" />
                        Invoking {tc.name}...
                      </span>
                      <span className="animate-pulse text-[10px] px-1.5 py-0.5 bg-indigo-500/20 rounded">Running</span>
                    </div>
                  ))}
                  
                  <div className="whitespace-pre-wrap">{m.content}</div>
                </div>
              </div>
            );
          })
        )}
      </div>

      {/* Input Form */}
      <form onSubmit={handleSend} className="p-3 border-t border-white/5 bg-white/5 flex gap-2">
        <input
          type="text"
          value={inputText}
          onChange={(e) => setInputText(e.target.value)}
          placeholder={user_goal ? "Type your reply to the assistant..." : "Enter goal, e.g. 'Log an In-Person visit with Dr. Jane Smith'"}
          disabled={loading}
          className="flex-1 glass-input px-4 py-2.5 text-sm placeholder:text-slate-500"
        />
        <button
          type="submit"
          disabled={loading || !inputText.trim()}
          className="glass-button-primary text-white px-4 py-2.5 flex items-center justify-center disabled:opacity-40"
        >
          <Send className="w-4 h-4" />
        </button>
      </form>
    </div>
  );
};
