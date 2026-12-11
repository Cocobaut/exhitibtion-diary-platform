// Tách khỏi file Provider để Fast Refresh của Vite chỉ thấy component trong file .jsx
import { createContext, useContext } from 'react';

export const ThemeContext = createContext();

export function useTheme() {
  return useContext(ThemeContext);
}
