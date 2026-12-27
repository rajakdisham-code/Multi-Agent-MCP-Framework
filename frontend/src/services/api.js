import axios from "axios";
import { sessionId } from "./stream";

const api = axios.create({
    baseURL: "http://127.0.0.1:8000",
    headers: {
        "Content-Type": "application/json",
    },
});

api.defaults.headers.common["X-Session-ID"] = sessionId();

export default api;