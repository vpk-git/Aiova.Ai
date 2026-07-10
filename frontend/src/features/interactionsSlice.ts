import { createSlice, createAsyncThunk } from '@reduxjs/toolkit';
import type { PayloadAction } from '@reduxjs/toolkit';

export interface Interaction {
  id: number;
  hcp_id: number;
  hcp_name: string;
  rep_id: string;
  interaction_type: string;
  interaction_date: string;
  products_discussed: string[];
  samples_dropped: string[];
  key_discussion_points?: string;
  sentiment?: string;
  next_steps?: string;
  follow_up_date?: string | null;
  source: string;
  created_at: string;
  updated_at: string;
}

export interface AuditLog {
  id: number;
  interaction_id: number;
  changed_field: string;
  old_value?: string;
  new_value?: string;
  changed_at: string;
}

interface InteractionState {
  items: Interaction[];
  activeAuditLogs: AuditLog[];
  loading: boolean;
  error: string | null;
  auditLoading: boolean;
  auditError: string | null;
}

const initialState: InteractionState = {
  items: [],
  activeAuditLogs: [],
  loading: false,
  error: null,
  auditLoading: false,
  auditError: null,
};

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || '/api';

export const fetchInteractions = createAsyncThunk(
  'interactions/fetchInteractions',
  async (_, { rejectWithValue }) => {
    try {
      const response = await fetch(`${API_BASE_URL}/interactions`);
      if (!response.ok) {
        throw new Error('Failed to retrieve logged interactions.');
      }
      return (await response.json()) as Interaction[];
    } catch (error: any) {
      return rejectWithValue(error.message || 'Connection failure.');
    }
  }
);

export const createInteractionDirect = createAsyncThunk(
  'interactions/createInteractionDirect',
  async (interaction: Omit<Interaction, 'id' | 'hcp_name' | 'created_at' | 'updated_at'>, { rejectWithValue }) => {
    try {
      const response = await fetch(`${API_BASE_URL}/interactions`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(interaction),
      });
      if (!response.ok) {
        const data = await response.json();
        throw new Error(data.detail || 'Failed to submit interaction form.');
      }
      return (await response.json()) as Interaction;
    } catch (error: any) {
      return rejectWithValue(error.message || 'Connection failure.');
    }
  }
);

export const editInteractionDirect = createAsyncThunk(
  'interactions/editInteractionDirect',
  async ({ id, changeDescription }: { id: number; changeDescription: string }, { rejectWithValue }) => {
    try {
      const response = await fetch(`${API_BASE_URL}/interactions/${id}/edit`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ change_description: changeDescription }),
      });
      if (!response.ok) {
        const data = await response.json();
        throw new Error(data.detail || 'Failed to apply interaction edits.');
      }
      return (await response.json()) as { status: string; message: string; applied_changes: Record<string, any> };
    } catch (error: any) {
      return rejectWithValue(error.message || 'Connection failure.');
    }
  }
);

export const fetchAuditLogs = createAsyncThunk(
  'interactions/fetchAuditLogs',
  async (interactionId: number, { rejectWithValue }) => {
    try {
      const response = await fetch(`${API_BASE_URL}/interactions/${interactionId}/audit-logs`);
      if (!response.ok) {
        throw new Error('Failed to fetch audits for this interaction.');
      }
      return (await response.json()) as AuditLog[];
    } catch (error: any) {
      return rejectWithValue(error.message || 'Connection failure.');
    }
  }
);

const interactionsSlice = createSlice({
  name: 'interactions',
  initialState,
  reducers: {
    clearActiveAuditLogs: (state) => {
      state.activeAuditLogs = [];
    },
  },
  extraReducers: (builder) => {
    builder
      // Fetch Interactions
      .addCase(fetchInteractions.pending, (state) => {
        state.loading = true;
        state.error = null;
      })
      .addCase(fetchInteractions.fulfilled, (state, action: PayloadAction<Interaction[]>) => {
        state.loading = false;
        state.items = action.payload;
      })
      .addCase(fetchInteractions.rejected, (state, action) => {
        state.loading = false;
        state.error = action.payload as string;
      })
      // Create Interaction
      .addCase(createInteractionDirect.pending, (state) => {
        state.loading = true;
        state.error = null;
      })
      .addCase(createInteractionDirect.fulfilled, (state) => {
        state.loading = false;
        // Fetch fresh list to ensure join records are resolved correctly
      })
      .addCase(createInteractionDirect.rejected, (state, action) => {
        state.loading = false;
        state.error = action.payload as string;
      })
      // Edit Interaction
      .addCase(editInteractionDirect.pending, (state) => {
        state.loading = true;
        state.error = null;
      })
      .addCase(editInteractionDirect.fulfilled, (state) => {
        state.loading = false;
      })
      .addCase(editInteractionDirect.rejected, (state, action) => {
        state.loading = false;
        state.error = action.payload as string;
      })
      // Fetch Audit Logs
      .addCase(fetchAuditLogs.pending, (state) => {
        state.auditLoading = true;
        state.auditError = null;
      })
      .addCase(fetchAuditLogs.fulfilled, (state, action: PayloadAction<AuditLog[]>) => {
        state.auditLoading = false;
        state.activeAuditLogs = action.payload;
      })
      .addCase(fetchAuditLogs.rejected, (state, action) => {
        state.auditLoading = false;
        state.auditError = action.payload as string;
      });
  },
});

export const { clearActiveAuditLogs } = interactionsSlice.actions;
export default interactionsSlice.reducer;
