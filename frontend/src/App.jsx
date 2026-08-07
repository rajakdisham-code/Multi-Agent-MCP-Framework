import "./styles/dashboard.css";

import Sidebar from "./components/Sidebar";
import Header from "./components/Header";
import Agents from "./components/Agents";
import Workspace from "./components/Workspace";
import Workflow from "./components/Workflow";
import Tools from "./components/Tools";
import Results from "./components/Results";
import Memory from "./components/Memory";
import Timeline from "./components/Timeline";

function App() {
  return (
    <div className="app">

      {/* Sidebar */}
      <Sidebar />

      {/* Main Content */}
      <div className="main">

        {/* Header */}
        <Header />

        {/* Dashboard */}
        <div className="dashboard">

          {/* Left Top */}
          <div className="agents-panel">
            <Agents />
          </div>

          {/* Center Top */}
          <div className="workspace-panel">

            <Workspace />

            <div style={{ marginTop: "16px" }}>
              <Workflow />
            </div>

          </div>

          {/* Right Top */}
          <div className="tools-panel">
            <Tools />
          </div>

          {/* Left Bottom */}
          <div className="timeline-panel">
            <Timeline />
          </div>

          {/* Center Bottom */}
          <div className="results-panel">
            <Results />
          </div>

          {/* Right Bottom */}
          <div className="memory-panel">
            <Memory />
          </div>

        </div>

      </div>

    </div>
  );
}

export default App;