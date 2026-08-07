import {
Clock3,
Calculator,
Search,
Database
} from "lucide-react";

const tools = [

{
name:"Time Tool",
icon:Clock3,
status:"Online"
},

{
name:"Calculator",
icon:Calculator,
status:"Online"
},

{
name:"Search",
icon:Search,
status:"Online"
},

{
name:"Memory",
icon:Database,
status:"Online"
}

];

export default function Tools(){

return(

<div className="panel">

<div className="panel-title">

<h2>MCP Tools</h2>

</div>

{

tools.map((tool,index)=>{

const Icon=tool.icon;

return(

<div
className="tool-card"
key={index}
>

<div className="tool-left">

<div className="tool-icon">

<Icon size={20}/>

</div>

<div>

<h4>{tool.name}</h4>

<p>MCP Resource</p>

</div>

</div>

<div className="tool-status">

{tool.status}

</div>

</div>

)

})

}

</div>

)

}