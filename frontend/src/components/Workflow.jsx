import { useExecution } from "../context/ExecutionContext";

export default function Workflow() {

    const { plan } = useExecution();

    return (

        <div className="panel">

            <h2>Workflow</h2>

            <pre
                style={{
                    color: "white",
                    fontSize: "14px",
                    whiteSpace: "pre-wrap",
                    wordBreak: "break-word",
                    overflow: "auto"
                }}
            >
                {JSON.stringify(plan, null, 2)}
            </pre>

        </div>

    );

}