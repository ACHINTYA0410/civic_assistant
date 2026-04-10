import { useState } from "react";
import InputForm from "@/components/InputForm";
import ResultsView from "@/components/ResultsView";

export interface FormData {
  name: string;
  age: string;
  income: string;
  state: string;
  category: string;
  gender: string;
}

export interface Scheme {
  name: string;
  benefits: string;
  reason: string;
  next_steps: string[];
  apply_link: string;
}

export interface ApiResponse {
  top_schemes: Scheme[];
  other_schemes: Scheme[];
  reasoning: string;
  next_steps: string[];
  warnings: string[];
}

const API_URL = import.meta.env.VITE_API_URL || (import.meta.env.PROD ? "/api" : "http://localhost:8000");

const Index = () => {
  const [results, setResults] = useState<ApiResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const handleSubmit = async (formData: FormData) => {
    setLoading(true);
    setError("");
    try {
      const response = await fetch(`${API_URL}/recommend`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          name: formData.name || undefined,
          age: Number(formData.age),
          income: Number(formData.income),
          state: formData.state,
          category: formData.category,
          gender: formData.gender || undefined,
        }),
      });
      if (!response.ok) throw new Error("Server error");
      const data: ApiResponse = await response.json();
      setResults(data);
    } catch {
      setError("Unable to connect to the server. Please make sure the backend is running.");
    } finally {
      setLoading(false);
    }
  };

  const handleReset = () => {
    setResults(null);
    setError("");
  };

  return (
    <div className="min-h-screen">
      {results ? (
        <ResultsView results={results} onReset={handleReset} />
      ) : (
        <InputForm onSubmit={handleSubmit} loading={loading} error={error} />
      )}
    </div>
  );
};

export default Index;
