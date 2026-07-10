import { createSlice, createAsyncThunk } from '@reduxjs/toolkit';
import type { PayloadAction } from '@reduxjs/toolkit';

export interface HCP {
  id: number;
  name: string;
  specialty?: string;
  institution?: string;
  city?: string;
  email?: string;
  phone?: string;
}

interface HcpState {
  items: HCP[];
  selectedHcpId: number | null;
  loading: boolean;
  error: string | null;
}

const initialState: HcpState = {
  items: [],
  selectedHcpId: null,
  loading: false,
  error: null,
};

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || '/api';

export const fetchHcps = createAsyncThunk('hcps/fetchHcps', async (_, { rejectWithValue }) => {
  try {
    const response = await fetch(`${API_BASE_URL}/hcps`);
    if (!response.ok) {
      throw new Error('Failed to retrieve medical professional profiles.');
    }
    return (await response.json()) as HCP[];
  } catch (error: any) {
    return rejectWithValue(error.message || 'Server connection error.');
  }
});

export const createHcp = createAsyncThunk('hcps/createHcp', async (hcp: Omit<HCP, 'id'>, { rejectWithValue }) => {
  try {
    const response = await fetch(`${API_BASE_URL}/hcps`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(hcp),
    });
    if (!response.ok) {
      const data = await response.json();
      throw new Error(data.detail || 'Failed to create HCP.');
    }
    return (await response.json()) as HCP;
  } catch (error: any) {
    return rejectWithValue(error.message || 'Server connection error.');
  }
});

const hcpsSlice = createSlice({
  name: 'hcps',
  initialState,
  reducers: {
    selectHcp: (state, action: PayloadAction<number>) => {
      state.selectedHcpId = action.payload;
    },
    clearSelectedHcp: (state) => {
      state.selectedHcpId = null;
    },
  },
  extraReducers: (builder) => {
    builder
      // Fetch HCPs
      .addCase(fetchHcps.pending, (state) => {
        state.loading = true;
        state.error = null;
      })
      .addCase(fetchHcps.fulfilled, (state, action: PayloadAction<HCP[]>) => {
        state.loading = false;
        state.items = action.payload;
      })
      .addCase(fetchHcps.rejected, (state, action) => {
        state.loading = false;
        state.error = action.payload as string;
      })
      // Create HCP
      .addCase(createHcp.pending, (state) => {
        state.loading = true;
        state.error = null;
      })
      .addCase(createHcp.fulfilled, (state, action: PayloadAction<HCP>) => {
        state.loading = false;
        state.items.push(action.payload);
        state.selectedHcpId = action.payload.id; // Auto select new HCP
      })
      .addCase(createHcp.rejected, (state, action) => {
        state.loading = false;
        state.error = action.payload as string;
      });
  },
});

export const { selectHcp, clearSelectedHcp } = hcpsSlice.actions;
export default hcpsSlice.reducer;
