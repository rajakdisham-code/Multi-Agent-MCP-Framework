import { createContext, useContext, useState } from "react";

const ExecutionContext = createContext();

export function ExecutionProvider({ children }) {
  const [loading, setLoading] = useState(false);
  const [plan, setPlan] = useState([]);
  const [results, setResults] = useState([]);
  const [memory, setMemory] = useState([]);

  return (
    <ExecutionContext.Provider
      value={{
        loading,
        setLoading,
        plan,
        setPlan,
        results,
        setResults,
        memory,
        setMemory,
      }}
    >
      {children}
    </ExecutionContext.Provider>
  );
}

export function useExecution() {
  return useContext(ExecutionContext);
}