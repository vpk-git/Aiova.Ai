import { createSlice, createAsyncThunk } from '@reduxjs/toolkit';
import type { PayloadAction } from '@reduxjs/toolkit';

export interface ChatMessage {
  role: 'user' | 'assistant' | 'tool';
  content: string;
  name?: string;
  tool_calls?: any[] | null;
  tool_call_id?: string;
}

interface ChatState {
  messages: ChatMessage[];
  session_id: string;
  user_goal: string;
  step_count: number;
  execution_errors: string[];
  structured_context: Record<string, any>;
  loading: boolean;
  error: string | null;
}

const initialState: ChatState = {
  messages: [],
  session_id: `rep_session_${Math.floor(100000 + Math.random() * 900000)}`,
  user_goal: '',
  step_count: 0,
  execution_errors: [],
  structured_context: {},
  loading: false,
  error: null,
};

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || '/api';

interface RunAgentArgs {
  session_id: string;
  user_goal: string;
  message?: string;
}

export const runAgent = createAsyncThunk(
  'chat/runAgent',
  async (args: RunAgentArgs, { rejectWithValue }) => {
    try {
      const response = await fetch(`${API_BASE_URL}/run-agent`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(args),
      });
      if (!response.ok) {
        throw new Error('Agent execution encounter API dropout.');
      }
      return (await response.json()) as {
        session_id: string;
        user_goal: string;
        messages: ChatMessage[];
        structured_context: Record<string, any>;
        step_count: number;
        execution_errors: string[];
      };
    } catch (error: any) {
      return rejectWithValue(error.message || 'Connection failure.');
    }
  }
);

export const clearAgentSession = createAsyncThunk(
  'chat/clearAgentSession',
  async (sessionId: string, { rejectWithValue }) => {
    try {
      const response = await fetch(`${API_BASE_URL}/clear-session?session_id=${sessionId}`, {
        method: 'POST',
      });
      if (!response.ok) {
        throw new Error('Failed to wipe agent memory.');
      }
      return await response.json();
    } catch (error: any) {
      return rejectWithValue(error.message || 'Wipe failed.');
    }
  }
);

const chatSlice = createSlice({
  name: 'chat',
  initialState,
  reducers: {
    setGoal: (state, action: PayloadAction<string>) => {
      state.user_goal = action.payload;
    },
    clearGoal: (state) => {
      state.user_goal = '';
    },
    resetChatLocal: (state) => {
      state.messages = [];
      state.step_count = 0;
      state.execution_errors = [];
      state.structured_context = {};
      state.loading = false;
      state.error = null;
      // Keep session_id to maintain connection state or rotate it
      state.session_id = `rep_session_${Math.floor(100000 + Math.random() * 900000)}`;
    },
  },
  extraReducers: (builder) => {
    builder
      // Run Agent
      .addCase(runAgent.pending, (state) => {
        state.loading = true;
        state.error = null;
      })
      .addCase(runAgent.fulfilled, (state, action) => {
        state.loading = false;
        state.messages = action.payload.messages;
        state.structured_context = action.payload.structured_context;
        state.step_count = action.payload.step_count;
        state.execution_errors = action.payload.execution_errors;
        state.user_goal = action.payload.user_goal;
      })
      .addCase(runAgent.rejected, (state, action) => {
        state.loading = false;
        state.error = action.payload as string;
      })
      // Clear Agent Session
      .addCase(clearAgentSession.fulfilled, (state) => {
        // Reset local chat values
        state.messages = [];
        state.step_count = 0;
        state.execution_errors = [];
        state.structured_context = {};
        state.error = null;
      });
  },
});

export const { setGoal, clearGoal, resetChatLocal } = chatSlice.actions;
export default chatSlice.reducer;
