// Tách khỏi file Provider để Fast Refresh của Vite chỉ thấy component trong file .jsx
import { createContext, useContext } from 'react';

export const GuestGuardContext = createContext(null);

export function useGuestGuard() {
  const context = useContext(GuestGuardContext);
  if (!context) {
    throw new Error('useGuestGuard must be used within a GuestGuardProvider');
  }
  return context;
}
