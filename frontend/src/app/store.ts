import { configureStore } from '@reduxjs/toolkit';
import hcpsReducer from '../features/hcpsSlice';
import interactionsReducer from '../features/interactionsSlice';
import chatReducer from '../features/chatSlice';

export const store = configureStore({
  reducer: {
    hcps: hcpsReducer,
    interactions: interactionsReducer,
    chat: chatReducer,
  },
});

export type RootState = ReturnType<typeof store.getState>;
export type AppDispatch = typeof store.dispatch;
