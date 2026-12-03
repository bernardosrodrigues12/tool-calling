import { useState } from "react";

const API_URL = "http://localhost:8000/chat"

export default function App() {
  const [message, setMessage] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [data, setData] = useState(null);

  async function handleSubmit(e) {
    e.preventDefault();
    if (!message.trim()) return;

    setLoading(true);
    setError("");
    setData(null);
    try {
      const res = await fetch(API_URL, {
        method: "POST",
        headers: { "Content-Type": "application/json"},
        body: JSON.stringify({ message }),
      });
      const json = await res.json();
      if (!res.ok) {
        throw new Error(typeof json.detail === "string" ? json.detail : "Entrada inválida.");
      }
      setData(json);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false)
    }
  }
  return (
    <main style={{ maxWidth: 720, margin: "40px auto", fontFamily: "system-ui" }}>
      <h1>Custo e uso de modelos</h1>

      <form onSubmit={handleSubmit}>
        <input
          value={message}
          onChange={(e) => setMessage(e.target.value)}
          placeholder="Ex.: Quanto custa 50 mil tokens no gemini-3.5-flash-lite?"
          style={{ width: "80%", padding: 8 }}
          disabled={loading}
        />
        <button type="submit" disabled={loading} style={{ padding: 8, marginLeft: 8 }}>
          Enviar
        </button>
      </form>

      {loading && <p>Consultando o modelo…</p>}
      {error && <p style={{ color: "crimson" }}>{error}</p>}

      {data && (
        <section>
          <h2>Resposta</h2>
          <p>{data.answer}</p>

          {data.tool_calls.length > 0 && (
            <>
              <h3>Ferramentas chamadas</h3>
              {data.tool_calls.map((call, i) => (
                <details key={i} open style={{ marginBottom: 12 }}>
                  <summary>
                    <strong>{call.name}</strong>
                  </summary>
                  <pre>Argumentos: {JSON.stringify(call.arguments, null, 2)}</pre>
                  <pre>Resultado: {JSON.stringify(call.result, null, 2)}</pre>
                </details>
              ))}
            </>
          )}
        </section>
      )}
    </main>
  );
}
