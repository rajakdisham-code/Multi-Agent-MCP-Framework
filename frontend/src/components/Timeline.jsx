import { useExecution } from "../context/ExecutionContext";
import { Clock3 } from "lucide-react";

export default function Timeline() {

    const { results } = useExecution();

    return (

        <div className="panel">

            <h2>Execution Timeline</h2>

            {

                results.length === 0 ?

                    <p>No executions yet.</p>

                    :

                    results.map((item,index)=>(

                        <div
                            key={index}
                            style={{
                                display:"flex",
                                gap:"12px",
                                marginBottom:"16px",
                                alignItems:"flex-start"
                            }}
                        >

                            <Clock3 size={18}/>

                            <div>

                                <strong>{item.agent}</strong>

                                <div>{item.task}</div>

                                <small
                                    style={{
                                        color:"#94a3b8"
                                    }}
                                >

                                    {String(item.output)}

                                </small>

                            </div>

                        </div>

                    ))

            }

        </div>

    );

}