// Reads Server-Sent Events from a POST request (EventSource only supports GET).
const BASE_URL = "http://127.0.0.1:8000";

export function sessionId() {
    let id = sessionStorage.getItem("sessionId");
    if (!id) {
        id = crypto.randomUUID();
        sessionStorage.setItem("sessionId", id);
    }
    return id;
}

export async function streamExecute(message, onEvent, signal) {
    const response = await fetch(`${BASE_URL}/execute/stream`, {
        method: "POST",
        headers: { "Content-Type": "application/json", "X-Session-ID": sessionId() },
        body: JSON.stringify({ message }),
        signal,
    });
    if (!response.ok) throw new Error(`Request failed (${response.status})`);

    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";

    while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const blocks = buffer.split(/\r?\n\r?\n/);
        buffer = blocks.pop();

        for (const block of blocks) {
            let event = "";
            let data = "";
            for (const line of block.split(/\r?\n/)) {
                if (line.startsWith("event:")) event = line.slice(6).trim();
                if (line.startsWith("data:")) data += line.slice(5).trim();
            }
            if (!event) continue; // keep-alive comment
            const payload = JSON.parse(data);
            if (event === "error") throw new Error(payload.message);
            onEvent(event, payload);
            if (event === "done") return;
        }
    }
    throw new Error("Connection lost before the run finished");
}
