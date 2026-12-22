// Server-side Node.js example. Never ship AIRMOX_API_KEY to browser code.
const baseUrl = (process.env.AIRM0X_BASE_URL || 'http://127.0.0.1:8000').replace(/\/$/, '');
const apiKey = process.env.AIRMOX_API_KEY;
if (!apiKey) throw new Error('Set AIRMOX_API_KEY in the backend environment.');

export async function askAirmox(prompt) {
  const response = await fetch(`${baseUrl}/v1/chat/completions`, {
    method: 'POST',
    headers: {
      'Authorization': `Bearer ${apiKey}`,
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({ prompt, max_tokens: 128, temperature: 0.8 }),
    signal: AbortSignal.timeout(90000),
  });
  const data = await response.json();
  if (!response.ok) throw new Error(data.detail || `Airmox returned ${response.status}`);
  return data.choices?.[0]?.message?.content ?? '';
}
