import {
  LayoutDashboard,
  Bot,
  Workflow,
  Wrench,
  Database,
  Settings
} from "lucide-react";

const menu = [
  { icon: LayoutDashboard },
  { icon: Bot },
  { icon: Workflow },
  { icon: Wrench },
  { icon: Database },
  { icon: Settings }
];

export default function Sidebar() {

  return (

    <aside className="sidebar">

      <div className="logo">
        AI
      </div>

      <div className="sidebar-menu">

        {

          menu.map((item,index)=>{

            const Icon=item.icon;

            return(

              <div
                className="sidebar-item"
                key={index}
              >

                <Icon size={24}/>

              </div>

            )

          })

        }

      </div>

    </aside>

  );

}