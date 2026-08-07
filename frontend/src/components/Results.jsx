import { Bot } from "lucide-react";
import { useExecution } from "../context/ExecutionContext";

export default function Results() {

    const { results } = useExecution();

    return (

        <div className="panel">

            <h2>Execution Results</h2>

            {
                results.length === 0 ?

                    <p>No results yet.</p>

                    :

                    results.map((item, index) => (

                        <div
                            className="result-card"
                            key={index}
                        >

                            <div className="result-left">

                                <Bot size={20} />

                                <div>

                                    <h4>{item.agent}</h4>

                                    <p>{item.task}</p>

                                </div>

                            </div>

                            <div>

                                <strong>

                                    {
                                        item.output !== undefined
                                            ? String(item.output)
                                            : "Done"
                                    }

                                </strong>

                            </div>

                        </div>

                    ))

            }

        </div>

    );

}