import React, { useState, useEffect } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import type { RootState, AppDispatch } from '../app/store';
import { fetchInteractions, editInteractionDirect, fetchAuditLogs, clearActiveAuditLogs } from '../features/interactionsSlice';
import { ClipboardList, Edit, History, RefreshCw, Send, AlertCircle } from 'lucide-react';

export const HistoryTable: React.FC = () => {
  const dispatch = useDispatch<AppDispatch>();
  const { items: interactions, loading, activeAuditLogs, auditLoading } = useSelector((state: RootState) => state.interactions);
  
  // Row expansion and editing states
  const [editingId, setEditingId] = useState<number | null>(null);
  const [editText, setEditText] = useState('');
  const [submittingEdit, setSubmittingEdit] = useState(false);
  const [expandedRowId, setExpandedRowId] = useState<number | null>(null);

  useEffect(() => {
    dispatch(fetchInteractions());
  }, [dispatch]);

  const handleRefresh = () => {
    dispatch(fetchInteractions());
  };

  const handleToggleExpand = (id: number) => {
    if (expandedRowId === id) {
      setExpandedRowId(null);
      dispatch(clearActiveAuditLogs());
    } else {
      setExpandedRowId(id);
      dispatch(fetchAuditLogs(id));
    }
  };

  const handleStartEdit = (id: number, currentSentiment: string) => {
    setEditingId(id);
    setEditText(`Change sentiment to '${currentSentiment}' and update details...`);
  };

  const handleCancelEdit = () => {
    setEditingId(null);
    setEditText('');
  };

  const handleSaveEdit = (id: number) => {
    if (!editText.trim()) return;
    setSubmittingEdit(true);

    dispatch(editInteractionDirect({ id, changeDescription: editText }))
      .unwrap()
      .then((res) => {
        setSubmittingEdit(false);
        setEditingId(null);
        setEditText('');
        // Refresh tables
        dispatch(fetchInteractions());
        if (expandedRowId === id) {
          dispatch(fetchAuditLogs(id));
        }
        alert(res.message);
      })
      .catch((err) => {
        setSubmittingEdit(false);
        alert(`Edit failed: ${err}`);
      });
  };

  const getSentimentStyle = (sentiment?: string) => {
    if (sentiment === 'Positive') return 'bg-emerald-500/10 text-emerald-300 border-emerald-500/20 rounded-lg';
    if (sentiment === 'Negative') return 'bg-rose-500/10 text-rose-300 border-rose-500/20 rounded-lg';
    return 'bg-slate-800/30 text-slate-400 border-white/5 rounded-lg';
  };

  return (
    <div className="glass-panel p-5">
      <div className="flex items-center justify-between border-b border-white/5 pb-3 mb-4">
        <div className="flex items-center gap-2">
          <ClipboardList className="w-5 h-5 text-indigo-400" />
          <span className="font-semibold text-slate-200">Logged Interactions Directory</span>
        </div>
        <button
          onClick={handleRefresh}
          disabled={loading}
          className="p-1.5 glass-button-secondary rounded transition-colors text-slate-400 hover:text-slate-200"
          title="Refresh database logs"
        >
          <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
        </button>
      </div>

      {loading && interactions.length === 0 ? (
        <div className="text-center py-8 text-xs text-slate-550">Querying interaction archives...</div>
      ) : interactions.length === 0 ? (
        <div className="text-center py-10 text-xs text-slate-550">
          No medical rep interactions logged yet. Write in the chat panel or fill the form to populate details.
        </div>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="border-b border-white/5 text-[10px] text-slate-400 uppercase tracking-wider font-bold">
                <th className="py-2 px-3">Practitioner</th>
                <th className="py-2 px-3">Date</th>
                <th className="py-2 px-3">Channel</th>
                <th className="py-2 px-3">Detailing Topics</th>
                <th className="py-2 px-3">Samples Provided</th>
                <th className="py-2 px-3">Sentiment</th>
                <th className="py-2 px-3">Next Action</th>
                <th className="py-2 px-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="text-xs divide-y divide-white/5">
              {interactions.map((i) => {
                const isEditing = editingId === i.id;
                const isExpanded = expandedRowId === i.id;
                
                return (
                  <React.Fragment key={i.id}>
                    <tr className="hover:bg-white/5 transition-colors">
                      <td className="py-3 px-3 font-semibold text-slate-200">
                        Dr. {i.hcp_name}
                        <span className="block text-[10px] font-normal text-slate-400">Rep ID: {i.rep_id}</span>
                      </td>
                      <td className="py-3 px-3 text-slate-300 whitespace-nowrap">{i.interaction_date}</td>
                      <td className="py-3 px-3 text-slate-300">{i.interaction_type}</td>
                      <td className="py-3 px-3">
                        <div className="flex flex-wrap gap-1">
                          {i.products_discussed && i.products_discussed.length > 0 ? (
                            i.products_discussed.map((p, idx) => (
                              <span key={idx} className="bg-indigo-500/10 text-indigo-305 border border-indigo-500/20 px-1.5 py-0.5 rounded-lg text-[10px]">
                                {p}
                              </span>
                            ))
                          ) : (
                            <span className="text-slate-600">-</span>
                          )}
                        </div>
                      </td>
                      <td className="py-3 px-3">
                        <div className="flex flex-wrap gap-1">
                          {i.samples_dropped && i.samples_dropped.length > 0 ? (
                            i.samples_dropped.map((s, idx) => (
                              <span key={idx} className="bg-emerald-555/10 text-emerald-305 border border-emerald-500/20 px-1.5 py-0.5 rounded-lg text-[10px]">
                                {s}
                              </span>
                            ))
                          ) : (
                            <span className="text-slate-600">-</span>
                          )}
                        </div>
                      </td>
                      <td className="py-3 px-3">
                        <span className={`border px-2 py-0.5 rounded-lg text-[10px] uppercase font-bold tracking-wide ${getSentimentStyle(i.sentiment)}`}>
                          {i.sentiment || 'Neutral'}
                        </span>
                      </td>
                      <td className="py-3 px-3 text-slate-300 truncate max-w-[150px]" title={i.next_steps}>
                        {i.next_steps || '-'}
                        {i.follow_up_date && (
                          <span className="block text-[10px] text-indigo-400 font-semibold">Due: {i.follow_up_date}</span>
                        )}
                      </td>
                      <td className="py-3 px-3 text-right whitespace-nowrap">
                        <div className="flex justify-end gap-2">
                          <button
                            onClick={() => handleToggleExpand(i.id)}
                            title="Audit change history logs"
                            className={`p-1 rounded-lg border transition-colors ${
                              isExpanded 
                                ? 'bg-indigo-600/30 border-indigo-500 text-indigo-350 shadow-md shadow-indigo-500/5' 
                                : 'glass-button-secondary text-slate-400 hover:text-slate-200'
                            }`}
                          >
                            <History className="w-3.5 h-3.5" />
                          </button>
                          
                          <button
                            onClick={() => handleStartEdit(i.id, i.sentiment || 'Neutral')}
                            className="p-1 glass-button-secondary text-slate-400 hover:text-indigo-400"
                            title="Edit interaction description"
                          >
                            <Edit className="w-3.5 h-3.5" />
                          </button>
                        </div>
                      </td>
                    </tr>

                    {/* Inline edit panel */}
                    {isEditing && (
                      <tr>
                        <td colSpan={8} className="bg-slate-950/20 border-l-2 border-l-indigo-500/70 p-3 backdrop-blur-md">
                          <div className="flex flex-col gap-2">
                            <span className="text-[11px] font-bold text-slate-400 uppercase tracking-wide">
                              Modify Record via Natural Text Description
                            </span>
                            <div className="flex gap-2">
                              <input
                                type="text"
                                value={editText}
                                onChange={(e) => setEditText(e.target.value)}
                                placeholder="Change sentiment to Positive and add next steps to follow up via phone call..."
                                className="flex-1 glass-input px-3 py-1.5 text-xs text-slate-200"
                              />
                              <button
                                onClick={() => handleSaveEdit(i.id)}
                                disabled={submittingEdit || !editText.trim()}
                                className="px-3 py-1.5 glass-button-primary text-white text-xs flex items-center gap-1 font-semibold disabled:opacity-40"
                              >
                                <Send className="w-3 h-3" />
                                Apply
                              </button>
                              <button
                                onClick={handleCancelEdit}
                                disabled={submittingEdit}
                                className="px-3 py-1.5 glass-button-secondary text-slate-200 text-xs"
                              >
                                Cancel
                              </button>
                            </div>
                          </div>
                        </td>
                      </tr>
                    )}

                    {/* Expandable audit log details */}
                    {isExpanded && (
                      <tr>
                        <td colSpan={8} className="bg-slate-955/20 border-l-2 border-l-amber-500/70 p-3 backdrop-blur-md">
                          <div className="space-y-2">
                            <span className="text-[11px] font-bold text-amber-400 uppercase tracking-wider flex items-center gap-1">
                              <History className="w-3.5 h-3.5" />
                              Audit Trail Logs ({activeAuditLogs.length})
                            </span>
                            
                            {auditLoading ? (
                              <div className="text-[11px] text-slate-500 pl-4">Loading change trace audits...</div>
                            ) : activeAuditLogs.length === 0 ? (
                              <div className="text-[11px] text-slate-500 pl-4 flex items-center gap-1.5">
                                <AlertCircle className="w-3.5 h-3.5" />
                                No modification entries recorded for this interaction (created as clean source).
                              </div>
                            ) : (
                              <div className="space-y-1.5 max-h-[150px] overflow-y-auto pl-4 font-mono text-[10px]">
                                {activeAuditLogs.map((log) => (
                                  <div key={log.id} className="text-slate-400 flex items-start gap-1">
                                    <span className="text-indigo-400">[{log.changed_at.substring(11, 19)}]</span>
                                    <span>
                                      Field <strong className="text-slate-350">{log.changed_field}</strong> modified: 
                                      <span className="line-through text-rose-400 mx-1">{log.old_value || 'NULL'}</span>
                                      &rarr;
                                      <span className="text-emerald-400 ml-1">{log.new_value || 'NULL'}</span>
                                    </span>
                                  </div>
                                ))}
                              </div>
                            )}
                          </div>
                        </td>
                      </tr>
                    )}
                  </React.Fragment>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
};
