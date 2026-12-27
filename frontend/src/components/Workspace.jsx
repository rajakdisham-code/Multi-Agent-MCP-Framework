import { useRef, useState } from "react";
import { Play, Sparkles } from "lucide-react";

import api from "../services/api";
import { streamExecute } from "../services/stream";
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

    const controller = useRef(null);
    const [error, setError] = useState("");

    function updateStep(id, changes) {
        setResults(prev => prev.map(r => (r.id === id ? { ...r, ...changes } : r)));
    }

    function handleEvent(event, data) {
        if (event === "plan") {
            setPlan(data.plan);
            setResults(data.plan.map(s => ({ ...s, status: "pending", output: "Pending..." })));
        }
        if (event === "step_start") updateStep(data.id, { status: "running", output: "Running..." });
        if (event === "step_end") updateStep(data.id, data);
    }

    async function executeWorkflow() {

        if (!prompt.trim()) return;

        try {

            setLoading(true);
            setError("");
            setPlan([]);
            setResults([]);

            controller.current = new AbortController();
            await streamExecute(prompt, handleEvent, controller.current.signal);

            const memoryResponse = await api.get("/memory");

            setMemory(memoryResponse.data || []);

        } catch (err) {

            setError(err.name === "AbortError" ? "Stopped." : err.message);
            setResults(prev => prev.map(r =>
                r.status === "pending" || r.status === "running"
                    ? { ...r, status: "skipped", output: "Not completed." }
                    : r
            ));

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

                {error && <span role="alert">{error}</span>}

                {loading && (
                    <button className="execute-button" onClick={() => controller.current?.abort()}>
                        Stop
                    </button>
                )}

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