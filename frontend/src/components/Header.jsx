import {
  Bell,
  Search,
  Wifi,
  UserCircle
} from "lucide-react";

export default function Header() {

  return (

    <header className="header">

      <div className="header-left">

        <h1>Multi-Agent MCP</h1>

        <p>AI Orchestration Dashboard</p>

      </div>

      <div className="header-center">

        <div className="search-box">

          <Search size={18} />

          <input
            type="text"
            placeholder="Search..."
          />

        </div>

      </div>

      <div className="header-right">

        <div className="connection">

          <Wifi size={18} />

          Connected

        </div>

        <Bell size={22} />

        <UserCircle size={34} />

      </div>

    </header>

  );

}