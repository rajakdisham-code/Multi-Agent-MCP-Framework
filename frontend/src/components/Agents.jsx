import {
  BrainCircuit,
  Search,
  Code2,
  Calculator,
  ClipboardCheck,
} from "lucide-react";

import { useExecution } from "../context/ExecutionContext";

const allAgents = [
  {
    name: "Planner Agent",
    icon: BrainCircuit,
    color: "#3B82F6",
  },
  {
    name: "Research Agent",
    icon: Search,
    color: "#10B981",
  },
  {
    name: "Coding Agent",
    icon: Code2,
    color: "#8B5CF6",
  },
  {
    name: "Math Agent",
    icon: Calculator,
    color: "#F59E0B",
  },
  {
    name: "Reviewer Agent",
    icon: ClipboardCheck,
    color: "#EF4444",
  },
];

export default function Agents() {

  const { plan, results, loading } = useExecution();

  return (
    <div className="panel">

      <div className="panel-title">
        <h2>Agent Ecosystem</h2>
        <span className="panel-count">{allAgents.length}</span>
      </div>

      {allAgents.map((agent, index) => {

        const Icon = agent.icon;

        const active = plan.find(
          (p) => p.agent === agent.name
        );

        let status = "Idle";

        if (loading && results.some((r) => r.agent === agent.name && r.status === "running")) status = "Running";
        if (loading && plan.length === 0 && agent.name === "Planner Agent") status = "Running";

        return (

          <div
            className="agent-row"
            key={index}
          >

            <div
              className="agent-icon"
              style={{
                background: agent.color,
              }}
            >
              <Icon size={20} />
            </div>

            <div className="agent-info">
              <h4>{agent.name}</h4>
              <small>
                {active ? active.tool : "No Task"}
              </small>
            </div>

            <div
              className={
                status === "Running"
                  ? "running"
                  : "idle"
              }
            >
              {status}
            </div>

          </div>

        );
      })}

    </div>
  );
}