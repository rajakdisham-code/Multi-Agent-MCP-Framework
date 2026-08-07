import { useState } from "react";
import { Play, Sparkles } from "lucide-react";

import api from "../services/api";
import { useExecution } from "../context/ExecutionContext";

export default function Workspace() {

    const [prompt, setPrompt] = useState("");

    const {
        loading,
        setLoading,
        setPlan,
        setResults,
        setMemory
    } = useExecution();

    async function executeWorkflow() {

        if (!prompt.trim()) return;

        try {

            setLoading(true);

            const response = await api.post("/execute", {
                message: prompt
            });

            console.log("Execute Response:");
            console.log(JSON.stringify(response.data, null, 2));

            setPlan(response.data.plan || []);

            setResults(response.data.results || []);

            const memoryResponse = await api.get("/memory");

            setMemory(memoryResponse.data || []);

        } catch (err) {

            console.error("ERROR:", err);

            if (err.response) {
                console.log("Status:", err.response.status);
                console.log("Data:", err.response.data);
            }

            alert("Execution Failed");


        } finally {

            setLoading(false);

        }

    }

    return (

        <div className="panel workspace-card">

            <div className="workspace-header">

                <div>

                    <h2>Workspace & Execution</h2>

                    <p>Ask the Multi-Agent System</p>

                </div>

                <Sparkles size={24} />

            </div>

            <textarea
                className="workspace-input"
                value={prompt}
                onChange={(e) => setPrompt(e.target.value)}
                placeholder="Example:

Explain LangGraph

or

Write Binary Search in Python

or

345 * 876"
            />

            <div className="workspace-footer">

                <button
                    className="execute-button"
                    onClick={executeWorkflow}
                    disabled={loading}
                >

                    <Play size={18} />

                    {loading ? "Running..." : "Execute"}

                </button>

            </div>

        </div>

    );

}