import { useExecution } from "../context/ExecutionContext";

export default function Memory(){

    const { memory } = useExecution();

    return(

        <div className="panel">

            <h2>Execution Memory</h2>

            {

                memory.length===0 ?

                    <p>No execution history.</p>

                    :

                    memory.map((item,index)=>(

                        <div
                            key={index}
                            style={{
                                marginBottom:"16px",
                                paddingBottom:"12px",
                                borderBottom:"1px solid #263247"
                            }}
                        >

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

                    ))

            }

        </div>

    )

}