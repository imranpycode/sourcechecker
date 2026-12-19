export async function request(path, options = {}) {
  let response;
  try {
    response = await fetch(`/api${path}`, {
      ...options,
      headers: { 'Content-Type': 'application/json', ...options.headers },
    });
  } catch {
    throw new Error('Cannot reach the backend. Make sure python run.py is running, then try again.');
  }
  if (response.status === 204) return null;
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    const details = data?.error?.details?.map(item => `${item.field.replace('body.', '')}: ${item.message}`).join(' ');
    throw new Error(details || data?.error?.message || `Request failed (${response.status}). Please try again.`);
  }
  return data;
}
