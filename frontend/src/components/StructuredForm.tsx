import React, { useState, useEffect } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import type { RootState, AppDispatch } from '../app/store';
import { fetchHcps, createHcp } from '../features/hcpsSlice';
import { createInteractionDirect, fetchInteractions } from '../features/interactionsSlice';
import { Plus, Check, Loader2, FileText, CheckSquare, Square } from 'lucide-react';

export const StructuredForm: React.FC = () => {
  const dispatch = useDispatch<AppDispatch>();
  const { items: hcps, loading: hcpsLoading } = useSelector((state: RootState) => state.hcps);
  const { loading: submitting } = useSelector((state: RootState) => state.interactions);

  // Form states
  const [selectedHcpId, setSelectedHcpId] = useState('');
  const [interactionType, setInteractionType] = useState('In-Person');
  const [keyPoints, setKeyPoints] = useState('');
  const [sentiment, setSentiment] = useState('Neutral');
  const [nextSteps, setNextSteps] = useState('');
  const [followUpDate, setFollowUpDate] = useState('');
  const [repId, setRepId] = useState('rep_01');

  // Multi-select lists
  const availableProducts = ["Nexium", "Crestor", "Prilosec", "Vimovo", "Seroquel"];
  const [productsDiscussed, setProductsDiscussed] = useState<string[]>([]);

  const availableSamples = ["Nexium 20mg Starter", "Crestor 10mg Trial Pack", "Vimovo 500mg Sample"];
  const [samplesDropped, setSamplesDropped] = useState<string[]>([]);

  // Toggle modal for registering new HCP
  const [showAddHcp, setShowAddHcp] = useState(false);
  const [newHcpName, setNewHcpName] = useState('');
  const [newHcpSpecialty, setNewHcpSpecialty] = useState('Cardiology');
  const [newHcpInstitution, setNewHcpInstitution] = useState('');
  const [newHcpCity, setNewHcpCity] = useState('');
  const [newHcpEmail, setNewHcpEmail] = useState('');
  const [newHcpPhone, setNewHcpPhone] = useState('');

  useEffect(() => {
    dispatch(fetchHcps());
  }, [dispatch]);

  const handleProductToggle = (prod: string) => {
    setProductsDiscussed(prev =>
      prev.includes(prod) ? prev.filter(p => p !== prod) : [...prev, prod]
    );
  };

  const handleSampleToggle = (samp: string) => {
    setSamplesDropped(prev =>
      prev.includes(samp) ? prev.filter(s => s !== samp) : [...prev, samp]
    );
  };

  const handleAddHcpSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!newHcpName.trim()) return;

    dispatch(createHcp({
      name: newHcpName,
      specialty: newHcpSpecialty,
      institution: newHcpInstitution,
      city: newHcpCity,
      email: newHcpEmail || undefined,
      phone: newHcpPhone || undefined
    })).unwrap().then((newDoc) => {
      setSelectedHcpId(newDoc.id.toString());
      setShowAddHcp(false);
      // Reset form
      setNewHcpName('');
      setNewHcpInstitution('');
      setNewHcpCity('');
      setNewHcpEmail('');
      setNewHcpPhone('');
    });
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedHcpId) {
      alert("Please select a healthcare professional.");
      return;
    }

    dispatch(createInteractionDirect({
      hcp_id: parseInt(selectedHcpId),
      rep_id: repId,
      interaction_type: interactionType,
      interaction_date: new Date().toISOString().split('T')[0], // Today
      products_discussed: productsDiscussed,
      samples_dropped: samplesDropped,
      key_discussion_points: keyPoints,
      sentiment: sentiment,
      next_steps: nextSteps,
      follow_up_date: followUpDate || undefined,
      source: "Form UI"
    })).unwrap().then(() => {
      // Clear Form
      setSelectedHcpId('');
      setKeyPoints('');
      setSentiment('Neutral');
      setNextSteps('');
      setFollowUpDate('');
      setProductsDiscussed([]);
      setSamplesDropped([]);
      // Refresh interactions list
      dispatch(fetchInteractions());
      alert("Interaction logged successfully!");
    }).catch(err => {
      alert(`Submission error: ${err}`);
    });
  };

  return (
    <div className="glass-panel p-5 relative">
      <div className="flex items-center gap-2 border-b border-white/5 pb-3 mb-4">
        <FileText className="w-5 h-5 text-indigo-400" />
        <span className="font-semibold text-slate-200">Manual Log Entry Form</span>
      </div>

      {showAddHcp ? (
        /* Add HCP Frame */
        <form onSubmit={handleAddHcpSubmit} className="space-y-4">
          <h4 className="text-sm font-bold text-slate-200">Register New Medical Professional</h4>
          
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-[11px] font-bold text-slate-400 uppercase tracking-wide mb-1">Full Name *</label>
              <input
                type="text"
                required
                value={newHcpName}
                onChange={e => setNewHcpName(e.target.value)}
                placeholder="Dr. John Doe"
                className="w-full glass-input p-2 text-xs"
              />
            </div>
            <div>
              <label className="block text-[11px] font-bold text-slate-400 uppercase tracking-wide mb-1">Specialty</label>
              <select
                value={newHcpSpecialty}
                onChange={e => setNewHcpSpecialty(e.target.value)}
                className="w-full glass-input p-2 text-xs"
              >
                <option value="Cardiology">Cardiology</option>
                <option value="Oncology">Oncology</option>
                <option value="Pediatrics">Pediatrics</option>
                <option value="Neurology">Neurology</option>
                <option value="General Practice">General Practice</option>
              </select>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-[11px] font-bold text-slate-400 uppercase tracking-wide mb-1">Institution</label>
              <input
                type="text"
                value={newHcpInstitution}
                onChange={e => setNewHcpInstitution(e.target.value)}
                placeholder="Mayo Clinic"
                className="w-full glass-input p-2 text-xs"
              />
            </div>
            <div>
              <label className="block text-[11px] font-bold text-slate-400 uppercase tracking-wide mb-1">City</label>
              <input
                type="text"
                value={newHcpCity}
                onChange={e => setNewHcpCity(e.target.value)}
                placeholder="Boston"
                className="w-full glass-input p-2 text-xs"
              />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-[11px] font-bold text-slate-400 uppercase tracking-wide mb-1">Email</label>
              <input
                type="email"
                value={newHcpEmail}
                onChange={e => setNewHcpEmail(e.target.value)}
                placeholder="doe@clinic.org"
                className="w-full glass-input p-2 text-xs"
              />
            </div>
            <div>
              <label className="block text-[11px] font-bold text-slate-400 uppercase tracking-wide mb-1">Phone</label>
              <input
                type="text"
                value={newHcpPhone}
                onChange={e => setNewHcpPhone(e.target.value)}
                placeholder="555-0100"
                className="w-full glass-input p-2 text-xs"
              />
            </div>
          </div>

          <div className="flex gap-2 justify-end pt-2">
            <button
              type="button"
              onClick={() => setShowAddHcp(false)}
              className="px-3 py-1.5 glass-button-secondary text-slate-200 text-xs"
            >
              Cancel
            </button>
            <button
              type="submit"
              className="px-3 py-1.5 glass-button-primary text-white text-xs flex items-center gap-1"
            >
              Register HCP
            </button>
          </div>
        </form>
      ) : (
        /* Main Entry Form */
        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="grid grid-cols-3 gap-3">
            <div className="col-span-2">
              <label className="block text-[11px] font-bold text-slate-400 uppercase tracking-wide mb-1">Select HCP Profile *</label>
              <div className="flex gap-2">
                <select
                  required
                  value={selectedHcpId}
                  onChange={e => setSelectedHcpId(e.target.value)}
                  className="flex-1 glass-input p-2 text-xs"
                >
                  <option value="">-- Choose practitioner --</option>
                  {hcps.map(h => (
                    <option key={h.id} value={h.id}>
                      {h.name} ({h.specialty} - {h.institution})
                    </option>
                  ))}
                </select>
                <button
                  type="button"
                  onClick={() => setShowAddHcp(true)}
                  title="Add new profile"
                  className="px-2 py-2 glass-button-secondary text-indigo-300 flex items-center justify-center"
                >
                  <Plus className="w-4 h-4" />
                </button>
              </div>
            </div>

            <div>
              <label className="block text-[11px] font-bold text-slate-400 uppercase tracking-wide mb-1">Rep Identifier</label>
              <input
                type="text"
                value={repId}
                onChange={e => setRepId(e.target.value)}
                className="w-full glass-input p-2 text-xs"
              />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-[11px] font-bold text-slate-400 uppercase tracking-wide mb-1">Interaction Type *</label>
              <select
                value={interactionType}
                onChange={e => setInteractionType(e.target.value)}
                className="w-full glass-input p-2 text-xs"
              >
                <option value="In-Person">In-Person</option>
                <option value="Video Call">Video Call</option>
                <option value="Phone Call">Phone Call</option>
                <option value="Email Drop">Email Drop</option>
              </select>
            </div>
            <div>
              <label className="block text-[11px] font-bold text-slate-400 uppercase tracking-wide mb-1">Practitioner Receptivity</label>
              <select
                value={sentiment}
                onChange={e => setSentiment(e.target.value)}
                className="w-full glass-input p-2 text-xs"
              >
                <option value="Positive">Positive</option>
                <option value="Neutral">Neutral</option>
                <option value="Negative">Negative</option>
              </select>
            </div>
          </div>

          {/* Products Discussed Checkboxes */}
          <div>
            <label className="block text-[11px] font-bold text-slate-400 uppercase tracking-wide mb-1.5">Products Discussed</label>
            <div className="flex flex-wrap gap-2.5">
              {availableProducts.map(p => {
                const checked = productsDiscussed.includes(p);
                return (
                  <button
                    type="button"
                    key={p}
                    onClick={() => handleProductToggle(p)}
                    className={`flex items-center gap-1 px-2.5 py-1 rounded-lg text-xs border transition-all ${
                      checked 
                        ? 'bg-indigo-600/30 border-indigo-500 text-indigo-300 shadow-md shadow-indigo-500/5' 
                        : 'bg-white/5 border-white/5 text-slate-400 hover:border-white/10'
                    }`}
                  >
                    {checked ? <CheckSquare className="w-3.5 h-3.5 text-indigo-400" /> : <Square className="w-3.5 h-3.5" />}
                    {p}
                  </button>
                );
              })}
            </div>
          </div>

          {/* Samples Dropped Checkboxes */}
          <div>
            <label className="block text-[11px] font-bold text-slate-400 uppercase tracking-wide mb-1.5">Samples Dropped</label>
            <div className="flex flex-wrap gap-2.5">
              {availableSamples.map(s => {
                const checked = samplesDropped.includes(s);
                return (
                  <button
                    type="button"
                    key={s}
                    onClick={() => handleSampleToggle(s)}
                    className={`flex items-center gap-1 px-2.5 py-1 rounded-lg text-xs border transition-all ${
                      checked 
                        ? 'bg-indigo-600/30 border-indigo-500 text-indigo-300 shadow-md shadow-indigo-500/5' 
                        : 'bg-white/5 border-white/5 text-slate-400 hover:border-white/10'
                    }`}
                  >
                    {checked ? <CheckSquare className="w-3.5 h-3.5 text-indigo-400" /> : <Square className="w-3.5 h-3.5" />}
                    {s}
                  </button>
                );
              })}
            </div>
          </div>

          <div>
            <label className="block text-[11px] font-bold text-slate-400 uppercase tracking-wide mb-1">Key Discussion Points</label>
            <textarea
              value={keyPoints}
              onChange={e => setKeyPoints(e.target.value)}
              placeholder="Detail medical questions raised, clinician feedback, or pipeline discussions..."
              rows={2}
              className="w-full glass-input p-2 text-xs placeholder:text-slate-605 resize-none"
            />
          </div>

          <div className="grid grid-cols-3 gap-3">
            <div className="col-span-2">
              <label className="block text-[11px] font-bold text-slate-400 uppercase tracking-wide mb-1">Next Action Items</label>
              <input
                type="text"
                value={nextSteps}
                onChange={e => setNextSteps(e.target.value)}
                placeholder="Email clinical sheet..."
                className="w-full glass-input p-2 text-xs"
              />
            </div>
            <div>
              <label className="block text-[11px] font-bold text-slate-400 uppercase tracking-wide mb-1">Follow-up Date</label>
              <input
                type="date"
                value={followUpDate}
                onChange={e => setFollowUpDate(e.target.value)}
                className="w-full glass-input p-1.5 text-xs"
              />
            </div>
          </div>

          <div className="pt-2">
            <button
              type="submit"
              disabled={submitting || hcpsLoading}
              className="w-full glass-button-primary disabled:bg-slate-800 text-white py-2 text-xs font-semibold flex items-center justify-center gap-1.5"
            >
              {submitting ? (
                <>
                  <Loader2 className="w-3.5 h-3.5 animate-spin" />
                  Submitting Log...
                </>
              ) : (
                <>
                  <Check className="w-4 h-4" />
                  Save Interaction Record
                </>
              )}
            </button>
          </div>
        </form>
      )}
    </div>
  );
};
