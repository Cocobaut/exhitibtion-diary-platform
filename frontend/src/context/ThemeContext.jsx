import React, { useState } from 'react';
import { ThemeContext } from './useTheme';


export function ThemeProvider({ children }) {
  const [theme, setTheme] = useState('museum');

  return (
    <ThemeContext.Provider value={{ theme, setTheme }}>
      {children}
    </ThemeContext.Provider>
  );
}
