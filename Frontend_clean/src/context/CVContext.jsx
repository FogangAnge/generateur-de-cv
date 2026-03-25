import { createContext, useContext, useState } from 'react';

// Contexte simplifié pour les CV/portfolios en cours d’édition.
// Les données persistées viennent du backend via cvService/portfolioService.

const CVContext = createContext(null);

export function CVProvider({ children }) {
  const [currentCV, setCurrentCV] = useState(null);

  const updateSectionOrder = (sections) => {
    setCurrentCV((prev) =>
      prev
        ? {
            ...prev,
            sections
          }
        : prev
    );
  };

  return (
    <CVContext.Provider
      value={{
        currentCV,
        setCurrentCV,
        updateSectionOrder
      }}
    >
      {children}
    </CVContext.Provider>
  );
}

export function useCV() {
  const ctx = useContext(CVContext);
  if (!ctx) {
    throw new Error('useCV doit être utilisé dans un CVProvider');
  }
  return ctx;
}

